---
name: verify
description: Verify a manuscript DOCX with Microsoft Word (read-only) and render selected paragraphs to PNG to inspect MathType equations, fonts, superscripts, subscripts and layout without relying on PDF export
type: prompt
whenToUse: When the user wants to check an existing DOCX for formula/object integrity, superscript and subscript formatting, or wants visual paragraph rendering after translation or polishing
arguments:
  - task
---

# Verify mode — Word 实机与视觉验证

用户原始要求与文件路径：$ARGUMENTS

执行：

```bash
python "${KIMI_SKILL_DIR}/../scripts/verify_word.py" --docx "<待检查.docx>" [--anchors "独特短语1;独特短语2"]
```

- 只读打开 Word，输出页数、InlineShapes/OLE 公式数、OMath 数、超链接数、批注/修订数，并检查指定上标样例（默认 `-9`）。
- 传入 `--anchors` 后，用 Word 原生 `Find` 定位段落，`CopyAsPicture` 抓矢量 EMF，再用 GDI+ 渲染 PNG；最后用 `ReadMediaFile` 目检公式、斜体、上下标和行距。建议至少覆盖一个公式密集段、一个上下标密集段和一个用户特别指出的问题段。
- 不需要也不应强行使用 Word 的 PDF 导出功能。

安全要求：不强杀 Word 进程；检查结束确认 Word 正常退出且 `~$` 锁文件消失；如果发现隐藏的崩溃恢复提示，按父 skill `${KIMI_SKILL_DIR}/../SKILL.md` 第 6 节处理，不要误动用户其它文件或进程。
