# 英文稿打磨标准（Polish Mode）

目标：让英文像中文一样能“顺着思路滑下去”，同时保证物理含义、专业术语和格式不走样。

## 1. 要解决的三类结构性问题

### 1.1 短句过碎（choppy / staccato）

中文用流水句承载“现象 → 对比 → 推导 → 结论”的完整推理链，初译英文却常把它切成一串 10–15 词、主谓结构雷同的独立简单句。每个句号都相当于一次思维刹车。修改方向：用自然的从句、分词短语或 `with ...` 结构把一条推理链接续起来，而不是每十来词就另起一个主语。

### 1.2 主次分层缺失

把前提、对比和补充细节放进从句或状语结构，核心物理结论留在主句。现象、数值补充、转折、结论不应全部以同等分量的主句平铺。避免把机械清单式英语当成"简洁"。

### 1.3 靠连接词硬粘，缺少 Given–New 接力

让上一句结尾的新概念自然成为下一句的已知起点（`This offset`、`Such steepening`、`This exchange`、`The resulting flux`），而不是频繁更换主语后靠 `In contrast`、`Meanwhile`、`Therefore`、`Despite this`、`Furthermore` 强行粘合。减少同段内无意义重复的短语（例如连续四次 `at all three depths`、反复 `from ITs to the balanced flow`），同时避免连续几段用同一个 `To examine...` / `To investigate...` 开头。

**用户认可的改写示例**（这是本项目里实际采用的目标风格）：

原稿：
> In the tidal experiment UNF-T, KE and APE are exchanged in opposite directions at all three depths. KE exchange is negative at all three depths, showing that ITs supply kinetic energy to the balanced flow. APE exchange is positive at all three depths, showing that the balanced flow supplies APE to ITs. Its magnitude decreases from the mixed layer into deeper water. The positive APE exchange offsets part of the negative KE exchange. Considering KE alone would therefore overestimate the net energy input from ITs to the balanced flow. Despite this offset, the net mechanical energy exchange (KE + APE) remains negative at all three depths, indicating a net input of mechanical energy from ITs to the balanced flow.

目标风格：
> In the tidal experiment UNF-T, KE and APE are exchanged in opposite directions at all three depths, with ITs supplying KE to the balanced flow while extracting APE from it. Although the positive APE exchange weakens with depth, it partly offsets the negative KE exchange, so diagnosing KE alone would overestimate the net energy input from ITs. Even with this offset, the net mechanical energy exchange (KE + APE) remains negative at all three depths, indicating an overall transfer of mechanical energy from ITs to the balanced flow.

要点：字数更少、信息不丢、主从分明、因果链顺滑，且没有冒号分号和生僻词。

## 2. 防止矫枉过正

- **不要把所有句子都改成 35–70 词的大长句。** 真实项目中第一轮初改平均句长一度升到 33.5 词，被语言审核员拆回约 25 词后才自然。目标是长短句有节奏：多数 20–35 词，重点结论可用 10–22 词的短句，个别复杂逻辑可达 40 词左右。
- **以上词数只是诊断信号和修改参考，不是硬性上下限。** 不要为了凑词数机械拆分或合并句子；只要逻辑自然、主从清楚、信息完整，短于 12 词或长于 50 词的句子都可以保留。脚本输出的句长统计只用于发现成串的碎句或长句链，不参与通过/不通过的硬性判定。
- 不要机械套 `Although X, Y ... Even with this ..., Z` 模板到每一个讨论相反输送的段落。术语可重复，句式不必复制。
- `while` / `whereas` 只在真有对比或同时关系时用，不要用于纯递进或因果连接，防止制造假的对比（例如把 Fv 和 Fd 硬拉成对比项）。
- `which` / `this` / `they` / `it` 的先行词必须明确（例如 `...nonlinear steepening and topographic scattering..., which excite high-mode ITs` 主语不清时，应改为 `These processes generate high-mode ITs`）。

## 3. 科学忠实度底线

- 数值、深度、尺度范围、阈值、模态数、坐标、倍数、百分数、正负号和传递方向不能变。范围用 `to` 表示，单位指数用 `<sup>`。
- 正向串级 = 向小尺度（`forward cascade`），逆向串级 = 向大尺度（`inverse cascade`）。不要用 `reverse cascade` 当作 `inverse cascade` 的同义词。
- 波流交换的正负号约定与空间通量的正负号约定是两套定义，引用时必须分别忠于中文原句，不能互相套用。
- 语气强弱不变：`can modulate` 不能丢 `can`，`generally not equipped` 不能改成绝对禁止，`more likely`/`may`/`suggests` 不能写成已证实。
- 保留所有正文引用（作者和年份），不要因合并重复句而丢引文；正文引用必须能在文献表中找到条目。
- 为了表述准确，专业术语可以且应当重复使用，不要用近义词替换来“丰富词汇”。同时避免无依据的形容词/副词强化与堆砌（如没有数据支持的 `dramatic`、`remarkable`、`very`、`extremely` 等）；程度表达必须与中文或数据一致，优先用名词、动词和具体数值表达强弱。专业术语中的必要复合修饰，以及中文明确给出的程度（如“显著”“约两倍”“超过 6 倍”）必须保留，不能为了“去形容词”删掉真实的程度含义。

## 4. 标点与术语

- 正文和图注不用冒号，非引用分号不用，破折号不用；多文献括号引用内部的分号保留（`(Wang et al. 2007; Tian et al. 2009)`）。
- 单位说明写 `in units of s<sup>-5</sup>` 而不是 `units: s-5`。
- 保留必要复合形容词和实验编号连字符（`near-inertial`、`high-frequency waves`、`low-pass filter`、`coarse-grained`、`third-order`、`zero-phase`、`UNF-NT`、`LP48-NT`）；名词形态不加连字符（`at high frequencies`、`at small scales`），`nontidal` 不连写。
- 图号：句首 `Figure`/`Figures`，句中或括号内 `Fig.`/`Figs.`，连续范围用 `to`（`Figs. 1c to 1e`），非连续图版用逗号（`Figs. 3e, f`）。
- 普通文本上标下标只用 `<sup>` / `<sub>` 标签（最终成为 Word `vertAlign`），不得出现 Unicode 上下标字符。变量斜体，数字、单位和编号下标正体。`<sym>` 包裹的 Cambria Math 符号必须保留。
- `[[EQn]]`、`[[FIGn]]`、`[[FIELDn]]`、`[[LINKn]]`、`[[NOTEn]]` 占位符的数量、顺序、含义和相邻空格必须与原文完全一致，禁止增删、交换位置或包进标签里。

## 5. 图注

- 保留 `Fig. N.` 开头、全部 panel、单位、符号约定、颜色线型、截断值和深度。
- 每个 panel 可用独立短句或平行结构描述，不要把多个 panel 拼成 95–133 词的一整串长句。
- 范围写 `(a) to (c)` 或自然句式，不用 `(a–c)`。

## 6. 审核代理的检查重点

- 物理审核：先事实后文字，可只读解包核对 MathType/图件；指出被削弱的限定词、被改动的方向、数值丢失、公式占位符错配。
- 语言审核：句子节奏、主从层次、Given–New、重复锚点、连接词滥用、连字符和术语跨段一致性；通过 `cross_notes` 记录跨段落问题并带上段落 ID。
