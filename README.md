# multagent-manuscript

Multi-agent translation and polishing of scientific manuscripts, with DOCX-safe handling of MathType equations, figures, EndNote fields, hyperlinks, superscripts and subscripts.

Built from a real physical oceanography manuscript workflow: section revisers plus independent physics and language reviewers, coordinator adjudication, and a verified DOCX rebuild.

## Repository layout

- `multagent-manuscript/` — shared workflow (`SKILL.md`), style guides, prompt templates and scripts.
- `multagent-manuscript-translate.md`, `multagent-manuscript-polish.md`, `multagent-manuscript-all.md`, `multagent-manuscript-verify.md` — flat alias skills registered directly under your skills root for one-command invocation.
- `multagent-manuscript/README.md` — detailed Chinese guide and script reference.

## Install (Kimi Code)

1. Copy `multagent-manuscript/` into `~/.kimi-code/skills/` (or `~/.agents/skills/` for cross-tool discovery, or `<project>/.kimi-code/skills/` for project scope).
2. Copy the four alias `.md` files into the same skills root directory.
3. Run `/reload` in Kimi Code if the catalog does not refresh automatically.
4. Install dependencies: `pip install lxml` and, for Word verification on Windows, `pip install pywin32`.
5. Test your installation:
   ```bash
   python multagent-manuscript/scripts/smoke_test.py --english <english.docx> --chinese <chinese.docx> --workdir <workdir>
   ```

## Commands

- `/multagent-manuscript-translate <中英文稿路径与要求>`
- `/multagent-manuscript-polish <英文稿路径与要求>`
- `/multagent-manuscript-all <中英文稿路径与要求>`
- `/multagent-manuscript-verify <待检查DOCX路径与锚点>`

You can also invoke the parent skill as `/skill:multagent-manuscript <模式与要求>`.

## Notes and limits

- Source manuscripts are never overwritten. Output is always a new DOCX file.
- MathType OLE objects, native OMML equations, figures, EndNote field codes, hyperlinks and footnotes are preserved as opaque placeholders during editing.
- Sentence-length statistics are advisory diagnostics, never hard pass/fail criteria.
- Word visual verification requires Windows + Microsoft Word + pywin32. All other scripts are cross-platform with `lxml`.
- Chinese OMML direct injection into brand-new English paragraphs is a planned extension. The current formula workflow preserves existing objects and requires a baseline copy for new formula insertion.
- Word crash-recovery prompts are handled by clean close workflows only. Never force-kill Word processes holding a manuscript.

## License

Choose an open-source license (e.g. MIT or Apache-2.0) before public redistribution. No license file is included yet.
