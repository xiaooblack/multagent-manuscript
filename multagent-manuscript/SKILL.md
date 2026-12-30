---
name: multagent-manuscript
description: |
  Multi-agent translation and polishing of scientific manuscripts, built for Chinese-to-English
  academic writing (especially physical oceanography and geophysics). Currently optimized for
  Word DOCX workflows, while the agent orchestration and placeholder-based editing approach
  can extend to other manuscript formats.
  Two main functions: (1) translate a Chinese source into a first English draft following
  the author's established scientific style, and (2) coordinate several agents (section
  revisers plus independent physics and language reviewers) to polish an existing English
  draft through structured cross-review and adjudication. Supports end-to-end runs or
  independent stages (translate / polish / verify). Preserves MathType OLE equations,
  native Word OMML equations, figures, EndNote field codes, hyperlinks, superscripts,
  subscripts and paragraph styles, and writes a NEW DOCX without modifying the source.
---

# multagent-manuscript

召集多个 agent 翻译和打磨英文稿，同时保证 Word 里的公式、图片、域代码、超链接和上下标不被破坏。

核心设计原则：**Agent 只编辑带标记的字符串，不直接编辑 `.docx`。** 所有 MathType/OMML/图片/域/超链接在抽取时变成 `[[EQn]]`、`[[FIGn]]`、`[[FIELDn]]`、`[[LINKn]]`、`[[NOTEn]]` 占位符，写回时逐个还原为原始 XML 元素的深拷贝。普通文本格式用 `<i>`、`<sup>`、`<sub>`、`<sym>` 标签表示（上标下标必须是 Word 的 `vertAlign` 属性，不允许 Unicode 的 `²`、`⁻`、`ᵢ` 之类字符）。

## 0. 范围确认（必须执行，防止误改全篇）

- **只想改一节或一段时**，必须用 `--ranges <索引>` 或明确的段落 ID 列表限定范围，**禁止使用 `--all-prose`**。其他段落保持原文和格式不动。
- **未明确范围时**，先向用户确认是处理全篇还是指定小节；在自动模式下不能提问时，先根据用户描述定位小节并报告将修改的段落 ID，再开始处理，不得直接按全篇处理。
- `--all-prose` 只用于确实要处理全部安全正文段落的任务（它会选中全部正文与图注，但不会改标题、作者、独立公式段、纯图片段和参考文献）。
- 标题、作者、独立公式段、纯图片段和参考文献默认不修改，除非用户专门要求改文献。

## 1. 调用模式

用户说"翻译一篇中文稿"、"把英文稿按中文重新润色"、"召集 agents 讨论打磨"、"检查 Word 公式和上下标"时，分别对应下列模式。既可一次性跑完（`all`），也可只跑其中一段（`translate` / `polish` / `verify`）。

### 斜杠命令（当前客户端可直接调用）

| 命令 | 用途 |
|---|---|
| `/multagent-manuscript-translate <中英文稿路径与要求>` | 只生成第一版英文翻译稿 |
| `/multagent-manuscript-polish <英文稿路径与要求>` | 多代理交叉打磨现有英文稿 |
| `/multagent-manuscript-all <中英文稿路径与要求>` | 翻译 → 打磨 → 验证一条龙 |
| `/multagent-manuscript-verify <待检查DOCX路径与锚点>` | Word 实机与视觉验证 |

这 4 个别名都是注册在用户级 skills 根目录下的**扁平 skill**（`multagent-manuscript-polish.md` 等），实测可被当前 Kimi Code Desktop 正常加载；也可以用 `/skill:multagent-manuscript-polish <要求>` 形式调用。它们只负责模式调度，共用本目录下的全部脚本和参考文件。

另外也保留了目录式子技能 `translate/SKILL.md`、`polish/SKILL.md`、`all/SKILL.md`、`verify/SKILL.md`，供支持动态子技能命令的新版 CLI 使用 `/multagent-manuscript.polish` 这类点号命令；在当前 Desktop 客户端如果点号子技能不自动弹出，请直接使用上面的别名命令，或 `/skill:multagent-manuscript <模式与要求>`（例如 `/skill:multagent-manuscript polish 处理这个英文稿`）。目录内容变更后若列表未刷新，可执行 `/reload` 重载技能目录。

