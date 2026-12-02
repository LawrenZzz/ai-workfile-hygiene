# ai-workfile-hygiene

一个管 **AI 过程文件**的 agent 技能：干活产生的脚本、dump、临时稿、日志，统一收进工作区根目录的 `_AI过程文件\`；改好的交付物放回源文件旁边。

节点不在「能不能做」，在「做完之后项目目录还能不能看」。跑一次文档修订，业务目录里就会长出十几个 `.py`、几 MB 的 `.json`、`*.docx.new`；清理目录的时候，过程文件夹连同里面的中间产物一起被删掉，或者干脆散在 `05_SAP & TFLs` 里谁都认不出来。这个技能把落点和命名定死，再用一个脚本兜底扫违规项。

## 它做什么

- **过程文件只放一处**：`<工作区根>\_AI过程文件\<YYYYMMDD>_<任务简称>\`。脚本、json dump、临时 docx、命令输出、`__pycache__` 全进这里。
- **交付物回源文件旁边**：改好的文档与核对 md 放回被修改文件所在目录，命名 `<原名>-<缩写><YYYYMMDD>.<ext>`。
- **源文件只读**，一步一落地，路径用相对。
- **可回退**：搬动走 manifest，`undo` 一条命令还原。

## 配套脚本

| 命令 | 作用 |
| --- | --- |
| `scan <root>` | 列出全项目疑似过程文件，标 `PLACE` / `KEEP`（交付物）/ `BUSINESS`（业务文件） |
| `check <root>` | 只报违规：业务目录里出现过程文件、过程目录里混进交付物 |
| `place <root> --task 名 [--apply] [--only-ext .py,.json,.txt]` | 搬进 `_AI过程文件\<日期>_<名>\`，保留相对路径层级；默认 dry-run |
| `undo <root>` | 按最近一次 manifest 搬回原位 |

交付物靠命名自动识别（`-zpj20261201.docx` 这类），`.txt` 按「像不像命令输出」判：`*.docx.txt`、`*.comments.txt`、含 stdout/scan/plan/verify 的算过程文件，`项目说明.txt` 这类留着不动。

## 依赖

Python 3.8+，无第三方库。

## 安装

一个目录三种装法，`SKILL.md` 与 `agents/openai.yaml` 都是通用格式。

| Agent | 装到哪 |
| --- | --- |
| Codex（用户级） | `~/.agents/skills/ai-workfile-hygiene` |
| Codex（仓库级） | `<repo>/.agents/skills/ai-workfile-hygiene` |
| Claude Code | `~/.claude/skills/ai-workfile-hygiene` |
| DSH | `~/.dsh/skills/ai-workfile-hygiene` |

```powershell
# Codex 用户级
git clone https://github.com/LawrenZzz/ai-workfile-hygiene.git "$env:USERPROFILE\.agents\skills\ai-workfile-hygiene"

# DSH
git clone https://github.com/LawrenZzz/ai-workfile-hygiene.git "$env:USERPROFILE\.dsh\skills\ai-workfile-hygiene"
```

也可以让 Codex 自己装：`$skill-installer`，然后说「从 https://github.com/LawrenZzz/ai-workfile-hygiene 装这个技能」。装完自动识别，没出现就重启。

更新：`git -C <安装目录> pull`。其它 agent：把 `SKILL.md` 挂进 `AGENTS.md` / 系统提示。

## 怎么用

```
这些临时文件放哪？别把 py 和 json 留在项目资料里。
把 <项目根> 里 AI 留下的脚本数据搬进 _AI过程文件，docx 副本留着。
```

典型流程：`scan` 出清单 → 按目录聚合给用户确认 → `place --apply` → `check` 归零。

实测：一个历史工作区 1270 个过程文件，按 `.py/.json/.txt` 过滤后 911 个、约 340 MB 一次归位，原目录只剩源文件副本与截图。

## 目录

```
SKILL.md            铁律 7 条 + 判定表 + 流程 + 脚本 + 常见坑
scripts/ai_files.py scan / check / place / undo
```

## License

MIT
