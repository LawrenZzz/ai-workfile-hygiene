# AGENTS.md

这个仓库是一个 **agent skill**，本体是 `SKILL.md`。

- 任何会生成中间文件的活开工前，先读一遍 `SKILL.md`：过程文件（脚本、dump、临时 docx、日志、命令输出）一律进工作区根 `_AI过程文件/<YYYYMMDD>_<任务简称>/`，交付物与源文件同目录并以 `-<缩写><YYYYMMDD>.<ext>` 结尾。
- 脚本 `scripts/ai_files.py`：`scan` / `check` / `place --task 名 [--apply] [--only-ext .py,.json,.txt]` / `undo`。
- 只搬本工具认定的过程文件，业务文件与 `项目说明.txt` 这类不要动；不确定就问。
- 依赖：Python 3.8+，无第三方库。

装成技能：把本目录放到 `~/.agents/skills/ai-workfile-hygiene`（Codex）或对应 agent 的 skills 目录。
