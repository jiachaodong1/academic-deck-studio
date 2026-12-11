# academic-deck-studio — 学术 PPT 生成与编辑 Skill

## 好任务：为什么值得做

科研人员反复把同一份论文/材料“翻译”成组会、答辩、评审用的幻灯片。真正的难点不是把段落塞进文本框，而是**取舍与重排**：哪些结果单独占一页、方法压到几条、图 3 和图 4 谁先出现，以及每一页的数字、图注、引用还能不能回到原文核对。现有 Agent 的失败高度集中：整段摘要上屏、数字按印象取整、占位图/编造曲线、覆盖模板字体与配色、改一页改坏母版、导出后字体替换/文字溢出/图片裁切、多轮修改后说不清哪一版是交付版。

本题要求把“论文 → 可编辑、可讲、可核验的学术 PPT”做成可被 Agent 调用的 Skill。它值得做，因为评价标准是客观的：页面数字与论文一致、每页有证据定位、模板与导出不塌、他人能按记录复跑。

## 好作品：Skill 怎么用

**作品名**：`academic-deck-studio`（本目录 `skill/`，安装到 `/skills/weekly-skill`）。
**入口**：`SKILL.md`；编排器 `scripts/run_case.py`。

```bash
python3 /skills/weekly-skill/scripts/run_case.py \
  --input /input --work /app/work --out /app/output --stage prepare
# 阅读 inventory / sources / figures / template_audit / starting_deck / deck_outline，
# 改进（或按 schema 撰写）/app/work/deck_spec.json
python3 /skills/weekly-skill/scripts/run_case.py \
  --input /input --work /app/work --out /app/output --stage all --reason "initial build"
```

关键流程：

1. **Case 与材料清点**（`inventory_case.py`）：解析 case id、材料、模板/起始稿、听众、时长、页数限制与嵌套 `output_contract`。
2. **证据抽取**（`extract_sources.py`）：PyMuPDF 按页/block/bbox 抽取正文、章节、表格单元格、图/表注、公式、参考文献；修复断行与连字符；`pdftotext` 回退；扫描页按需 OCR。
3. **图表抽取**（`extract_figures.py`）：原图全分辨率导出并绑定 doc/page/caption；矢量图/表格渲染为页区域裁剪并显式标注“需人工检查”。
4. **模板/起始稿审计**（`audit_deck.py`）：母版、版式清单、占位符、主题字体/配色、幻灯片尺寸与部件哈希；起始稿逐页标题/正文/备注/图片清单。
5. **页级规划**（`outline_paper.py` + `draft_spec.py`）：抽取式主张大纲（问题→方法→结果→局限→结论），每条 bullet 都是原文句子，每个内容页都带 doc/page/quote；没有证据的章节省略，不用占位句填充。若 Agent 未写 spec，`--stage all` 会自动生成这一版可用的“证据优先草稿”。
6. **模板忠实构建**（`build_deck.py` / `template_deck.py`）：保留模板母版/版式/主题/尺寸；标题进 title 占位符，正文进 body/content 占位符，图片等比插入；`starter` 模式直接在起始稿上改，保留装饰、Logo 与非内容形状，只替换被新 spec 覆盖的文本/大图；新增页落在同一套版式上。
7. **导出与几何 QA**（`render_qa.py`）：PDF 页数、逐页文本覆盖率（发现裁切/重叠）、页面外文本块、空白页、形状越界、估算溢出、图片长宽比、字体可用性与 PDF 字体替换。
8. **证据闸门**（`validate_deck.py`）：逐条 quote 必须**在所引页码逐字命中**；数字必须能在材料中找到并定位页码；图注回查原文；正文中的 “Figure 3 / 表 2 / 图 3” 必须对应真实图注和已插入图；模板尺寸/版式/主题，起始稿逐页 diff，以及合同页数/备注/格式/证据图/预览全部进入 `checks.json`。
9. **版本与回退**（`version_deck.py`）：每次构建写入 `versions/vNNN/`（deck、spec、证据图、检查、manifest、与上一版的逐页 diff）；`--rollback vNNN` 可恢复并把回退记入历史。
10. **结构化结果**（`finalize_deck.py`）：`result.json` 保留并展开全部 `output_contract` 字段，同时给出 `case_id/status/summary/artifacts(sha256)/evidence/page_evidence/template/render/versions/starting_deck_diff/uncertainty/changes`；`manifest.json` 对所有产物做哈希。

适用条件：有论文/材料 PDF 或文本 + 明确听众/时长/页数（或模板/起始稿）。不适用：没有可读材料、要求编造数据、或要求替代论文精读/因果判断的情形——这些会以 `unable/partial` 与 `uncertainty` 如实报告。

## 好效果：怎么验证

- **本地可复跑自测**：`python3 tests/run_selftest.py`。脚本自造一份**合成**论文 PDF + 模板 + 起始稿（明确标注非正式案例），跑通 prepare→all；最近一次结果：7 页、7 张预览、43 项通过、3 项警告、0 失败，`result.json.status=success`。
- **三种模板情形**：layout 模式（41 pass / 3 warn / 0 fail）、starter 模式（43/3/0）、无模板 blank 模式（37/1/0）均端到端通过。
- **相对基础 Agent 的增益点**（可复核，而非自述）：模板占位符填充与主题保持由 `audit_final.json` 的 slide_size/theme/master/layout 比对证明；数字/图注/页码由 `evidence_map.json` 的逐条定位证明；导出问题由 `render_qa.json` 的逐页覆盖率、字体、几何指标证明；多轮修改由 `versions/history.json` 与 `diff_from_prev.json` 证明。基础 Agent 没有这些结构化产物，无法稳定给出同等证据链。
- **诚实边界**：三个正式固定案例不在本机，由平台在 `/skills/weekly-skill` 安装后运行；本提交**不声称任何官方分数或官方案例结果**。无 LibreOffice Impress 时导出为 PyMuPDF 矢量 PDF（文字可抽取、版式近似），会记录在 `render_report.json`；缺字体、扫描页、矢量图裁剪等限制均进入 `uncertainty`。

## 公开链接

GitHub: https://github.com/jiachaodong1/academic-deck-studio （仓库根目录即 Skill；`GITHUB_URL.txt` 第一行同链接）。