### 各模式产物

| 模式 | 何时使用 | 主要产物 |
|---|---|---|
| `translate` | 以中文源稿为准，按用户既定标准生成第一版英文（可增量只翻译新增章节） | `rev_init_T*.json` 初版英文标记文本（以及可选新 DOCX） |
| `polish` | 英文初稿已存在，需要多代理交叉润色 | `rev_final_T*.json` 终版标记文本（以及可选新 DOCX） |
| `all` | 先 `translate` 再 `polish`，最后 `verify` | 新英文 DOCX + 验证报告/渲染图 |
| `verify` | 只检查已有 DOCX 的公式数量、上下标、样式，或渲染关键段落 | Word 检查输出 + 段落 PNG |

必须遵守的总规则：

- **不要覆盖用户的原始中英文稿。** 默认生成新文件，输出文件名不要带 `Updated` 等后缀；只有用户明确要求覆盖旧交付文件时才覆盖，且必须先检查没有 `~$` 锁文件。
- **用户手动调整过的旧英文和 MathType 对象必须原样保留。** 以用户指定的"当前文件"为准，不能拿历史版本覆盖用户后来编辑的内容。
- 术语严谨、可重复，不为避免重复而乱换同义词；不改变中文的内容、逻辑、数值、因果方向和语气强弱（`may`/`suggests`/`more likely`/`can` 不能随意删改）。
- 避免无依据的形容词/副词强化与堆砌（如无数据支持的 `dramatic`、`remarkable`、`very`、`extremely` 等），程度表达必须与中文或数据一致，优先用名词、动词和具体数值表达强弱。专业术语中的必要复合修饰，以及中文明确给出的程度（如“显著”“约两倍”“超过 6 倍”）必须保留，不能为了“去形容词”删掉真实的程度含义。
- 少用非必要连字符、冒号、分号、破折号。多文献括号引用内部的分号 `(A 2001; B 2010)` 和参考文献表本身的标点属于规范格式，不要删。范围用 `to`（`2 to 200 km`、`Figs. 3a to 3c`）；复合形容词保留必要连字符（`near-inertial`、`high-frequency`、`low-pass`、`coarse-grained`）；负号用 `−`，指数用 `<sup>-1</sup>`。
- 做完整流程时，在临时工作目录（如 `%TEMP%\docx_polish_work\run_xxx` 或用户指定目录）写中间产物，结束后清理临时目录，只在交付位置留下新 DOCX 和必要的验证产物。
- 需要用户输入/选择时不要擅自猜测科学事实或编造文献。若处于自动模式不能提问，要按"证据优先 + 明示假设"的方式处理并在交付说明里列出来。

## 2. 工作目录契约（各模式可独立续跑的关键）

`scripts/extract_docx.py` 生成以下文件，后续模式都直接复用这些状态文件，不需要重新读原稿：

- `editable_items.json`：可编辑段落的标记文本、原文纯文本、占位符映射、段落样式、风险标记。
- `docx_info.json`：源文件绝对路径、SHA256、整篇结构扫描（公式/图/域/批注/修订/隐藏文字数量）和警告。
- `en_full_original.txt` / `zh_full.txt`：带 `[P###]` / `[Z###]` 编号的全文上下文，供审核员理解跨段落衔接。
- 代理产物：`rev_init_T*.json`、`review_phys*.json`、`review_flow*.json`、`round2_brief_T*.md`、`rev_final_T*.json`。

每次给代理发任务时，明确写出它只负责哪些段落 ID、只能写哪个输出 JSON，以及必须调用 `validate_revisions.py` 中的 `check_item` 自检。

## 3. `translate` 模式（第一版英文稿）

目标：按 `references/translation_style.md` 的标准，把中文稿译成自然、专业、逻辑不走样的第一版英文。

