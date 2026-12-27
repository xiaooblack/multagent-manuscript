---
name: multagent-manuscript-verify
description: Verify a manuscript DOCX with Microsoft Word read-only checks and render selected paragraphs to PNG for MathType equations, fonts, superscripts and subscripts, without relying on PDF export
type: prompt
whenToUse: When the user wants to check a DOCX for formula/object integrity and superscript/subscript formatting, or wants visual paragraph rendering after translation or polishing
arguments:
  - task
---

# multagent-manuscript-verify（Word 实机与视觉验证）

用户原始要求与文件路径：$ARGUMENTS

这是 `multagent-manuscript` 的 `verify` 模式的可用别名命令。完整规则请遵循 `${KIMI_SKILL_DIR}/multagent-manuscript/verify/SKILL.md` 和 `${KIMI_SKILL_DIR}/multagent-manuscript/SKILL.md` 第 5、6 节。

执行：

```bash
python "${KIMI_SKILL_DIR}/multagent-manuscript/scripts/verify_word.py" --docx "<待检查.docx>" [--anchors "独特短语1;独特短语2"]
```

- 只读打开 Word，输出页数、InlineShapes/OLE 公式数、OMath 数、超链接数、批注/修订数，并检查指定上标样例。
- 传入 `--anchors` 后，用 Word 原生 `Find` 定位段落，`CopyAsPicture` 抓矢量 EMF，再用 GDI+ 渲染 PNG，最后用 `ReadMediaFile` 目检公式、斜体、上下标和行距。建议至少覆盖一个公式密集段、一个上下标密集段和一个用户特别指出的问题段。
- 不依赖 Word 的 PDF 导出筛选器。

安全要求：不强杀 Word 进程；检查结束确认 Word 正常退出且 `~$` 锁文件消失；隐藏崩溃恢复提示按父 skill 第 6 节处理，不要误动用户其它文件或进程。
