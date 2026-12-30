# For AI agents / 给各类 Agent 的说明

This repository is **agent-agnostic**. You do not need Kimi Code to use it.

本仓库不绑定 Kimi Code。任何支持读取 Markdown 工作流和运行 Python 脚本的 agent，都可以直接使用本项目。

## Core assets / 核心内容

- `multagent-manuscript/SKILL.md` — the complete translation and multi-agent polishing workflow / 翻译与多代理打磨的完整流程。
- `multagent-manuscript/references/` — style guides and agent prompt templates / 翻译与润色规范、各类代理提示词。
- `multagent-manuscript/scripts/` — portable Python tools (`lxml` only for the core path) / 可移植 Python 脚本。
- `integrations/kimi-code/` — OPTIONAL alias commands for Kimi Code only / 仅供 Kimi Code 用户选用的斜杠命令，不是本项目的使用前提。

## How to install / 如何安装

Read `INSTALL.md` (bilingual). In short:

1. Copy `multagent-manuscript/` into your agent's skills or instructions directory (for example `.agents/skills/`, `~/.kimi-code/skills/`, or your project's equivalent directory). If your agent has no skills directory, simply read `multagent-manuscript/SKILL.md` and the `references/` files before working.
2. Install `lxml` (and `pywin32` only if you want Microsoft Word visual verification on Windows).
3. Run `python multagent-manuscript/scripts/smoke_test.py --english <english.docx> --chinese <chinese.docx> --workdir <workdir>` to validate the pipeline before using a real manuscript.

## Non-negotiable rules / 必须遵守的规则

- Never overwrite the user's source manuscripts. Always write a NEW output file.
- Preserve MathType OLE objects, native OMML equations, figures, EndNote field codes, hyperlinks and footnotes as opaque placeholders; never rebuild them from plain text.
- Superscripts and subscripts must be real Word `vertAlign` formatting, not Unicode superscript/subscript characters.
- Do not invent references. Verify real bibliographic data before adding entries.
- Never force-kill Word processes. Clean-close Word after read-only verification.
- Sentence-length metrics are advisory diagnostics, not hard pass/fail criteria.
- Always confirm the intended scope before editing. For section-only work, use `--ranges` or explicit paragraph ID lists and never `--all-prose`; leave every other paragraph unchanged.
- Technical terms may and should be repeated for accuracy, without synonym substitution for variety. Avoid unsupported adjective/adverb intensifiers and stacked evaluative modifiers, while preserving necessary technical modifiers and degree statements supported by the source or data.

## License / 许可

MITNC-1.1 (MIT + No Capture). See `LICENSE` for the full official text (only the copyright line is replaced by `Boyan Wu (xiaooblack)`). Non-excluded users keep MIT-style rights, including modification, redistribution and commercial use. Excluded Parties under Section 2 receive no rights, while independent non-excluded users may still use the work with AI services under session-limited inference, transient caching and legally required abuse logging. MITNC-1.1 is source-available, not OSI Open Source. Official text: <https://github.com/the-shop/mitnc>.
