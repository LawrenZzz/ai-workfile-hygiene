#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""AI 过程文件归置工具。

用法：
  python ai_files.py scan  <root>                       # 列清单，标 PLACE / KEEP / VIOLATION
  python ai_files.py check <root>                       # 只报违规
  python ai_files.py place <root> --task 名称 [--date YYYYMMDD] [--apply] [--dirs]
  python ai_files.py undo  <root>                       # 按最近一次 manifest 搬回

约定：
  <root>\\_AI过程文件\\<YYYYMMDD>_<任务简称>\\   全过程文件的家
  <root>\\.aiignore                            每行一个 glob，命中的不算过程文件（如模版库）
"""
import argparse
import datetime as dt
import fnmatch
import json
import os
import shutil
import sys
from pathlib import Path

PROCESS_ROOT = '_AI过程文件'
MANIFEST_DIR = '_manifests'

PROCESS_EXT = {
    '.py', '.ps1', '.sh', '.js', '.mjs', '.bat', '.cmd',
    '.json', '.jsonl', '.pkl', '.parquet', '.pyc', '.sql',
    '.log', '.tmp', '.new', '.bak', '.orig', '.swp',
}
TEXT_OUTPUT_EXT = {'.txt'}
# .txt 只有在像「命令输出/提取结果」时才算过程文件；业务说明类 .txt 留在原位
TXT_OUTPUT_TAIL = ('.docx.txt', '.xlsx.txt', '.pptx.txt', '.pdf.txt', '.comments.txt',
                   '.validate.txt', '.office.txt', '.out.txt', '.log.txt')
TXT_OUTPUT_WORDS = ('stdout', 'stderr', 'console', 'output', '_out', 'scan', 'plan',
                    'verify', 'check', 'dump', 'report', 'audit', 'validate', 'outline',
                    'inventory', 'text')
CACHE_DIR_NAMES = {'__pycache__', '.pytest_cache', 'node_modules', '.ipynb_checkpoints'}
DIR_HINTS = ('工作区', '临时', '_tmp', 'tmp_', 'scratch')
BUSINESS_PREFIX = tuple('%02d_' % i for i in range(100))
DELIVERABLE_SUFFIX_RE = None  # 用函数实现，避免依赖 re 的复杂写法


def is_deliverable(name: str) -> bool:
    """<原名>-<缩写><8位数字>.<ext>，例：xxx-zpj20261201.docx"""
    lower = name.lower()
    for ext in ('.docx', '.xlsx', '.pptx', '.pdf', '.doc', '.xls', '.ppt'):
        if not lower.endswith(ext):
            continue
        stem = name[: -len(ext)]
        if '-' not in stem:
            return False
        tail = stem.rsplit('-', 1)[1]
        if len(tail) < 9:
            return False
        date, abbr = tail[-8:], tail[:-8]
        if not date.isdigit() or not abbr:
            return False
        return abbr.isascii() and abbr.isalnum()
    return False


def load_ignore(root: Path):
    p = root / '.aiignore'
    if not p.exists():
        return []
    pats = []
    for line in p.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            pats.append(line)
    return pats


def ignored(rel: str, patterns) -> bool:
    rel = rel.replace('\\', '/')
    return any(fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(Path(rel).name, pat) for pat in patterns)


def classify(root: Path, path: Path, patterns):
    """返回 (kind, reason)；kind in {PROCESS, DELIVERABLE, BUSINESS, IGNORE}"""
    rel = path.relative_to(root).as_posix()
    if ignored(rel, patterns):
        return 'IGNORE', '.aiignore 命中'
    parts = path.relative_to(root).parts
    in_process_root = parts[0] == PROCESS_ROOT
    if in_process_root:
        if is_deliverable(path.name):
            return 'DELIVERABLE', '交付物落在过程目录里'
        return 'PROCESS_OK', '已在过程目录'
    if is_deliverable(path.name):
        return 'DELIVERABLE', '交付物（与源文件同目录）'
    # 过程目录判断：路径上任一层是过程目录
    for part in parts[:-1]:
        if part in CACHE_DIR_NAMES or (part.startswith('_') and not part.startswith(BUSINESS_PREFIX)) \
                or any(h in part.lower() for h in DIR_HINTS):
            return 'PROCESS', '位于过程目录 %s' % part
    ext = path.suffix.lower()
    if ext in PROCESS_EXT:
        return 'PROCESS', '过程文件扩展名 %s' % ext
    if ext in TEXT_OUTPUT_EXT:
        low = path.name.lower()
        if low.endswith(TXT_OUTPUT_TAIL) or any(w in low for w in TXT_OUTPUT_WORDS):
            return 'PROCESS', '命令输出/提取结果'
        return 'BUSINESS', '业务说明类 txt'
    return 'BUSINESS', '业务文件'


def walk(root: Path, patterns):
    for dirpath, dirnames, filenames in os.walk(root):
        d = Path(dirpath)
        rel_dir = d.relative_to(root).as_posix() if d != root else ''
        if rel_dir.startswith(PROCESS_ROOT):
            dirnames[:] = []
            for fn in filenames:
                yield d / fn
            continue
        dirnames[:] = [x for x in dirnames if x not in ('.git', '.dsh-acl-recovery')]
        for fn in filenames:
            yield d / fn


def cmd_scan(root: Path, quiet=False):
    patterns = load_ignore(root)
    rows = []
    for f in walk(root, patterns):
        kind, reason = classify(root, f, patterns)
        rows.append((kind, f.relative_to(root).as_posix(), reason, f.stat().st_size if f.exists() else 0))
    order = {'DELIVERABLE': 0, 'PROCESS': 1, 'PROCESS_OK': 2, 'IGNORE': 3, 'BUSINESS': 4}
    rows.sort(key=lambda r: (order[r[0]], r[1]))
    counts = {}
    for kind, rel, reason, size in rows:
        counts[kind] = counts.get(kind, 0) + 1
        if kind == 'PROCESS':
            print('PLACE   %-8s %s  (%s)' % ('', rel, reason))
        elif kind == 'DELIVERABLE' and reason != '.aiignore 命中':
            print('KEEP    %-8s %s  (%s)' % ('', rel, reason))
    print()
    print('合计：PROCESS(需搬) %d，PROCESS_OK(已在过程目录) %d，DELIVERABLE(保留) %d，IGNORE %d，BUSINESS %d'
          % (counts.get('PROCESS', 0), counts.get('PROCESS_OK', 0), counts.get('DELIVERABLE', 0),
             counts.get('IGNORE', 0), counts.get('BUSINESS', 0)))
    return rows


def cmd_check(root: Path):
    rows = cmd_scan(root, quiet=True)
    bad = []
    for kind, rel, reason, _ in rows:
        if kind == 'PROCESS':
            bad.append(('业务目录里的过程文件', rel, reason))
        elif kind == 'DELIVERABLE' and '过程目录' in reason:
            bad.append(('交付物错位', rel, reason))
    print()
    if not bad:
        print('CHECK: OK —— 没有需要归置的过程文件。')
        return 0
    print('CHECK: %d 个 VIOLATION' % len(bad))
    for title, rel, reason in bad[:200]:
        print('  [%s] %s  (%s)' % (title, rel, reason))
    return 1


def cmd_place(root: Path, task: str, date: str, apply: bool, dirs: bool, only_ext=None):
    patterns = load_ignore(root)
    rows = [r for r in cmd_scan(root, quiet=True) if r[0] == 'PROCESS']
    if not rows:
        print('没有需要搬的过程文件。')
        return 0
    dest_root = root / PROCESS_ROOT / ('%s_%s' % (date, task))
    moves = []
    for _, rel, _, _ in rows:
        if only_ext:
            exts = [e if e.startswith('.') else '.' + e for e in only_ext]
            if Path(rel).suffix.lower() not in exts:
                continue
        src = root / rel
        dst = dest_root / rel
        if src.exists() and not dst.exists():
            moves.append((src, dst))
    print('\n计划搬入 %s' % dest_root.relative_to(root).as_posix())
    for src, dst in moves[:400]:
        print('  %s -> %s' % (src.relative_to(root).as_posix(), dst.relative_to(root).as_posix()))
    if len(moves) > 400:
        print('  ... 共 %d 个' % len(moves))
    if not apply:
        print('\n这是 dry-run；加 --apply 才真正搬动。')
        return 0
    manifest = {'root': str(root), 'task': task, 'date': date,
                'created': dt.datetime.now().isoformat(timespec='seconds'), 'moves': []}
    for src, dst in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        manifest['moves'].append({'from': str(src), 'to': str(dst)})
    mdir = root / PROCESS_ROOT / MANIFEST_DIR
    mdir.mkdir(parents=True, exist_ok=True)
    mpath = mdir / ('%s_%s_%s.json' % (date, task, dt.datetime.now().strftime('%H%M%S')))
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print('\n已搬 %d 个文件，manifest: %s' % (len(moves), mpath.relative_to(root).as_posix()))
    return 0


def cmd_undo(root: Path):
    mdir = root / PROCESS_ROOT / MANIFEST_DIR
    files = sorted(mdir.glob('*.json'), key=lambda p: p.stat().st_mtime)
    if not files:
        print('没有 manifest，无法撤销。')
        return 1
    mpath = files[-1]
    manifest = json.loads(mpath.read_text(encoding='utf-8'))
    n = 0
    for item in manifest['moves']:
        src, dst = Path(item['to']), Path(item['from'])
        if src.exists() and not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
            n += 1
    print('已按 %s 搬回 %d 个文件。' % (mpath.name, n))
    return 0


def main():
    ap = argparse.ArgumentParser(description='AI 过程文件归置工具')
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('scan', 'check', 'undo'):
        p = sub.add_parser(name)
        p.add_argument('root', nargs='?', default='.')
    p = sub.add_parser('place')
    p.add_argument('root', nargs='?', default='.')
    p.add_argument('--task', required=True, help='任务简称，2–6 个汉字')
    p.add_argument('--date', default=dt.date.today().strftime('%Y%m%d'))
    p.add_argument('--apply', action='store_true')
    p.add_argument('--dirs', action='store_true', help='（保留参数，目录随文件一并归位）')
    p.add_argument('--only-ext', default='', help='只搬这些扩展名，逗号分隔，如 .py,.json,.txt')
    a = ap.parse_args()
    root = Path(a.root).resolve()
    if not root.is_dir():
        print('root 不是目录：%s' % root)
        return 2
    if a.cmd == 'scan':
        cmd_scan(root)
        return 0
    if a.cmd == 'check':
        return cmd_check(root)
    if a.cmd == 'place':
        only = [x.strip() for x in a.only_ext.split(',') if x.strip()] or None
        return cmd_place(root, a.task, a.date, a.apply, a.dirs, only)
    if a.cmd == 'undo':
        return cmd_undo(root)


if __name__ == '__main__':
    sys.exit(main())
