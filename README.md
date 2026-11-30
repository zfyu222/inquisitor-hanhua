# Inquisitor 汉化项目

## 游戏信息
- 原名：Inquisitor（Steam App ID：241620）。
- 中文名：暂译《审判官》，非官方译名。
- 开发商 / 发行商：CINEMAX GAMES。
- 平台：本项目针对 Steam Windows 版。
- 发售日期：Steam 商店标示 2012-09-05。
- 支持语言：商店列出英语、捷克语、西班牙语（西班牙）、法语、意大利语界面与字幕，未列出中文。
- 本次源语言：英语，本地 Steam 清单的 UserConfig 和 MountedConfig 均为 english；最初创作语言待确认。
- 引擎及版本：待确认。本地为 x86 32 位原生 PE，CLR 数据目录为零，未发现 Unity / Mono / RPG Maker 典型目录结构。
- 安装目录：`D:\Program Files (x86)\Steam\steamapps\common\Inquisitor`。
- 本地版本：Steam Build ID `6307888`；Changelog.txt 首条为 v1.10.18，日志不作为当前 EXE 版本的最终证明。
- 依据：[Steam 官方商店](https://store.steampowered.com/app/241620/Inquisitor/?l=english)，本地 appmanifest_241620.acf、安装目录及文件头检查（2026-10-11）。

## 游戏简介
本作是一款黑暗奇幻题材的等距视角角色扮演游戏，结合战斗、探索与宗教案件调查。玩家可选择圣骑士、牧师或盗贼，在遭受灾难的 Ultherst 收集证据、调查异端，并承担审判选择的后果。大量剧情与对话需要统一人名、地名和宗教术语。[来源：Steam 官方商店](https://store.steampowered.com/app/241620/Inquisitor/?l=english)

开发者在商店提示频繁暴力或血腥、一般成人内容；剧情涉及刑讯与宗教迫害。[来源：Steam 官方商店](https://store.steampowered.com/app/241620/Inquisitor/?l=english)

## 汉化目标
- 范围：计划覆盖游戏内界面、对话、任务、物品与技能说明，实际覆盖范围在提取后确认。
- 目标语言：简体中文。
- 随附 PDF、小说、原声及额外内容暂不纳入游戏内文本范围。
- 当前阶段：润色测试版已安装到本机 Steam 版，等待游戏内测试。v1.0 的实机验证覆盖中文菜单、第一幕序章正文与字形标点。

## 技术栈
| 环节 | 工具 | 版本 / 状态 |
|------|------|------|
| 初始化 | start-translate / init_game_project.py、Git、Windows junction | 工作区当前脚本；独立 main 分支仓库 |
| 资源探测 | Python struct / 文件头只读检查 | 已确认 x86 PE、无 CLR、DAT 文件头 DRPK |
| 提取 | DRPK / SFL Python 解包、标签提取与去重映射 | Python 3.12.10；项目 drpk_extract.py / extract_text.py |
| 翻译 | AINiee + 项目专用标记分析与严格校验 | 缓存模型 mimo-v2.6-flash；5 组严格规则及通用精确例外校验通过 |
| 回填 | IDA Professional 9.3 / DRPK 构建程序 / SimHei 位图字库 | Python 3.12、Pillow 12.3.0、fontTools 4.63.0；独立解包校验通过 |
| 发布 | game-release-patch / Python zipfile / GitHub CLI / 百度网盘 MCP | v1.0，2026-10-13 |

## 文本提取
- 工具：Python 3.12.10，`drpk_extract.py` 与 `extract_text.py`；QuickBMS 0.12.0 交叉校验；Git 2.53.0.windows.1。
- 依据：[Luigi Auriemma Inquisitor BMS 脚本](https://aluigi.altervista.org/bms/inquisitor.bms)、[QuickBMS SFL 分块定义](https://github.com/LittleBigBug/QuickBMS/blob/master/src/unz.c)、[iMatix SFL 文档](https://imatix-legacy.github.io/sfl/sfldoc.htm)。格式为 DRPK、XOR 0x4A、SFL 分块；Python 实现已验证全部提取条目的解压长度。
- 原始包：`Game/Game/01_local.dat`、`01_data.dat`、`02_patch.dat`，只读操作。解压资源在 `extracted/`，不入库。
- 命令（在项目目录）：`python drpk_extract.py Game/Game/01_local.dat extracted/01_local`；对 01_data、02_patch 同样运行，再执行 `python extract_text.py`。
- 按相同资源路径使用 02_patch 覆盖基础包；共覆盖 359 份提取资源。该顺序基于补丁结构推定，回填时还需运行时确认。
- 文本为 UTF-16 LE BOM 的类 XML 文件；提取 1,433 份本地化资源内 61,204 处显示文本，按精确字符串去重为 **24,074 条**，总字符数 4,474,170。
- 字段：string 59,377 处、visname 859 处、desc 469 处、text 344 处、title 114 处、NPCName 41 处。不翻译 name/id/action/cond 等逻辑字段与 CharConvert 字符表。
- `inquisitor_text.csv`：无表头，单列 UTF-8 BOM；`text_locations.jsonl`：记录 CSV 行号、来源包、文件、标签、ID、字符区间；`extraction_report.json`：源文件 SHA-256 与统计。
- 校验：全部输出记录通过单列读取与源资源逐位置反向核对；QuickBMS 0.12.0 对照 1,800 份解压文件，全部逐字节一致（extraction_crosscheck.json）。DLT 字符串标签完整配对检查通过。对话引用检查详见 dialogue_audit.json；Nicolas 三职业存在 86 与 086 的原始写法差异，数值 ID 对应同一条，实际引擎解析方式待回填核实。
- 未宣称全文覆盖：地图二进制/图片文字/EXE 硬编码显示文本尚未完成核实。抽查 01_levels.dat 为 MAP/MPSC/LGFX 二进制资源。

## 翻译
- 2026-11-27 润色验收。通过统一 API 执行程序润色 24,074 条，独立复审实际改动的 5,126 条，最终相对原正式译文改动 5,126 条。旧术语表按语境作为参考，使用原项目的 5 条保护规则。正式译文通过单列对齐、转义、变量、占位符及真实 CRLF 检查。两处语境疑问已裁决。见 [润色验收报告](TranslateFiles/polish_acceptance.json)。
- 2026-10-13 修复验收：已生成根目录 `inquisitor_text_translated.csv`，24,074 条无表头单列译文。修复 23 条转义异常、新建存档漏译及“敲诈”错字，并统一经核对的专名/称谓，共改变 312 条。原导出、AINiee 缓存及游戏文件未修改。详细逐条依据、验收哈希及报告在 `TranslateFiles/repair_20261013_v2/`。
- 全部 265 次术语候选已记录结论：118 次修复后匹配、56 次自然表达保留、91 次普通词/语境误报保留。复核包括此前53条抽样、术语候选及姓名统一项，不宣称全文逐句语义精校。冻结术语表未改动。
- 验证命令：`python TranslateFiles/validate_inquisitor.py inquisitor_text_translated.csv`，项目严格规则0错误，通用检查退出码0。仅将确认属于可见菜单文字的 `<New Save \>` 排除出通用机器标签族；严格规则仍保护两端转义，损坏边界的回归样例已拒绝。第17943条合法CRLF和源文本身的转义异常原样保留。先前未通过报告以下作为历史记录保留。
- 2026-10-13 译后检查：用户提供 `inquisitor_ainiee_input_translated.csv`；24,074 条单列译文、无空译文，对照缓存确认全部原文顺序一致。缓存 23,065 条已翻译、1,003 条已润色、6 条已排除；排除项导出回退为原文。只在 `TranslateFiles/validation_20261013/` 生成去表头检查副本和报告，原导出/缓存/游戏均未修改。
- 当前未通过：23 条转义异常（20 条反斜杠序列/数量差异，3 条新增真实 LF），第 23569 条 New Save 漏译，第 10607 条“敲扎”错字。53 条固定抽样及重点记录语义核对；全表术语扫描有 265 次候选、涉及 243 行，含可接受表达和语境误报，不等于确定错译。详见 `TranslateFiles/validation_20261013/review.md`；未生成正式 `inquisitor_text_translated.csv`。本次检查无需重新选择工作流，沿用 AINiee。
- 新的检查指南在 `TranslateFiles/TranslateDoc.md`。下列准备/术语记录为历史阶段信息，旧中间文件和缓存本次未自动迁移。
- 当前完成的是翻译准备：`TranslateDoc.md`、`placeholder_report.md`、`ainiee_exclusion_list.json`、`translation_prompt.txt` 已生成。实际翻译由用户在 AINiee 执行，接口与模型待选。
- AINiee 导入文件：`inquisitor_ainiee_input.csv`（增加 source 表头，避免本地 CsvReader 漏掉第一条）；正式原文 `inquisitor_text.csv` 保持无表头。
- 5 条人工复核保护规则：完整双美元变量、printf/百分号、保留所有反斜杠的字面转义、转义尖括号、真实 CRLF。单条最多 25 次匹配。
- 通用分析器会误保护 New Save 并漏掉双美元变量冒号参数，已针对本项目修正；唯一真实换行在第 17,943 条，不盲目执行通用 --fix-newlines。
- 必须开启禁翻表与自动处理文本代码段。术语建议和提示词见 TranslateDoc.md / translation_prompt.txt。
- 译后运行 `python import_translation.py <AINiee输出CSV>`，去表头并验证数量、单列、空译文、标记及顺序、完整转义后写出 `inquisitor_text_translated.csv`；已有正式译文用 --check。
- 校验结果：原文单列/资源映射及 AINiee 首行对齐已通过；专用校验工具通过真实 CRLF/标记保留检查，并成功检出变量及反斜杠损坏样例；目前未生成正式译文，译文质量与完整性尚未验证。
- 2026-10-12 术语审校：从项目缓存 `extra.analysis_v1` 冻结 569 条人物、1,267 条术语（共 1,836 条），检查全表来源、译名与分类，并对重点问题查阅原文语境；审校版为 564 条人物、1,275 条术语（共 1,839 条）。44 条隔离待核对，新增 45 条实际命中的核心名称，拆分一条斜杠合成 source，规范不支持的分类。详见 `glossary_review.md` 和 `glossary_review_changes.json`。
- `glossary_original.json` 保留原分析表；`glossary_reviewed.json` 为项目分析表格式，不能当全局词典导入。审校未修改活动缓存；关闭 AINiee 后，可按 TranslateDoc.md 使用 `apply_reviewed_glossary.py --apply` 安装。脚本先检查原表是否变化并备份完整缓存，仅替换分析表，保留翻译进度；默认运行只检查。
- 应用状态（2026-10-12）：已按用户要求安装审校版，共 1,839 条。应用前 AINiee 未运行；完整原缓存备份为 `AiNieeCache/glossary_review_backups/AinieeCacheData_20261012_011454_858451.json`。校验确认仅 `extra.analysis_v1` 改变，缓存中的其他字段、翻译结果与进度均保持一致。
- 通用功能沉淀（2026-10-12）：共享检查/构建/安全应用程序位于工作区 `Tools/localization/glossary_tool.py`，后续各游戏按固定术语审校流程使用。项目 `apply_reviewed_glossary.py` 已改为调用共享安全应用逻辑，原有操作命令保持可用；具体译名修正保留在本项目，不带入其他游戏。

## 回填

### 从公开工程重建

使用 Steam Windows 英语版 Build 6307888、Python 3.12 和 Pillow、fontTools、NumPy、OpenCV。把项目放在 [StaticHanHua](https://github.com/zfyu222/StaticHanHua) 工作区的 `Projects/inquisitor/`，共享图片工具位于工作区的 `Tools/localization/`。项目的 `Game/` 指向自己的原版安装。

1. 按「文本提取」中的三个 DRPK 解包命令生成 `extracted/`，用 [正式译文](inquisitor_text_translated.csv) 和 [区间映射](text_locations.jsonl) 回填。改译后运行 `python TranslateFiles/validate_inquisitor.py inquisitor_text_translated.csv`。
2. 用下列命令从原版 `01_local.dat` 生成菜单原图和中文候选。按 [贴图审查记录](Repack/ui_review.md) 查看输出并确认后，再按下面的报告约定标记本次成图。

   ```powershell
   python drpk_extract.py Game/Game/01_local.dat Repack/ui_original/01_local --menu-images-only
   python prepare_ui_atlas.py
   python build_menu_images.py
   ```

3. 运行 `python build_patch.py` 构建 `Repack/Files/Game/03_zh.dat`。如需单独验证正文构建，在隔离副本中移出 `Repack/menu_build_report.json` 再运行构建。生成的 DAT 及原始贴图保留在本地，玩家安装包从 [GitHub Releases](https://github.com/zfyu222/inquisitor-hanhua/releases/) 获取。

### 回填记录

- 2026-11-27 润色测试版。使用项目 DRPK 构建器与 SimHei 位图字库重建 61,204 处文本。主补丁 849 份资源和 200% 字体增强 3 份资源均经项目解包及 QuickBMS 0.12.0 逐份比较。以新字库重建本机已选的 200% 倍率，90 份菜单图经哈希核对。隔离安装通过，已同步到本机 Steam Build 6307888 并校验两个 DAT 的 SHA-256。旧 DAT 已备份，原版档案和游戏设置哈希通过。游戏内的对话、任务、字体与排版等待测试。见 [本机测试版验收](Repack/polish_test_report.json)。

- 2026-10-13：`build_patch.py` 从正式 CSV 按精确字符区间回填全部 61,204 处，构建 `Repack/Files/Game/03_zh.dat`，759 份资源、约37 MiB；UTF-16 LE BOM，保留逻辑字段、转义及原字形图标。三套 BFI 补齐 3429 个字形，位图扩展至2048×2048。
- IDA 确认 DAT 按名称加载，后加载同名资源覆盖；资源索引必须按 `CompareStringA(0x409,1)` 排序。确认 footer 为最大资源大小、entry 末字段为首个 SFL 块长度；确认 CharConvert 为大小写配对、NPCName 为对话显示前缀。详细地址和依据在 `Repack/analysis_notes.md`。
- 命令：`python build_patch.py` 构建；退出游戏后 `python deploy_patch.py install` 安装、`remove` 移除补丁、`restore-settings` 恢复测试前的两个设置文件。安装程序校验原始 EXE/三个资源包哈希并拒绝替换未知同名补丁；升级旧补丁先备份。
- 验证：759 份资源经项目解码与 QuickBMS 0.12.0 独立解包后逐字节一致；正式 CSV 严格校验仍通过。原始 EXE、01_local、01_data、02_patch 未修改。测试版窗口模式启动至主菜单，日志显示 Load successful；中文显示、对话/任务布局、存读档未验收，不宣称全流程通过。
- 测试设置：临时启用 StartWindowed=1、CreateLogFile=1，原设置备份位于 Repack；全屏模式下原版与测试版均出现快速退出。主菜单按钮仍为英文图片。
- 图片文字方案（2026-10-13 用户后续确认）：改用程序清除英文并绘制中文，覆盖36组/88个按钮状态及2个退出标题。`python build_menu_images.py` 生成图片，审查后将 `Repack/menu_build_report.json` 的 review 标记为 `Visual review passed; runtime verification pending`，再执行 `python build_patch.py` 与 `python deploy_patch.py install`。共享实现为工作区 `Tools/localization/sprite_text.py`；依赖 Pillow、NumPy 2.5.4、OpenCV 5.0.0。
- 图片回填结果：90份TGA保留原尺寸、头部、位深、透明位/通道及文字区域外像素；中文采用宋体，正常/按下/禁用各状态独立处理。退出标题从同一原图的无字石纹区域补底。新包849份资源、40,784,692字节，项目解码与QuickBMS独立解包逐字节一致；已安装并在游戏内确认中文主菜单。旧03_zh.dat已备份，原EXE与三个原始DAT哈希校验通过。字体正文与存读档尚未验收。
- 手动输入复核：用户手动选择难度后成功进入职业选择页，确认该菜单路径可用；截图已确认“返回、圣骑士、牧师、盗贼”中文图片正常显示。模拟点击在难度页未推进，原因尚未证实；角色属性正文、剧情对话与存读档仍待检查。
- 窗口可读性修复：用户进入角色创建页后反馈界面过小，正文未作确定验收。检查发现当前单游戏兼容性值HIGHDPIAWARE；临时切换DPIUNAWARE没有放大窗口，已恢复HIGHDPIAWARE。改为d3dparams.ini中2048×1536窗口，保持4:3；实际截图范围从457×371增至912×712，主菜单及中文按钮随之放大。原窗口设置备份为 `Repack/d3dparams.ini.window-size.original`，均不入库；游戏关闭后用 `python game_display.py restore-window` 恢复本次调整前的窗口大小，或 `python deploy_patch.py restore-settings` 恢复最初两个游戏设置。仅有已知测试改动才允许恢复，避免覆盖后续用户修改。
- 字形对齐修复：用户第一幕序章截图确认中文正文可显示且段落可换行，同时暴露“一”偏高、逗号句号偏高、破折号像下划线的问题。第23870/23872条实际译文为中文破折号“——”，无需改CSV。根因之一为新增字形使用Pillow `anchor='lt'` 将各字的笔画顶部强制对齐；现改 `anchor='la'` 保留字体统一上升线及各字垂直留白，并用中文字体重画原字库的破折号/省略号。`font_alignment_preview.py` 从实际BFI/位图生成修复前后对照图 `Repack/font_alignment_comparison.png`。仅5个字体资源发生变化，其他844份资源与CSV不变，849份资源双重解包通过；旧补丁已备份并安装修复版，游戏内复查待完成。
- 图片文字推进：已从01_local定位117个menu资源，整理36组/88个有字按钮状态及2个退出标题。AI图集候选因错字、位置变化与透明边缘伪影被拒绝，未部署；标签映射和检查记录在 `prepare_ui_atlas.py` / `Repack/ui_review.md`。中文字体与游戏内流程仍待验收。
- 长段落换行分析：IDA核实 `0x412950` 绘制与 `0x412D40` 测量均在无空格、字符宽度溢出时回退逐字符换行；无需向正式译文盲目插入空格/换行。实际中文基线、大小及标点排版仍待游戏内确认。

## 已知问题
- 首次正文截图发现字形与标点垂直错位；统一对齐修复版已安装，2026-10-13用户目视复查后确认“看上去没有问题了”。该确认覆盖此次字形/标点修复，其他场景的排版与存读档仍需验收。
- 大窗口已确认能放大界面；中文属性正文、对话及存读档仍需在放大后的窗口内检查。此前用户“好像没什么问题”因看不清不视为字体验收通过。
- 中文菜单图片已部署并确认显示；按钮文字较原英文简洁，文字清除区域的底纹有局部修补，其他界面与禁用状态仍需运行时检查。
- DRPK 重建、双重解包与启动加载已验证；实际中文资源显示及剧情覆盖仍待游戏内验证。
- 字库键为16位、动态树；CharConvert大小写配对已核实。中文字体基线/大小、黑字模式、换行与界面长度仍待验证。
- NPCName 已确认用作可见对话前缀并回填41处；name/id/action等逻辑字段保留。
- 全文去重可能合并不同语境的短句，需翻译审校；保留所有资源位置供后续按语境拆分。
- 正式译文已通过结构和占位符校验；未进行全文逐句语义精校。用户已确认字形/标点修复，并要求不再检测、直接发布；对话、任务、物品和存读档未完整验收，相关限制写入补丁说明。

## 对外发布

### 体验优化补丁 v1.7

- 支持 Steam Windows Build 6307888，搭配子非鱼汉化 v1.0 或 v1.1。可在游戏内实时放大或缩小文字，设置面板显示快捷键和安装状态，并提供字号设置、恢复默认与卸载。
- 工程包含 WinForms 面板、x86 字号逻辑、安装脚本和离线回放。构建需要 Steam 原版可执行文件及两版主汉化 ZIP，完整命令和依赖见 [体验优化工程](Enhancement/TextScale/README.md)。
- [主汉化与独立补丁发布页](https://github.com/zfyu222/inquisitor-hanhua/releases/tag/v1.1)

### v1.1

- 2026-11-28 发布润色更新，适用 Steam Windows 英语版 Build 6307888。全文润色后独立复审实际改动的 5,126 条文本。
- 补丁使用原游戏启动入口。安装和卸载脚本管理 `Game/03_zh.dat`。隔离回放验证了全新安装、v1.0 升级、重复安装、卸载与损坏载荷拒绝。
- `Inquisitor_子非鱼汉化1.1.zip` 包含主汉化载荷、说明和安装脚本。ZIP SHA-256 为 `32166f87fa3dbb452f0b69d7055a47c8d41aa11e43660d39b57e23f33e93df6f`。
- [GitHub Release v1.1](https://github.com/zfyu222/inquisitor-hanhua/releases/tag/v1.1) · [润色验收](TranslateFiles/polish_acceptance.json) · [发布校验](Dispatch/release_verification.json)

- 汉化封面：`Dispatch/Artwork/title.png`，参考 [Steam 官方素材](https://store.steampowered.com/app/241620/)，使用内置图像工具制作并视觉检查；来源及提示词见 `Dispatch/Artwork/source.json`。封面不进入安装载荷。

- 补丁文件：`Dispatch/Inquisitor_子非鱼汉化1.0.zip`，4,355,238 字节。
- 标题：《Inquisitor》子非鱼AI汉化补丁 v1.0；发布日期：2026-10-13。
- 支持版本/平台：Steam Windows 英语版 Build 6307888（本地 Changelog 首条 v1.10.18）；其他构建/商店/语言未经验证。
- 载荷：仅 `Game/03_zh.dat`（40,784,708 字节），含754份文本资源、5份字体资源和90份菜单图片；不包含原EXE、原始DAT、个人配置或存档。
- ZIP SHA-256：`db09066da87d3c63d13d85bc18975fd453e3942a4de79589793c99578fffd03e`。
- 载荷 SHA-256：`3164493a2bb1ce571709d86f3fc438c61ec47b06629436fc90851f448b55b2e2`。
- 验证：ZIP CRC、解压路径、清单、SHA256SUMS及解压后载荷哈希通过；849份资源独立解包已验证。中文菜单、序章正文和修复后的字形/标点已确认。用户明确要求不再继续检测而直接发布，未补做全流程或存读档测试。
- 已知问题：AI译文未全文逐句精校；部分装饰文字仍为英语，其他界面/长文本/禁用按钮状态未完整测试。详细安装、卸载及限制见 `Dispatch/补丁说明.txt`。
- GitHub Release：https://github.com/zfyu222/inquisitor-hanhua/releases/tag/v1.0 ，公开发布、非草稿、非预发布并设为最新版本。上传后重新下载，SHA-256与本地ZIP一致。
- GitHub资产：`Inquisitor_ZiFeiYu_Chinese_1.0.zip`，显示标签为 `Inquisitor_子非鱼汉化1.0.zip`；GitHub会规范化中文文件名，分发内容与本地中文名ZIP完全相同。
- 百度网盘：目标 `/Hanhua/Inquisitor/Inquisitor_子非鱼汉化1.0.zip`；MCP `ensure_directory` 创建 `/Hanhua` 时返回 `errno -6`，本次镜像失败，未调用删除旧版本或上传。需修复网盘授权后再同步；结果记录在 `Dispatch/baidu_mirror_result.json`。

## 版本记录
- 2026-10-11 - 初始化 Projects/inquisitor，建立安装根目录 junction、独立 Git 仓库与档案。
- 2026-10-11 - 补充 Steam 官方资料、本地构建信息、原生 PE 与 DRPK 资源线索。

- 2026-10-11 - 提取 24,074 条去重原文，保留 61,204 处映射并校验源文本；游戏资源未修改。
- 2026-10-11 - 完成 AINiee 专用导入文件、占位符保护、翻译提示词及严格译后导入工具，进入翻译阶段。
- 2026-10-11 - QuickBMS 对照 1,800 份资源逐字节一致；验证 AINiee 全量导入对齐及严格校验工具，CSV 禁用 Git 换行转换。
- 2026-10-12 - 审查 AINiee 已提取术语表，生成审校版、逐项修改与隔离清单及带备份的应用脚本；未改动活动缓存或游戏文件。
- 2026-10-12 - 将审校版应用到 AINiee 项目缓存，备份原缓存并逐字段验证翻译进度等其他数据保持一致。
- 2026-10-12 - 将安全应用功能切换为共享工具调用，验证当前术语仍完整安装；工作区建立固定审校流程与共享自动检查/构建/应用工具。
- 2026-10-13 - 检查用户提供的 24,074 条 AINiee 译文，验证缓存对应并记录 23 条转义异常、漏译/错字及术语候选；报告放 TranslateFiles，未修改用户译文或生成已验收正式译文。
- 2026-10-13 - 完成转义、漏译、错字及名称一致性修复，共312条；复核全部265次术语候选，严格与通用精确例外检查通过，生成正式译文，游戏内回填仍待验证。
- 2026-10-13 - IDA 核实资源加载、索引排序、字体与 NPCName；构建独立汉化测试包，回填61204处、补齐3429字形、759份资源双重解包通过。部署并启动主菜单，中文显示与流程验收待完成。
- 2026-10-13 - 按用户明确要求用程序制作90份中文菜单图片，保留原TGA格式；849份资源双重解包通过，安装新包并在游戏主菜单确认中文按钮显示，正文验收仍待完成。
- 2026-10-13 - 修复中文字形和标点垂直位置并重绘破折号/省略号；用户目视复查确认正常，后续对话、任务、物品与存读档仍待检查。
- 2026-10-13 - 按用户要求不再继续检测，生成v1.0补丁并通过解压/哈希校验，创建独立公开仓库并发布GitHub最新稳定Release；重新下载与本地ZIP一致。百度网盘MCP创建目录返回errno -6，镜像未完成，未删除旧文件。

- 2026-10-13 - 按用户要求修订v1.0玩家说明，删除窗口模式、窗口尺寸及显示设置建议；同步更新ZIP与GitHub发布页，汉化载荷保持不变。


## 独立增强补丁（2026-11-10）
- 独立目录：`Enhancement/`；首个功能工程在 `Enhancement/Font125/`，与汉化发布包分开维护。
- 字体125%：三套动态字体的 `TextScaleX/TextScaleY` 设为1.25；引擎同步缩放字形、字宽、测量和行距。菜单图片文字不在本功能范围。
- 载荷：仅 `Game/04_enhancement_font125.dat`（4,322,082字节，3份BFI），叠加于汉化v1.0之后；SHA-256 `028a5b7b718dfa9debe264d1349ceee1aab492e547edcacba05ca50301776a2f`。原EXE、汉化03_zh.dat、位图、译文与设置均不修改。
- 产物：`Enhancement/Font125/Inquisitor_独立增强补丁_字体125.zip`；工程内双击 `Enhancement/Font125/Files/安装字体125.cmd` 安装，`卸载字体增强.cmd` 移除增强、恢复汉化100%字体。
- 适用：Steam Windows Build 6307888 + 子非鱼汉化v1.0；安装脚本核验EXE、汉化和增强载荷哈希。
- 工具：REA 6.4.0 + Ghidra 12.1.4只读分析、现有DRPK构建器、QuickBMS 0.12.0独立解码；证据见 `Analysis/font125/`。
- 验证：严格只修改6个缩放字段，3份资源双解码逐字节一致、ZIP CRC/载荷哈希通过；隔离副本9项安装/卸载检查通过。实际游戏文件未改动，未安装增强或公开发布。
- 已知限制：本次未启动游戏；遵循项目此前停止进一步游戏测试的安排。固定文本框的截断/溢出和实际加载效果待测，不能把离线模拟预览视为实机通过；位图缩放不增加源字形分辨率。


### 字体倍率选择升级（2026-11-10）
- 当前统一入口：`Enhancement/FontScale/`，单个 `Inquisitor_独立增强补丁_字体可选.zip` 内提供125%、150%、200%三档，分别对应放大25%、50%、100%。旧Font125目录保留历史产物。
- 安装/切换：运行 `Enhancement/FontScale/Files/安装或切换字体.cmd`，在中文菜单选择倍率；选择恢复100%或运行卸载入口可移除增强。
- 三档候选以BIN存放于安装包Payload目录，游戏只安装所选档到 `Game/04_enhancement_font.dat`；安装程序识别并移除已知旧版 `04_enhancement_font125.dat`，避免多个字体包叠加。
- 构建：沿用已有REA/Ghidra字体缩放依据；各档仍仅修改3份BFI的6个缩放字段。三档共9份资源通过双解码逐字节校验，最终ZIP CRC与全文件SHA-256通过。
- 验证：最终ZIP在隔离副本通过29项安装、倍率切换、卸载、交互菜单、旧包迁移及错误输入/文件保护检查；实际游戏文件与汉化未改动，未部署或公开发布。
- 限制：动态字体统一缩放，图片文字不变；实机加载和固定文本框排版待测，150%及200%下需特别留意文本裁切/溢出。工程说明和报告在FontScale目录。
