---
name: multagent-manuscript-all
description: End-to-end translation of a Chinese scientific manuscript followed by multi-agent cross-review polishing and Word verification, using the shared multagent-manuscript workflow
type: prompt
whenToUse: When the user wants a complete run from a Chinese manuscript to a polished and verified English DOCX rather than invoking translate and polish separately
arguments:
  - task
---

# multagent-manuscript-all（翻译 → 打磨 → 验证一条龙）

用户原始要求与文件路径：$ARGUMENTS

这是 `multagent-manuscript` 的 `all` 模式的可用别名命令。完整规则请遵循 `${KIMI_SKILL_DIR}/multagent-manuscript/SKILL.md` 第 3、4、5 节以及 `${KIMI_SKILL_DIR}/multagent-manuscript/all/SKILL.md`。

按顺序完成，不要省略中间环节：

1. 执行 `manuscript-translate` 的完整流程，得到第一版英文稿与基线 DOCX。
2. 执行 `manuscript-polish` 的完整流程：初改 → 独立物理/语言审核 → 主代理裁决 → resume 原修改代理二轮修订 → 写回验证。
3. 用 `${KIMI_SKILL_DIR}/multagent-manuscript/scripts/verify_word.py` 做只读检查和关键段落渲染（公式密集段、上下标密集段，以及用户特别指出的问题段）。
4. 交付新的英文 DOCX（不覆盖用户原稿）、修改与验证摘要、需要用户确认的源稿出入（如有）。

**只想处理一节时**：必须用 `--ranges` 或明确的 ID 列表限定该节，**不要**用 `--all-prose`。未指定范围时先确认并报告将修改的段落 ID，其他段落保持原文和格式不动。若只需打磨已有英文的一节而无需翻译，应优先调用 `multagent-manuscript-polish`，不必走完整的 all 流程。

任一阶段未通过校验，不得直接把未验证文档当作完成品交付，先定点修复再重验。
