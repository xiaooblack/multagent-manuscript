# multagent-manuscript

[![License: MITNC-1.1](https://img.shields.io/badge/License-MITNC--1.1-red.svg)](https://github.com/the-shop/mitnc/blob/v1.1/LICENSE)

多 Agent 协作的学术稿件翻译与打磨工作流，以物理海洋学论文的实际流程为原型。核心内容是**可移植的 Markdown 工作流 + Python 脚本**，不绑定 Kimi Code，任何 agent 都可以读取并使用。

An agent-agnostic workflow for translating and polishing scientific manuscripts with multiple agents, distilled from a real physical oceanography manuscript project. The core is a **portable Markdown workflow plus Python scripts**, not a Kimi Code-only package.

---

## 核心能力 / What it does

- **translate**：按统一标准把中文源稿译成第一版英文，术语严谨、内容逻辑不变。
- **polish**：召集修改代理和独立的物理/语言审核代理交叉打磨，主代理裁决冲突后 resume 原修改代理二轮修订，最后写回并验证 DOCX。
- **all**：先 translate 再 polish，一条龙完成。
- **verify**：Word 实机与视觉验证，检查 MathType 公式、图片、上下标和版面（Windows + Word 环境）。

Two main functions plus end-to-end and verification modes:

- `translate`: first English draft from a Chinese source, with faithful content and logic.
- `polish`: section revisers and independent physics/language reviewers, coordinator adjudication, resumed second-round revision, and a verified DOCX rebuild.
- `all`: translation followed by polishing and verification.
- `verify`: read-only Word checks and paragraph rendering for equations, figures and superscript/subscript formatting (Windows + Word required).

---

## 目录结构 / Repository layout

```text
AGENTS.md                        # 给任意 agent 的使用说明 / for AI agents
INSTALL.md                       # 中英双语安装指南 / bilingual installation guide
LICENSE                          # MIT-NC（非商业使用许可）
README.md                        # 本文件 / this file
multagent-manuscript/            # 核心工作流与脚本（与 Kimi Code 无关）/ core workflow and scripts
├── SKILL.md                     # 主流程与调度规则 / main workflow
├── translate/SKILL.md           # 目录式子流程：翻译 / directory-form translate sub-flow
├── polish/SKILL.md              # 目录式子流程：打磨 / directory-form polish sub-flow
├── all/SKILL.md                 # 目录式子流程：一条龙 / directory-form end-to-end sub-flow
├── verify/SKILL.md              # 目录式子流程：验证 / directory-form verify sub-flow
├── references/                  # 翻译与润色规范、代理提示词 / style guides and prompt templates
├── scripts/                     # 可移植 Python 工具 / portable Python tools
└── README.md                    # 详细中文说明 / detailed Chinese guide
integrations/kimi-code/          # 可选：Kimi Code 斜杠命令 / optional Kimi Code alias commands
├── multagent-manuscript-translate.md
├── multagent-manuscript-polish.md
├── multagent-manuscript-all.md
└── multagent-manuscript-verify.md
```

核心使用不依赖 `integrations/kimi-code/`。其他 agent 只需读取 `AGENTS.md` 和 `multagent-manuscript/SKILL.md`，按 `INSTALL.md` 的步骤安装即可。

The `integrations/kimi-code/` directory is optional. Other agents only need `AGENTS.md`, `multagent-manuscript/SKILL.md` and `INSTALL.md` to use the project.

---

## 快速开始 / Quick start

### 任意 agent / For any agent

```bash
git clone https://github.com/xiaooblack/multagent-manuscript.git
pip install lxml
# 可选，Word 视觉验证 / optional Word visual verification on Windows
pip install pywin32
python multagent-manuscript/scripts/smoke_test.py --english <english.docx> --chinese <chinese.docx> --workdir <workdir>
```

然后把 `multagent-manuscript/` 复制到 agent 的技能/指令目录（如 `.agents/skills/` 或 `~/.kimi-code/skills/`），或让 agent 直接阅读该目录中的 `SKILL.md` 和 `references/`。详细步骤见 `INSTALL.md`。

Copy `multagent-manuscript/` into your agent's skills or instructions directory (for example `.agents/skills/` or `~/.kimi-code/skills/`), or simply ask your agent to read `SKILL.md` and `references/` before starting. See `INSTALL.md` for full instructions.

### Kimi Code 用户（可选斜杠命令）/ Optional Kimi Code commands

将 `integrations/kimi-code/` 下的 4 个别名 `.md` 文件复制到 `~/.kimi-code/skills/`，然后 `/reload`：

Copy the four alias files from `integrations/kimi-code/` into `~/.kimi-code/skills/` and run `/reload` if needed:

```text
/multagent-manuscript-translate <中英文稿路径与要求>
/multagent-manuscript-polish <英文稿路径与要求>
/multagent-manuscript-all <中英文稿路径与要求>
/multagent-manuscript-verify <待检查DOCX路径与锚点>
```

只想处理某一节时，在命令里写清楚节名和“其他段落保持原文和格式不变”，主流程会用 `--ranges` 或段落 ID 列表只处理该节；未明确范围时，不应直接用 `--all-prose` 全篇改写。若只需打磨已有英文的一节而无需翻译，优先调用 `/multagent-manuscript-polish` 而不是 `/multagent-manuscript-all`。

---

## 为什么适合多 agent 使用 / Why it works across agents

- Agent 只编辑带标记的字符串，不直接改 `.docx`：MathType/OMML/图片/EndNote 域/超链接/脚注统一作为占位符，写回时原样还原。
- 普通文本上下标使用真正的 Word `vertAlign` 属性，不使用 Unicode 上下标字符。
- 抽取、校验、写回都有脚本化硬检查，包括占位符顺序、标签配对、逐字符格式比对、非目标段落不变和 ZIP 完整性。
- 润色规范里写明了如何解决“短句碎、信息平权、连接词硬粘”这三类阅读困难，并防止改写成通篇大长句；句长统计只做诊断参考，不设硬性通过线。
- 所有中间状态文件保存在工作目录，可一次性跑完，也可分别调用 translate / polish / verify 各阶段。

Key mechanisms:

- Agents edit marked strings, never the DOCX directly. Opaque objects are preserved as placeholders and restored byte-for-byte where possible.
- Real Word `vertAlign` superscript/subscript formatting, never Unicode superscript/subscript characters.
- Hard structural checks for placeholders, tag pairing, per-character formatting, unchanged non-target paragraphs and ZIP integrity.
- The style guide addresses choppy sentences, flat information hierarchy and connector-heavy prose without forcing every sentence into a long chain. Sentence-length metrics are advisory only.
- Each stage can run independently from the state files in the work directory.

---

## 限制 / Notes and limits

- 不覆盖原始中英文稿，输出总是新文件。Source manuscripts are never overwritten; output is always a new file.
- 不编造文献；新增文献须核实真实书目信息。No fabricated references; added entries must be verified.
- 中文 OMML 直接注入全新英文段落属于后续扩展，当前先由主代理在基线副本中插入公式。Direct injection of Chinese OMML into brand-new paragraphs is a planned extension.
- Word 实机与视觉验证需要 Windows + Microsoft Word + pywin32；其余脚本只需 `lxml`。Word visual verification requires Windows + Microsoft Word + pywin32; other scripts need only `lxml`.
- 不强杀 Word 进程，以免触发崩溃恢复提示。Never force-kill Word processes.

---

## License

本项目采用 **MITNC-1.1（MIT + No Capture）**，全文见 `LICENSE`（官方原文，仅将版权行替换为 `Boyan Wu (xiaooblack)`）。它给未被排除的使用者保留 MIT 式权利，包括修改、分发和商用；但按照第 2 条的行为条件，保留对从事“公众知识捕获后限制公众研究”行为的实验室、关联系统及其爬虫/训练/评测管线的全部权利，Anthropic 在满足这些条件时也在排除范围内。未被排除的独立用户仍可将本项目用于自己的 AI 工具（仅限短暂的会话级推理、临时缓存和依法需要的安全日志），不会因此被禁止。

This project uses **MITNC-1.1 (MIT + No Capture)**, copied verbatim from the official license with only the copyright line replaced by `Boyan Wu (xiaooblack)`. Non-excluded users keep MIT-style rights, including modification, redistribution and commercial use. Section 2 reserves all rights against conduct such as asymmetric research restriction or asymmetric VIP gating by model providers, their controlled groups and covered services. Independent non-excluded users may still use the work with AI services for their own purposes under session-limited inference, transient caching and legally required abuse logging.

MITNC-1.1 是 source-available 许可证，不是 OSI 定义下的开源许可证（GitHub 会显示为 `Other`）。条款本身也不能保证技术上阻止爬虫或下载，实际效力取决于版权法、平台条款和执行情况。官方文本与采用说明见 <https://github.com/the-shop/mitnc>。

MITNC-1.1 is source-available, not OSI Open Source (GitHub shows it as `Other`). The license text alone cannot technically prevent crawling or downloading; practical effect depends on copyright law, platform terms and enforcement. Official text and adoption notes: <https://github.com/the-shop/mitnc>.
