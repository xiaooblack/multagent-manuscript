---
name: multagent-manuscript-polish
description: Multi-agent cross-review and polishing of an existing English scientific manuscript with independent physics and language reviewers, using the shared multagent-manuscript workflow
type: prompt
whenToUse: When the user wants multi-agent cross-review and polishing of an existing English manuscript, not just a single-pass rewrite
arguments:
  - task
---

# multagent-manuscript-polish（多代理交叉打磨）

用户原始要求与文件路径：$ARGUMENTS

这是 `multagent-manuscript` 的 `polish` 模式的可用别名命令。完整规则请遵循：

- `${KIMI_SKILL_DIR}/multagent-manuscript/SKILL.md` 第 4 节（polish 模式）
- `${KIMI_SKILL_DIR}/multagent-manuscript/polish/SKILL.md`（子流程说明）
- `${KIMI_SKILL_DIR}/multagent-manuscript/references/polish_style_guide.md`
- `${KIMI_SKILL_DIR}/multagent-manuscript/references/prompt_templates.md`

必须完整执行：抽取 → 并行初改 → 物理/语言独立审核 → 主代理裁决 → resume 原修改代理二轮修订 → 写回验证，不要只做单遍改写。

脚本调用（共享父 skill 的实现）：
- 抽取：`${KIMI_SKILL_DIR}/multagent-manuscript/scripts/extract_docx.py`
- 校验：`${KIMI_SKILL_DIR}/multagent-manuscript/scripts/validate_revisions.py`
- 写回：`${KIMI_SKILL_DIR}/multagent-manuscript/scripts/build_docx.py`
- Word 实机/视觉验证：`${KIMI_SKILL_DIR}/multagent-manuscript/scripts/verify_word.py`

**只想打磨一节时**：必须用 `--ranges` 或明确的 ID 列表限定该节，**不要**用 `--all-prose`。未指定范围时先确认并报告将修改的段落 ID，其他段落保持原文和格式不动。

底线：不覆盖用户原中英文稿；保留用户手动改过的旧英文和 MathType 对象；上下标必须是 Word `vertAlign`；不编造文献；不强杀 Word 进程。