1. **准备基线 DOCX**：如果已有英文稿或模板，用它做基线（保留其中的 MathType、图片、样式和参考文献）。若中文新增了英文里还没有的段落，先在基线副本里用同类型英文段落的 `w:pPr` 和干净 `rPr` 新建/插入段落，**不要从中文运行复制 `rPr`**（会把中文粗体、字号、上下标带进来）。
2. **抽取**：
   ```bash
   python scripts/extract_docx.py --english <基线.docx> --chinese <中文稿.docx> \
       --workdir <workdir> [--all-prose 或 --ranges <索引列表>] [--pairs <英:中,英:中>]
   ```
   阅读 `docx_info.json` 的结构扫描和警告，确认公式、图、EndNote 域、批注和修订的状态。
3. **分派翻译代理**：按逻辑章节分 3–5 个并行 Agent，每个负责互斥的一组 ID。给每个代理以下输入：`references/translation_style.md`、该组的中文源文本、对应英文参考段落（若有）和 `en_full_original.txt` 上下文。要求按 `rev_init_TX.json` 输出（格式见第 7 节），且不得改动他人 ID 或 `.docx` 文件。
4. **校验与构建（可选）**：需要直接出 Word 时，运行 `scripts/validate_revisions.py` 后 `scripts/build_docx.py` 生成新文件。
5. **公式说明**：本版本写回时**原样保留基线里已有的 MathType/OMML 对象**。中文 OMML 会被线性化成 `[[MATH: ...]]` 供翻译代理理解含义，但"把中文 OMML 直接注入全新英文段落"的自动化写入还属于后续扩展，当前先由主代理在基线副本中插入这些公式对象，或在交付说明里提示用户后续手动调整。

## 4. `polish` 模式（多代理交叉打磨）

### 阶段 A：并行初改（Revisers）

- 给每个修改代理输入：`references/polish_style_guide.md`、该组的 `zh_source`、`en_annotated`（含占位符和标签）、全文上下文文件。
- 每个代理写 `rev_init_TX.json`，自检 `check_item` 通过后才算完成。
- 主代理用 `scripts/validate_revisions.py` 合并检查，并统计平均句长、短句数、数字差异（数字增删要逐项人工确认是有意合并重复还是误删）。**句长统计只是诊断参考，不设硬性上下限，不作为通过/不通过的判据；只有占位符、标签配对、Unicode 上下标和结构完整性才是硬性校验。**

### 阶段 B：独立交叉审核（Reviewers）

- 物理审核（建议 1–2 个）：核对中文忠实度、数值、正负号/通量方向、机制因果、语气强弱、引用与文献表对应、行内公式占位符与物理量配对。允许审核员只读方式解包验证 MathType/图件。
- 语言审核（建议 1–2 个）：检查句子是否过碎或过长、主从层次、Given–New 衔接、重复锚点和句首连接词、连字符/冒号/分号、跨章节术语一致性、图注是否清楚且逐 panel 可读。
- 输出统一为 `{"reviews":[{"id","verdict","issues","recommended_full_text"}],"cross_notes":[...]}`（见 `references/prompt_templates.md`）。`recommended_full_text` 必须过 `check_item`。

### 阶段 C：主代理裁决 + 第二轮简报

按下面的优先级裁决审核员之间的冲突，并写进每组的 `round2_brief_T*.md`：

1. MathType 二进制内容、图件真实曲线、中文原意与语气强弱 > 语言风格建议。
2. 语言审核的句长节奏、层次和衔接改进原则上采纳，但不能推翻物理审核核实过的事实。
3. 同一段收到多份 `recommended_full_text` 时，由原修改代理合并优点，不要机械二选一。
4. 把 `cross_notes` 按其中出现的段落 ID（`p\d{3}`）路由给对应负责的修改代理，不要漏掉跨章节问题。

### 阶段 D：resume 原修改代理做二轮修订

用 `Agent(resume=...)` 唤醒原修改代理（保留它第一轮的上下文和判断），输入它的 `round2_brief_TX.md` 和裁决规则，输出 `rev_final_TX.json`，并在 `notes` 里说明关键冲突如何取舍。

