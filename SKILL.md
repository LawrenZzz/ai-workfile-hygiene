---
name: ai-workfile-hygiene
description: 规范 AI 过程文件的存放：脚本、dump、临时 docx、日志等中间产物统一放工作区根目录的 _AI过程文件\<日期>_<任务>\，改好的交付物与源文件同目录并以 -<缩写><YYYYMMDD> 结尾。用于「这些临时文件放哪」「别把 py/json 留在项目资料里」「整理 AI 工作留下的文件」「过程文件统一管理」这类请求，也用在 sap-comment-review / tfl-framework-review 等会产中间文件的活开工前。
---

# AI 过程文件规范

**一句话**：干活产生的中间文件全部进工作区根目录的 `_AI过程文件/`，改好的交付物放回源文件旁边。

## 什么时候用这个 skill

任何会生成中间文件的活开始之前——改 SAP/TFL、跑数据、批量转文档、写脚本解析 docx、做核对报告。开工前先读一遍，把落点定好，不要干到一半才想「这些 py/json 放哪」。

## 铁律

1. **开工先建落点**：`<工作区根>\_AI过程文件\<YYYYMMDD>_<任务简称>\`。一次任务一个子目录，脚本、dump、临时稿、命令输出全写进去。
2. **根目录只有一层过程文件夹**，固定叫 `_AI过程文件`。不许在 `00_项目资料`、`01_Dry_Run_1st` 这类业务目录里新建 `_xxx` 临时文件夹，也不许把 `.py/.json/.log/.tmp/.bak/__pycache__` 散落在业务目录里。
3. **交付物与源文件同目录**：修订稿、核对说明 md、导出图表放回被修改文件所在文件夹，命名 `<原名>-<缩写><YYYYMMDD>.<ext>`（临床统计默认缩写 `zpj`）。
4. **源文件只读**：不改名、不覆盖；业务目录里既有文件不移动、不删除。
5. **一步一落地**：每步做完就把本步文件归位，不要攒到最后一次清理。
6. **相对路径**：脚本里不写死 `E:\...` 绝对路径，过程目录整体搬走后还能跑。
7. **不确定就问**：要动业务目录里的既有文件（批量搬迁旧工作区）时，先 `scan` 出清单给用户看，得到同意再 `place --apply`。

## 什么算过程文件

| 类型 | 例子 | 去向 |
| --- | --- | --- |
| 脚本 | `*.py` `*.ps1` `*.sh` `*.js` | `_AI过程文件` |
| 提取/中间数据 | `*.json` `*.jsonl` `*.csv`（中间结果）`*.pkl` `*.parquet` | `_AI过程文件` |
| 临时文档 | `*-work.docx` `*.new` `*.tmp` `*.bak` `*~` `*.orig`、docx 解包出来的 `word/` `[Content_Types].xml` | `_AI过程文件` |
| 日志与命令输出 | `*.log` `*.txt`（重定向输出） | `_AI过程文件` |
| 缓存 | `__pycache__` `*.pyc` `.pytest_cache` `.ipynb_checkpoints` | `_AI过程文件` |
| 探索性副产物 | 截图、临时图表、试排版稿 | `_AI过程文件` |

**不算过程文件、必须留在原位**：

- 本轮交付物：`<原名>-<缩写><YYYYMMDD>.docx/xlsx/pptx/pdf`、核对/改动说明 `*.md` → 与源文件同目录
- 项目既有资料与既有产出（`00_项目资料` 下的方案、CRF、数据管理文件、SAP、TFL、SAR）
- `99_归档_旧版本` 里的东西
- 项目级模版（如 `TFL模版库20250613.docx`）

## 流程

```
1. 认根    pwd                                  # 会话工作目录就是工作区根
2. 建目录  _AI过程文件\<YYYYMMDD>_<任务简称>\      # 任务简称 2–6 个汉字，例：20261202_TFL修订
3. 干活    所有中间文件写进该目录；命令输出 > 该目录\xx.txt
4. 归位    交付物复制/另存为 <原名>-<缩写><YYYYMMDD>.docx 到源文件旁边
5. 自检    python scripts/ai_files.py check <root>     # 应无 VIOLATION
           python scripts/ai_files.py scan  <root>     # 看还有哪些散落文件
           python scripts/ai_files.py place <root> --task 任务简称 --apply
