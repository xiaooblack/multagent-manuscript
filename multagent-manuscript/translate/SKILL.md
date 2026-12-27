---
name: translate
description: Translate a Chinese scientific manuscript (or its new sections) into a first English draft following the established scientific style and DOCX formatting rules
type: prompt
whenToUse: When the user wants a first English translation from a Chinese DOCX manuscript, or wants only the initial translation stage before multi-agent polishing
arguments:
  - task
---

# Translate mode — 生成第一版英文稿

用户原始要求与文件路径：$ARGUMENTS

执行本 skill 的父流程 `${KIMI_SKILL_DIR}/../SKILL.md` 第 3 节（`translate` 模式），并遵守以下要点：

1. 以当前中文源稿内容和进度为准，术语严谨、用词基本通俗、句式长短搭配，不改变内容、逻辑、数值、方向和语气强弱。
2. 参考文件：
   - 翻译标准：`${KIMI_SKILL_DIR}/../references/translation_style.md`
   - 代理提示词：`${KIMI_SKILL_DIR}/../references/prompt_templates.md` 第 1 节
3. 先确认本次任务的中英文稿路径、范围（全篇还是指定章节）、输出文件名和是否有需要保留的旧英文/MathType。
4. 用 `${KIMI_SKILL_DIR}/../scripts/extract_docx.py` 生成带占位符的段落（`--english <基线.docx> --chinese <中文稿.docx> --workdir <workdir> [--ranges ... 或 --all-prose] [--pairs ...]`），按章节分派 3–5 个并行翻译代理，各写 `rev_init_TX.json`。
5. 需要直接出 Word 时，运行 `${KIMI_SKILL_DIR}/../scripts/validate_revisions.py` 和 `${KIMI_SKILL_DIR}/../scripts/build_docx.py`，输出到**新文件**，不覆盖用户原稿。
6. 已有 MathType/OMML 对象原样保留；普通文本上下标用 `<sup>`/`<sub>`（Word `vertAlign`），不得出现 Unicode 上下标字符。
7. 完成后按用户要求做术语、数值、引用和格式检查；需要视觉验证时调用父 skill 的 `verify` 子命令或 `${KIMI_SKILL_DIR}/../scripts/verify_word.py`。
