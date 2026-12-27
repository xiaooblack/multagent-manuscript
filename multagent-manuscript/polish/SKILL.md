---
name: polish
description: Coordinate multiple reviser agents and independent physics and language reviewers to polish an existing English scientific manuscript, then adjudicate conflicts and rebuild the DOCX without losing equations or formatting
type: prompt
whenToUse: When the user wants multi-agent cross-review and polishing of an existing English manuscript (especially after an initial translation), not just a single-pass rewrite
arguments:
  - task
---

# Polish mode — 多代理交叉打磨英文稿

用户原始要求与文件路径：$ARGUMENTS

执行本 skill 的父流程 `${KIMI_SKILL_DIR}/../SKILL.md` 第 4 节（`polish` 模式），完整跑完以下阶段，不要只做单遍改写：

1. **抽取**：`${KIMI_SKILL_DIR}/../scripts/extract_docx.py` 生成 `editable_items.json`、`docx_info.json`、`en_full_original.txt`（需要中文对照时加 `--chinese` 和 `--pairs`）。
2. **并行初改**：4–5 个修改代理按互斥 ID 分工，遵循 `${KIMI_SKILL_DIR}/../references/polish_style_guide.md`，输出 `rev_init_TX.json`。
3. **独立审核**：物理审核与语言审核分离，重点检查数值/方向/语气/公式配对、句长节奏、Given–New 衔接、重复锚点、连字符和跨章节术语一致性。输出 `review_phys*.json`、`review_flow*.json`。
4. **主代理裁决**：按“MathType 与图件证据 > 中文原意 > 语言风格”处理冲突，写 `round2_brief_TX.md`，把 `cross_notes` 按段落 ID 路由给对应修改代理。
5. **resume 原修改代理二轮修订**：输出 `rev_final_TX.json`，并在 `notes` 说明取舍。
6. **写回与验证**：`validate_revisions.py` → `build_docx.py`（输出新 DOCX）→ `verify_word.py`（只读检查 + 必要的 EMF→PNG 渲染目检）。

安全底线：源中英文稿不覆盖；用户手动改过的旧英文和 MathType 对象保留；上下标必须是 Word `vertAlign`；不编造文献；Word 进程不强杀。
