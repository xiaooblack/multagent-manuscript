# 安装与使用 / Install and Use

本项目由“核心工作流 + Python 脚本”组成，**不要求安装 Kimi Code**。任何能读取 Markdown 指令、运行 Python 的 agent 都可以使用。Kimi Code 的斜杠命令只是可选的便捷入口。

This project is a portable workflow plus Python scripts. **Kimi Code is not required.** Any agent that can read Markdown instructions and run Python can use it. The Kimi Code slash commands are optional conveniences only.

---

## 1. 通用安装（任意 agent）/ Generic installation

### 中文步骤

1. 克隆仓库：
   ```bash
   git clone https://github.com/xiaooblack/multagent-manuscript.git
   ```
2. 把 `multagent-manuscript/` 复制到你自己的 agent 的技能或指令目录，例如：
   - `.agents/skills/`（支持通用 Agent Skills 的工具）；
   - `~/.kimi-code/skills/`（Kimi Code 用户级技能目录）；
   - 当前项目的 `.kimi-code/skills/` 或 `.agents/skills/`（项目级）。
   如果你的 agent 不使用技能目录，直接让它先阅读 `multagent-manuscript/SKILL.md` 和 `multagent-manuscript/references/` 下的规范即可，不必复制。
3. 安装依赖：
   ```bash
   pip install lxml
   # 仅 Windows + Microsoft Word 的实机/视觉验证需要
   pip install pywin32
   ```
4. 用任意一篇测试文稿运行安装自检：
   ```bash
   python multagent-manuscript/scripts/smoke_test.py --english <english.docx> --chinese <chinese.docx> --workdir <workdir>
   ```
   自检包括：抽取段落与占位符 → 原样校验 → 写回新 DOCX → 公式/图片数量比对。
5. 之后告诉你的 agent：“按 `multagent-manuscript/SKILL.md` 的 translate 或 polish 流程处理这篇稿子”，并提供中英文稿路径和范围即可。

### English steps

1. Clone the repository:
   ```bash
   git clone https://github.com/xiaooblack/multagent-manuscript.git
   ```
2. Copy `multagent-manuscript/` into your agent's skills or instructions directory, for example `.agents/skills/`, `~/.kimi-code/skills/`, or the project-level equivalent. If your agent does not use a skills directory, simply ask it to read `multagent-manuscript/SKILL.md` and the files under `multagent-manuscript/references/` before starting.
3. Install dependencies:
   ```bash
   pip install lxml
   # Only needed for Microsoft Word visual verification on Windows
   pip install pywin32
   ```
4. Run the round-trip smoke test on a test document:
   ```bash
   python multagent-manuscript/scripts/smoke_test.py --english <english.docx> --chinese <chinese.docx> --workdir <workdir>
   ```
5. Ask your agent to follow the `translate` or `polish` workflow in `multagent-manuscript/SKILL.md`, and provide the manuscript paths and the scope of work.

---

## 2. Kimi Code 的可选斜杠命令 / Optional Kimi Code slash commands

仅当你使用 Kimi Code 时才需要这一步。将 `integrations/kimi-code/` 下的 4 个 `.md` 文件复制到 `~/.kimi-code/skills/`（与上一步的 `multagent-manuscript/` 目录放在同一级），然后执行 `/reload` 刷新目录。

This step is only for Kimi Code. Copy the four alias `.md` files from `integrations/kimi-code/` into `~/.kimi-code/skills/` (next to the `multagent-manuscript/` directory), then run `/reload` if the catalog does not refresh automatically.

可用命令 / Available commands:

```text
/multagent-manuscript-translate <中英文稿路径与要求>
/multagent-manuscript-polish <英文稿路径与要求>
/multagent-manuscript-all <中英文稿路径与要求>
/multagent-manuscript-verify <待检查DOCX路径与锚点>
```

父命令也可以这样用 / Parent-skill form: `/skill:multagent-manuscript <模式与要求>`。

---

## 3. 运行边界 / Notes and limits

- 不覆盖原始中英文稿，输出总是新文件。Source manuscripts are never overwritten; output is always a new file.
- MathType/OMML/图片/EndNote 域/超链接/脚注在编辑时作为不透明占位符保留。These objects are preserved as opaque placeholders during editing.
- 普通文本上下标使用 Word `vertAlign`，不使用 Unicode 上下标字符。Real Word `vertAlign` formatting is required, not Unicode superscript/subscript characters.
- 句长统计只是诊断参考，不是硬性通过标准。Sentence-length statistics are advisory only.
- 中文 OMML 直接注入全新英文段落的自动化写入是后续扩展，目前先由主代理在基线副本中插入公式。Direct injection of Chinese OMML into brand-new paragraphs is a planned extension; for now a baseline copy is prepared first.
- 不强杀 Word 进程；实机验证后正常关闭 Word。Never force-kill Word; always close it cleanly after verification.
- 许可证为 MITNC-1.1（MIT + No Capture），全文见 `LICENSE`（官方原文，仅替换版权行）。未被排除的使用者保留 MIT 式权利（含修改、分发和商用）；独立非排除用户仍可在会话级推理范围内使用 AI 工具。MITNC-1.1 是 source-available 而非 OSI 开源许可证。The license is MITNC-1.1 (MIT + No Capture), copied verbatim from the official text with only the copyright line replaced. Non-excluded users keep MIT-style rights including commercial use, while independent non-excluded users may still use AI services under session-limited inference. It is source-available, not OSI Open Source.
