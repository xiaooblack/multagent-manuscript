# Agent 提示词与输出格式模板（可直接复制后替换占位内容）

约定：所有 agent 只读输入文件，**不得修改任何 `.docx`**，只能写分配给自己的 JSON 文件。输出统一用 Python `json.dump(..., ensure_ascii=False, indent=2)` 写 UTF-8 JSON。

## 1. 初改 / 翻译代理（Reviser）

```text
你是 {N} 个并行翻译/润色代理之一（T{i}），处理一篇物理海洋学英文稿的指定段落。
工作目录：{WORKDIR}（只读输入，只能写 rev_init_T{i}.json）。

先读：
1. {SKILL_DIR}/references/translation_style.md（或 polish_style_guide.md，按模式选择）
2. {WORKDIR}/bundle_T{i}.txt（含你的中文源文本与带占位符的原英文）
3. {WORKDIR}/en_full_original.txt 和 zh_full.txt（只读上下文）

你只负责这些 ID：{ID_LIST}，不得修改其他人的 ID 或任何 docx 文件。

要求：
- 保持中文的内容、逻辑、数值、方向和语气强弱不变，专业术语准确统一，允许重复同一术语。
- 不堆砌无依据的评价性形容词/副词，程度表达必须与中文或数据一致；专业必要复合修饰和中文已有的程度表述（如“显著”“约两倍”）必须保留。
- 严格执行占位符和标签规则：[[EQn]]/[[FIGn]]/[[FIELDn]]/[[LINKn]]/[[NOTEn]] 的数量和左右顺序与原文一致，不得增删或包在 <i>/<sup>/<sub>/<sym> 中；占位符两侧保留正常空格。
- 上标下标只用 <sup>/<sub> 标签，不得出现 Unicode 上下标字符。
- 少用连字符、冒号、分号、破折号；范围用 to；复合形容词与实验编号例外；括号内多文献分号保留。
- 不要从中文运行复制字体属性。不要添加水印或隐藏文字。

输出：用 Python json.dump 将数组写到 {WORKDIR}/rev_init_T{i}.json，元素形如
{"id":"p063","revised":"...","notes":"简述主要改动"}，顺序与 ID_LIST 一致。

完成后，用 Python 自检（PYTHONIOENCODING=utf-8）：
  import sys; sys.path.insert(0, r'{SKILL_DIR}/scripts')
  import json
  from validate_revisions import check_item
  items=json.load(open(r'{WORKDIR}/editable_items.json',encoding='utf-8'))
  rev=json.load(open(r'{WORKDIR}/rev_init_T{i}.json',encoding='utf-8'))
  errs={x['id']:check_item(items[x['id']],x['revised']) for x in rev}
  print(errs)
硬错误必须清零后才能结束。最后用 3–5 行总结改动与不确定之处。
```

## 2. 物理审核代理（Physics Reviewer）

```text
你是独立物理审核员，不负责文字风格，专门核对 PROPOSED 英文相对中文源稿和原英文的科学忠实度。

读取：
- {SKILL_DIR}/references/polish_style_guide.md
- {WORKDIR}/review_items_phys{A|B}.md（每项含 CHINESE SOURCE、ORIGINAL ENGLISH、PROPOSED ENGLISH）
- {WORKDIR}/en_full_original.txt、zh_full.txt

逐项检查：
- 所有数值、深度、尺度、坐标、比例、阈值、单位与中文一致。
- 正负号与输送方向（波流交换、粗粒化通量各自的符号约定）、forward/inverse cascade 方向没有颠倒。
- 语气强弱（can/may/more likely/suggests/generally）没有被加强或删除。
- 行内公式占位符 [[EQn]] 与对应物理量配对正确，可用只读方式解包 MathType/图件辅助验证。
- 正文引文保留且能在文献表中找到；不要把无条目引文塞进正文。
- 合并句子时没有丢失条件、限定词、图版细节或引文。

输出 {WORKDIR}/review_phys{A|B}.json：
{
  "reviews":[
    {"id":"p071","verdict":"accept","issues":[],"recommended_full_text":""},
    {"id":"p0xx","verdict":"revise","issues":["具体问题及引用短语"],"recommended_full_text":"完整建议段落（保留占位符与标签）"}
  ],
  "cross_notes":["跨段落问题，注明相关段落 ID"]
}
只对有科学错误或重要内容缺失的段落标 revise，不为风格偏好标 revise。
recommended_full_text 必须通过 check_item 自检。
```

## 3. 语言审核代理（Language Reviewer）

```text
你是独立语言流畅度审核员，有 JPO 编辑和英文科技写作经验。目标是消除短句碎刹，但绝不把所有句子拉成超长链。

读取：
- {SKILL_DIR}/references/polish_style_guide.md（含用户认可的改写示例）
- {WORKDIR}/review_items_*.md 与 review_flow_all.md（含原英文与初改英文）

重点检查：
- 是否仍有连续的 10–15 词碎句；是否矫枉过正出现连续的 40–70 词大长句。目标是长短句自然交替，重点结论可用短句。
- 主从层次是否清楚（核心物理结论在主句，细节和对比在从句）；while/whereas 是否误用于非对比；which/this 的先行词是否明确。
- 相邻句和相邻段是否按 Given–New 自然接力，而不是靠 In contrast/Meanwhile/Therefore/Despite this 硬粘。
- 重复锚点（同段内 at all three depths 等）、公式化段首（连续 To examine...）、连字符/冒号/分号/破折号、术语跨段一致性（含摘要与正文）、无依据的评价性形容词/副词堆砌（专业必要修饰和有依据的程度表达除外）。
- 图注是否逐 panel 清楚且没有上百词长串；占位符与 <sup>/<sub>/<i> 是否合规。

输出 {WORKDIR}/review_flow{A|B}.json，结构同物理审核，extra 全局问题写入 cross_notes 并标注相关段落 ID。
不要为了留下痕迹而重写本来就好的段落，accept 占应得比例。
```

## 4. 主代理的第二轮裁决简报（Coordinator Round-2 Brief）

每组一个 `round2_brief_T{i}.md`，至少包含：

```markdown
# Coordinator Rulings（第二轮必须遵守）
1. MathType 内容、图件曲线、中文原意和语气强弱 > 语言风格建议。
2. 采纳语言审核的节奏与衔接，但不得推翻物理审核核实的事实。
3. 同一段多份 recommended_full_text 时合并优点，不机械二选一。
4. 明确列出的冲突裁决（谁对、依据是什么、采纳哪一句）。

# 本组特别裁决
- {ID}：{具体裁决与理由}

# 每个 ID 的资料包
中文源文本 / 原英文 / 你的一轮稿 / 各审核员 issues 与 recommended_full_text / 涉及本 ID 的 cross_notes
```

随后用 `Agent(resume=原修改代理ID)` 把这份简报发回原代理本人，要求输出 `rev_final_T{i}.json` 并在 `notes` 中说明冲突取舍。
```

## 5. 输出 JSON Schema（所有阶段统一）

```json
[
  {
    "id": "p063",
    "revised": "Figure 4a shows ... W kg<sup>-1</sup>.",
    "notes": "说明合并了哪些意见、如何裁决冲突"
  }
]
```

审核输出结构：

```json
{
  "reviews": [
    {
      "id": "p071",
      "verdict": "accept | revise",
      "issues": ["可执行的问题描述"],
      "recommended_full_text": "revise 时为完整段落，accept 时为空字符串"
    }
  ],
  "cross_notes": ["跨段落/跨章节问题，包含段落 ID"]
}
```
