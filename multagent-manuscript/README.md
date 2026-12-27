# multagent-manuscript

> 本目录是**与 Kimi Code 无关的核心工作流与脚本**。任何能读取 Markdown 指令并运行 Python 的 agent 都可以使用，安装方式见仓库根目录的 `AGENTS.md` 和 `INSTALL.md`；Kimi Code 的斜杠命令仅是 `integrations/kimi-code/` 下的可选集成。

多 Agent 协作的英文学术稿翻译与打磨工具（以物理海洋学论文的工作流为原型），在**不破坏 Word 里 MathType 公式、图片、EndNote 域和格式**的前提下完成翻译、交叉审核、裁决和写回。

## 两种核心能力

1. **`translate`**：按统一标准把中文源稿译成第一版英文稿（术语严谨、表达自然、内容与逻辑不变）。
2. **`polish`**：召集多个修改代理和独立物理/语言审核代理交叉打磨，主代理裁决冲突后 resume 原修改代理二轮修订，最后写回并验证 DOCX。

另外提供 **`all`**（先 translate 再 polish）和 **`verify`**（Word 实机与视觉验证）模式，每个阶段都能独立续跑。

## 为什么用“标记字符串 + 占位符”？

Agent 不直接改 `.docx`，而是编辑带标签的纯文本：
- MathType / OMML / 图片 / EndNote 域 / 超链接 / 脚注 → `[[EQn]]` `[[FIGn]]` `[[FIELDn]]` `[[LINKn]]` `[[NOTEn]]` 占位符，写回时原样深拷贝还原。
- 文本格式 → `<i>`（斜体变量）、`<sup>` / `<sub>`（真正的 Word 上下标）、`<sym>`（Cambria Math 符号字体）。

这样既能让多个 Agent 安全地并行修改，又能逐字符验证写回后的 XML 与预期完全一致，避免出现“英文润色好了，公式却丢了/上标错了”的问题。

## 目录

```text
SKILL.md                        # 四种模式与调度规则
references/
  translation_style.md          # 第一版翻译标准
  polish_style_guide.md         # 结构性润色标准（含正反例）
  prompt_templates.md           # 修改/审核代理提示词与输出契约
scripts/
  docx_markup.py                # 标记序列化/解析、rPr 规范组装、OMML 线性化
  extract_docx.py               # 抽取段落与占位符、结构风险扫描
  validate_revisions.py         # 占位符顺序、标签配对、标点、数值差异、句长统计
  build_docx.py                 # 写回新 DOCX（乐观并发检查 + 逐字符验证 + 原子替换）
  verify_word.py                # Word 只读检查 + 段落 EMF→PNG 视觉验证（Windows）
  smoke_test.py                 # 抽取→校验→写回往返自检，验证安装是否正常
```

## 安装

```bash
pip install lxml
# 仅 Windows + Microsoft Word 的视觉验证需要
pip install pywin32
```

## 快速开始

### 斜杠命令（在 Kimi Code 中直接使用）

```text
/multagent-manuscript-translate <中英文稿路径与要求>
/multagent-manuscript-polish <英文稿路径与要求>
/multagent-manuscript-all <中英文稿路径与要求>
/multagent-manuscript-verify <待检查DOCX路径与锚点>
```

这 4 个别名命令已经实测能在当前客户端正常调用，也可以用 `/skill:multagent-manuscript-polish <要求>` 的形式。它们共用 `multagent-manuscript` 目录下的脚本和参考文件。目录式子技能（`/multagent-manuscript.polish` 这种点号形式）保留给支持动态子技能命令的新版 CLI；当前客户端若不自动弹出子技能，请直接用上面的别名命令。

### 脚本方式

```bash
# 0. 安装自检（抽取→原样校验→写回新文件→公式数量比对）
python scripts/smoke_test.py --english <english.docx> --chinese <chinese.docx> --workdir <workdir>

# 1. 抽取（可用 --ranges 指定段落索引，或 --all-prose 自动选安全正文段）
python scripts/extract_docx.py --english <english.docx> --chinese <chinese.docx> \
    --workdir <workdir> --all-prose [--pairs 11:1,12:2]

# 2. 按 SKILL.md 的调度方式召集代理，得到 rev_init/rev_final JSON 后
python scripts/validate_revisions.py --workdir <workdir> rev_final_T1.json rev_final_T2.json

# 3. 写回为新 DOCX（源文件不会被修改）
python scripts/build_docx.py --workdir <workdir> --output <new.docx> rev_final_T1.json rev_final_T2.json

# 4. Word 实机与视觉验证（Windows + Word + pywin32）
python scripts/verify_word.py --docx <new.docx> \
    --anchors "Figure 4a shows;In the vertical component"
```

## 重要限制与安全提示

- 默认**不覆盖原始中英文稿**，输出总是新文件；不允许覆盖正在 Word 中打开的文档（先检查 `~$` 锁文件）。
- 强杀 Word 进程可能触发崩溃恢复记录并使后续自动化卡死，脚本只使用正常关闭流程，请遵循 `SKILL.md` 第 6 节的安全红线。
- 含修订痕迹或批注的段落默认跳过并提示，避免静默丢失结构。
- v1 的公式策略是**原样保留已有 MathType/OMML 对象**；中文 OMML 直接注入全新英文段落的自动化写入属于后续扩展，当前需先由主代理在基线副本中插入这些公式。
- 发布到 GitHub 前请按需要添加开源许可证，并用一篇非正式文稿先跑一遍完整流程验证。

## 来源

本 Skill 提炼自一次真实的海洋学英文稿翻译与多 Agent 打磨项目：以中文源稿为准重译/润色，同时保留 56 个 MathType 对象、8 幅图和全部文献与格式。流程里实际踩过并修复了标签解析格式污染、Word 崩溃恢复卡死、PDF 导出失败等问题，对应的防坑规则已写入脚本和 `SKILL.md`。


## License

本目录随仓库整体采用 MITNC-1.1（MIT + No Capture），全文见根目录 `LICENSE`（官方原文，仅将版权行替换为 `Boyan Wu (xiaooblack)`）。未被排除的使用者保留 MIT 式权利，包括修改、分发和商用；MITNC-1.1 是 source-available 而非 OSI 开源许可证，官方文本见 <https://github.com/the-shop/mitnc>。
