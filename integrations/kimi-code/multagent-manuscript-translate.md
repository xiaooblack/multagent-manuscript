---
name: multagent-manuscript-translate
description: Translate a Chinese scientific manuscript or newly added sections into a first English draft using the multagent-manuscript workflow and its established scientific style rules
type: prompt
whenToUse: When the user wants a first English translation from a Chinese manuscript, or only the initial translation stage before multi-agent polishing
arguments:
  - task
---

# multagent-manuscript-translate（第一版英文翻译）

用户原始要求与文件路径：$ARGUMENTS

这是 `multagent-manuscript` 的 `translate` 模式的可用别名命令。完整规则请遵循：

- `${KIMI_SKILL_DIR}/multagent-manuscript/SKILL.md` 第 3 节（translate 模式）
- `${KIMI_SKILL_DIR}/multagent-manuscript/translate/SKILL.md`（子流程说明）
- `${KIMI_SKILL_DIR}/multagent-manuscript/references/translation_style.md`
- `${KIMI_SKILL_DIR}/multagent-manuscript/references/prompt_templates.md`

以当前中文源稿的内容和进度为准，术语严谨、用词基本通俗、长短句搭配，不改变内容、逻辑、数值、方向和语气强弱。按章节分派 3–5 个并行翻译代理，分别输出 `rev_init_TX.json`。

脚本调用（共享父 skill 的实现）：
- 抽取：`${KIMI_SKILL_DIR}/multagent-manuscript/scripts/extract_docx.py`
- 校验：`${KIMI_SKILL_DIR}/multagent-manuscript/scripts/validate_revisions.py`
- 写回：`${KIMI_SKILL_DIR}/multagent-manuscript/scripts/build_docx.py`（输出新文件，不覆盖原稿）
- 视觉验证：`${KIMI_SKILL_DIR}/multagent-manuscript/scripts/verify_word.py`

**只想翻译新增的一节时**：必须用 `--ranges` 或明确的 ID 列表限定该节，**不要**用 `--all-prose`。未指定范围时先确认并报告将修改的段落 ID，其他已调整好的英文保持原文和格式不动。

已有 MathType/OMML 对象原样保留；普通文本上下标用 `<sup>`/`<sub>`（Word `vertAlign`），不得出现 Unicode 上下标字符；不编造文献。