6. 汇报    告诉用户过程目录路径 + 交付物路径（各一条，不要罗列全部中间文件）
```

## 脚本 `scripts/ai_files.py`

| 子命令 | 作用 |
| --- | --- |
| `scan <root>` | 列出全项目疑似 AI 过程文件，标 `PLACE`（该搬）/`KEEP`（交付物或业务文件）/`VIOLATION`（业务目录里的过程文件） |
| `check <root>` | 只报违规：业务目录里出现过程文件、过程目录里混进交付物 |
| `place <root> --task 名 [--date YYYYMMDD] [--apply] [--dirs] [--only-ext .py,.json,.txt]` | 把 `PLACE` 项搬进 `_AI过程文件\<日期>_<名>\`，保留相对路径层级；默认 dry-run，`--apply` 才动手；`--only-ext` 只搬指定扩展名（用户只想清脚本数据时用）；每次写 manifest 到 `_AI过程文件\_manifests\` |
| `undo <root>` | 按最近一次 manifest 把文件搬回原位 |

判定规则：

- 文件名匹配 `-(zpj|[a-z]{2,4})\d{8}\.(docx|xlsx|pptx|pdf)$` → 交付物，KEEP；若它出现在 `_AI过程文件` 里则报 VIOLATION（交付物错位）。
- 扩展名在过程集合里 → PLACE。
- `.txt` 单独判：像命令输出/提取结果的（`*.docx.txt` `*.pdf.txt` `*.comments.txt` `*.validate.txt`，或文件名含 stdout/stderr/console/output/scan/plan/verify/check/dump/report/audit/outline/inventory 等）→ PLACE；其余（如 `项目说明.txt`）→ BUSINESS，不动。
- 目录名以 `_` 开头、或叫 `__pycache__`/`.pytest_cache`/`node_modules`/`.ipynb_checkpoints`、或含「工作区」「临时」「tmp」 → 整个目录视为过程目录，其下文件 PLACE（`--dirs` 时连同目录一起搬）。
- `00_`/`01_`…`99_` 开头的业务目录不算过程目录，即使名字带 `_`。

## 迁移已有烂摊子

历史项目里常有几百个散落脚本（例：`01_Dry_Run_1st\04_Comparison\03_TFL\TFL_SAR复核工作区\` 下 600+ 个 py/json）。处理顺序：

1. `scan` 出清单，按目录聚合给用户看，**说清搬动后原脚本里的相对路径可能失效**；
2. 先问清范围：全搬，还是只搬纯脚本数据（`--only-ext .py,.json,.txt`）。历史工作区里的 `.docx/.pdf/.png` 多是源文件副本或截图，用户常要求留在原地；
3. 用户同意后再 `--apply`，一次搬一个工作区，搬完 `check`；顺手删掉搬空后的空目录（`Get-ChildItem -Recurse -Directory | Where-Object { -not (Get-ChildItem $_.FullName -File -Recurse) } | Remove-Item`）；
4. 交付物（`-zpj2026xxxx.docx`、核对 md）先确认已经在源文件旁边，再搬过程目录；
5. 需要回退用 `undo`，manifest 里记了每个文件的原始绝对路径。

实测量级：一个 `TFL_SAR复核工作区` 有 1270 个过程文件，按 `.py/.json/.txt` 过滤后 911 个、约 340 MB（json 提取结果占大头）；搬完原目录只剩 91 docx、52 pdf、190 png、17 md、8 xml。

## 常见坑

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 过程文件夹被业务清理顺手删掉 | 建在业务目录里（如 `05_SAP & TFLs\1127申办方回复\_zpj20261201\`），清目录时连同删除 | 必须建在工作区根；交付物另存一份到源目录 |
| 脚本搬到新目录后跑不起来 | 脚本里写死了旧绝对路径、或 import 同目录其它脚本 | 用 `pathlib.Path(__file__).parent` 定位脚本同目录；路径参数从命令行传 |
| 搬完 Word 打不开 | 搬动时文件正被 officecli/Word 占用，或只搬了 docx 没搬同名的 `word/` 解包目录 | 搬前 `officecli close <docx>`；`--apply` 会把同名解包目录一起算进过程目录 |
| `check` 把模版报成过程文件 | 模版库 `.docx` 名字不带 `-zpj日期` | 模版库放项目根/固定目录并在 `.aiignore` 里列白名单（脚本支持 `<root>\.aiignore`，一行一个 glob） |
| 交付物留在过程目录里被一起清掉 | 只做了 `--apply` 没先复制交付物 | 流程顺序固定：先归位交付物，再搬过程文件 |
| 业务说明被当成过程文件搬走 | `.txt` 一律当命令输出 | 按上面的 `.txt` 判定规则，只认输出样式的名字；误搬了用 `undo` 回退 |
| 搬完业务目录里剩一堆空文件夹 | 只搬了文件，没清目录 | 搬完删空目录（只删真的空的） |

## 与其它 skill 的配合

- `sap-comment-review`：extract/triage/retime/verify 的 dump、脚本、临时 docx 全进 `_AI过程文件\<日期>_SAP修订\`；只要 `<原名>-<缩写><日期>.docx` 与逐条记录 md 进源目录。
- `tfl-framework-review`：同上；它的 `_zpjTFL<日期>/` 工作目录应建在 `_AI过程文件\` 下，不要建在 `05_SAP & TFLs\` 里。
- `project-cleanup-cdisc`：清理时把 `_AI过程文件` 视为「AI 工作区」，默认隔离而不是删除。