### 阶段 E：写回与验证

```bash
python scripts/validate_revisions.py --workdir <workdir> rev_final_T1.json rev_final_T2.json ...
python scripts/build_docx.py --workdir <workdir> --output <新文件.docx> rev_final_T*.json
python scripts/verify_word.py --docx <新文件.docx> [--anchors "锚点1;锚点2"]
```

验证未通过就先定点修复再重跑，不能把未经验证的文档交给用户。

## 5. `verify` 模式

- 脚本级检查：公式/图片/域计数、ZIP 完整性、非目标段落文本不变、逐字符格式与占位符顺序一致（`build_docx.py` 内置）。
- Word 实机检查：`scripts/verify_word.py` 只读打开（输出页数、InlineShapes/OLE 数、OMath 数、超链接数、批注/修订数、上标查找结果）。
- 视觉检查：给 `--anchors "独特短语1;独特短语2"` 后，脚本用 Word 原生 `Find` 定位段落、`CopyAsPicture` 抓矢量 EMF，再用 GDI+ 渲染 PNG，最后用 `ReadMediaFile` 目检公式、斜体、上下标、行距和分页。**强烈建议至少渲染 1 个公式密集段 + 1 个上下标密集段 + 1 个用户特别指出的问题段。**

## 6. Word/Windows 安全红线（必须遵守）

- **禁止强杀打开着目标文档的 Word 进程**（会在注册表 `Resiliency` 里留下崩溃恢复记录，使后续隐藏打开卡死）。如果意外出现"上次打开出现严重错误，是否仍要打开它"的隐藏提示，应通过可见 Word 界面正常回答或仅清理注册表中明确指向该测试文件的恢复条目，绝不能误动用户其它文件或加载项。
- 不要遍历整个 `doc.Paragraphs` 逐段 COM 读取（本机实测会卡死）；用原生 `Find` 定位。
- `doc.Close(False)` → `app.Quit()` → 解除引用并 `gc.collect()`。等 Word 自己退出，最后检查 `~$` 锁文件是否消失（删除锁文件时 bash 路径用单引号，避免 `$` 变量展开）。
- 不依赖 Word 的 PDF 导出筛选器做验证（本机实测失败/卡死）；用上面的 EMF→PNG 渲染替代。
- 用户自己的 Word、PowerPoint 进程绝不能误杀。必须清理后台实例时，先核对 PID、启动时间、父进程和窗口句柄，确认是本任务 `DispatchEx` 启动的无窗口实例。

## 7. 修订 JSON 格式（代理输出统一格式）

纯 UTF-8 JSON 数组，用 Python `json.dump(..., ensure_ascii=False, indent=2)` 写文件：

```json
[
  {"id": "p063", "revised": "Figure 4a shows ... kg<sup>-1</sup>.", "notes": "简述合并了哪些意见、如何裁决冲突"}
]
```

校验要求（由 `validate_revisions.py` 强制执行）：占位符的多重集和左右顺序必须与原文完全一致、不得新增或遗漏、不得被标签包裹；`<i>`/`<sup>`/`<sub>`/`<sym>` 标签必须配对；不允许出现 Unicode 上下标字符；含域代码/批注/修订的不安全段落默认跳过并报告。

## 8. 后续扩展路线（当前版本有意保持精简）

- 中文 OMML 直接注入新英文段落（使 `translate` 全程无需手工准备公式）。
- EndNote 活域内的引用文字局部编辑与参考文献自动补全工具（Crossref/OpenAlex 检索）。
- 学科术语包与期刊风格包（JPO/GRL/其他领域复用主流程）。
- 质量指标面板与更多版面批量渲染。

## 附：脚本依赖

- 基础（抽取/校验/写回）：Python ≥ 3.9 + `lxml`。
- Word 实机/视觉验证：Windows + Microsoft Word + `pywin32`（可选，非 Windows 可跳过此步）。
- 所有脚本都只读源 DOCX，输出写到新文件；所有中间产物可由临时工作目录独立续跑。
