---
name: all
description: Run the full workflow from Chinese source translation through multi-agent cross-review polishing to a verified new English DOCX, preserving MathType equations, figures, references and formatting
type: prompt
whenToUse: When the user wants an end-to-end run from a Chinese DOCX manuscript to a polished, verified English DOCX, rather than invoking translate and polish separately
arguments:
  - task
---

# All mode — 从中文稿到打磨并验证的完整流程

用户原始要求与文件路径：$ARGUMENTS

按顺序执行本 skill 的两个子流程，全部完成后再交付：

1. 先执行 `${KIMI_SKILL_DIR}/../translate/SKILL.md`（translate 模式），得到第一版英文标记文本和基线 DOCX。
2. 再执行 `${KIMI_SKILL_DIR}/../polish/SKILL.md`（polish 模式）的完整 A–E 阶段（初改 → 交叉审核 → 主代理裁决 → resume 二轮修订 → 写回验证）。
3. 最后执行 `${KIMI_SKILL_DIR}/../verify_word.py`（或本 skill 的 `verify` 子命令），至少检查公式/图片数量、上标属性，并对一个公式密集段和一个上下标密集段渲染 PNG 目检（环境支持时）。
4. 交付：新的英文 DOCX（不覆盖用户原稿）、修改与验证摘要、需要用户确认的源稿出入（如有）。

任一阶段未通过校验，不得直接把未验证文档当作完成品交付；先定点修复再重验。
