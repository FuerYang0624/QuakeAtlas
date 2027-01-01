# QuakeAtlas · 震例文库

[打开网站](https://fueryang0624.github.io/QuakeAtlas/) · [检索论文](https://fueryang0624.github.io/QuakeAtlas/?tab=library) · [来源状态](https://fueryang0624.github.io/QuakeAtlas/?tab=about) · [云端更新记录](https://github.com/FuerYang0624/QuakeAtlas/actions/workflows/site.yml)

从一场地震开始查文献。震例页汇集公开的期刊论文、预印本、会议资料、数据集和研究简报，分别统计。海啸记录和相关研究在来源地震下展示。主题标签可以交叉，包括大地测量、震源反演、地震波、反投影、多点源、余震与定位、SWOT 和海啸等。

QuakeAtlas is an event-centred research index for earthquakes and tsunamis since 2000. Switch to English with **EN**. Search names, origin dates, methods, authors, journals and DOIs. Subscribe to the global, topical or per-earthquake RSS feeds. A missing match cannot establish the absence of studies.

收录聚焦地球物理、大地测量、地震学、地质和海啸。只把地震当作灾后背景的临床医疗、心理、社会治理和经济研究不进入文库或订阅。跨学科研究按实际观测和研究对象筛选。[查看取舍与纠错方式](docs/methods.md#学科范围)

## 在文献库组合检索

可以粘贴完整的中英文题名或 DOI。完整题名精确匹配优先，论文自报震级与目录震级不同也能查到。用 `题名：` 可限定只在原题和译名中搜索。短 DOI 已有完整记录时，不会混入相似编号。

输入[2025年勘察加海啸SWOT](https://fueryang0624.github.io/QuakeAtlas/?tab=library&q=2025年勘察加海啸SWOT)，可以分别移除年份、地名和方法。关键词带震例地点时，年份匹配同一场地震的北京时间或 UTC 日期。单独输入年份则查文献日期。每种资料的计数随检索词更新，期刊、预印本与会议资料分别列出。

在[土耳其地震资料页](https://fueryang0624.github.io/QuakeAtlas/e/2609/#observations)可核对 GFZ、Global CMT、ISC 编号，按震中查询 EarthScope 台站波形与震前震后 Sentinel-1 雷达影像。台站、影像与震源解独立列示，研究论文单独统计。

[NASA JPL 卫星形变](https://fueryang0624.github.io/QuakeAtlas/?method=coseis)可查看 Sentinel-1 视线向位移、轨道方向、影像日期和原始 NetCDF。点[光学偏移](https://fueryang0624.github.io/QuakeAtlas/?method=s2)可单看 Sentinel-2 产品。支持粘贴 COSEIS 产品名、预览或数据链接，查出这份影像涉及的全部已核实震例。

[ESM 强震动台站](https://fueryang0624.github.io/QuakeAtlas/?method=esm)可按事件打开台站经纬度表和原始震源参数。可试搜 `INT-20230206_0000008` 或 `INT-20230206_0000222`，分别查看土耳其双震。台站按台网与站码去重，波形使用权限以 INGV 和各数据提供方为准。

[日本 NIED 震源反演](https://fueryang0624.github.io/QuakeAtlas/?method=nied)和[新西兰 GeoNet 滑动模型](https://fueryang0624.github.io/QuakeAtlas/?method=nz-slip)可以直接按震例查找。试试[熊本两种断层几何](https://fueryang0624.github.io/QuakeAtlas/e/1248/#observations)和[凯库拉两套滑动模型](https://fueryang0624.github.io/QuakeAtlas/e/1350/#observations)。GeoNet 文件链接指向核过的版本。NIED 数字模型需在原站注册下载。

[USGS 有限断层模型](https://fueryang0624.github.io/QuakeAtlas/?method=usgs-model)和 [COMET 雷达响应](https://fueryang0624.github.io/QuakeAtlas/?method=comet)可直接筛选。在「观测与震源资料」里展开模型，查看矩率曲线、5%–95% 累计矩时段，下载原始滑移模型、预测形变和可用的降采样干涉图。资料来源与核对方法见[说明](docs/methods.md)。

[堪察加海啸观测](https://fueryang0624.github.io/QuakeAtlas/e/3145/#observations)可按验潮站、深海压力计、现场爬高等类型检索。震例页可按震中距和发震日查找 NGL 的 GNSS 位置序列。两类资料都支持筛选后导出 CSV，[数据定义与引用方法](docs/methods.md#观测点与测站时间序列)见说明。

[数据与模型](https://fueryang0624.github.io/QuakeAtlas/?tab=library&kind=data)可按存档平台筛选。查看[缅甸地震动力破裂输入与输出](https://fueryang0624.github.io/QuakeAtlas/e/3086/?paper=10.5281%2Fzenodo.17443089)或[日本东北 GEONET 位移序列](https://fueryang0624.github.io/QuakeAtlas/e/277/?kind=data&repo=PANGAEA#catalog)。后者可按站号查 DOI，下载台站坐标表或访问原始 ZIP。

[海啸专题](https://fueryang0624.github.io/QuakeAtlas/?method=pmel)与[海啸时间序列](https://fueryang0624.github.io/QuakeAtlas/?method=sea-series)按震例组织。在震例页点“海啸时间序列”可按站号查找 NOAA 原始文件或导出清单。

[逐刊核对表](https://fueryang0624.github.io/QuakeAtlas/?tab=about#coverage)列出各刊实际查到的年份与来源。输入刊名、缩写或 ISSN，再点站内篇数查看相关研究。全学科目录数量和本站收录量分别显示。

按期刊直达 [PNAS](https://fueryang0624.github.io/QuakeAtlas/?tab=library&q=PNAS)、[GRL](https://fueryang0624.github.io/QuakeAtlas/?tab=library&q=GRL) 和 [EPSL](https://fueryang0624.github.io/QuakeAtlas/?tab=library&q=EPSL)。每个入口都可切换「关联震例」与「专题研究」，也可单独订阅该刊地震与海啸研究的 RSS。[核对记录](https://fueryang0624.github.io/QuakeAtlas/?tab=about#checks)区分历史题录清点、最近检索和筛选后收录数。

可在[逐刊核对](https://fueryang0624.github.io/QuakeAtlas/?tab=about#coverage)按刊名或 ISSN 检查来源与站内文章数。[原刊卷期回执](config/publisher-issues.json)另列出 SciOpen 和中国科协期刊平台直接核过的卷期。只有符合研究方向的论文会进入站内，资料库不把抓取日期当作论文出版日期。

[期刊与连续出版物监测表](config/journals.tsv)覆盖地震学、测地、海洋与遥感。再按同一份刊号表从 Europe PMC 补查题名和摘要，实际可查范围取决于其收录情况。没有指向具体地震的研究可在文库的「专题研究」中找到。各组单独记录检查进度，断点留到下一轮复查。

可粘贴 DOI 链接、台网编号、USGS 事件链接或文库编号。已合并的版本也能通过原 DOI 找回。支持期刊全名、ISSN 和维护表中的缩写，例如 `GJI` 或 `2025 堪察加 GRL`。输入《Science》限定期刊，直接输入 Science 可按关键词查找。

## 从公众号跳转

直接复制任一震例页链接。每个地址都对应独立 HTML，带双语震例名称、分享描述和预览图。网页内的「复制分享文案」提供当时的计数和链接，链接打开后始终显示当前数据。微信实际预览形式由客户端决定。

| 震例 | 固定链接 | 订阅 |
| --- | --- | --- |
| 甘肃会宁 | [QA-03417](https://fueryang0624.github.io/QuakeAtlas/e/3417/) | [RSS](https://fueryang0624.github.io/QuakeAtlas/e/3417/feed.xml) |
| 西藏巴青 | [QA-03387](https://fueryang0624.github.io/QuakeAtlas/e/3387/) | [RSS](https://fueryang0624.github.io/QuakeAtlas/e/3387/feed.xml) |
| 俄罗斯堪察加半岛 | [QA-03145](https://fueryang0624.github.io/QuakeAtlas/e/3145/) | [RSS](https://fueryang0624.github.io/QuakeAtlas/e/3145/feed.xml) |
| 缅甸曼德勒 | [QA-03086](https://fueryang0624.github.io/QuakeAtlas/e/3086/) | [RSS](https://fueryang0624.github.io/QuakeAtlas/e/3086/feed.xml) |
| 委内瑞拉双震 | [第一震](https://fueryang0624.github.io/QuakeAtlas/e/3309/) · [第二震](https://fueryang0624.github.io/QuakeAtlas/e/3310/) | [第二震 RSS](https://fueryang0624.github.io/QuakeAtlas/e/3310/feed.xml) |

- 首页[近期研究焦点](https://fueryang0624.github.io/QuakeAtlas/)可切换 M ≥ 6.5 与 M ≥ 7.0，按近 90 天发表的研究排序。点击栏目名查看近期强震，点击篇数阅读论文。单击目录行定位地球，箭头进入详情。全球地图支持滚轮、双指缩放和按视野浏览。详见[选取方法](docs/design.md#近期研究焦点)和[地图来源](docs/design.md#交互地图)。
- 在[委内瑞拉双震地图](https://fueryang0624.github.io/QuakeAtlas/?map=-67.9,10.52,50&locate=3310&plates=1)或[堪察加震区](https://fueryang0624.github.io/QuakeAtlas/?map=160.239,52.495,19&locate=3145&plates=1)上查看震中和板块边界。点标注进入文献页，点「复制地图链接」分享当前视角，不包含搜索词和个人关注列表。
- 打开[震例对读](https://fueryang0624.github.io/QuakeAtlas/?pair=3145,3310)，可对比堪察加和委内瑞拉的研究方向。点条形查看论文，也可[对照委内瑞拉双震](https://fueryang0624.github.io/QuakeAtlas/?pair=3309,3310)，查找同时研究两场地震的文献。
- [重点监测](config/monitor.tsv)按 90 种期刊的纸本和电子刊号定时查新。GRL、EPSL、PNAS 优先检查。历史资料仍可检索，主题与震例检索继续补充其他来源。
- 首页突出最近的 M ≥ 6.5 强震，USGS 速报可切换近 24 小时、7 天和 30 天的 M ≥ 4.5 地震。速报与已审核目录分开，网站不用于地震预警。
- [浏览期刊](https://fueryang0624.github.io/QuakeAtlas/?tab=library#journals)支持刊名、缩写和 ISSN。点击刊名筛选，点击指标查看年份和学科。试试[JCR Q1 按影响因子排序](https://fueryang0624.github.io/QuakeAtlas/?tab=library&kind=article&jcr=1&sort=impact)。指标采用独立年度快照，见[来源、分区和缺失值说明](docs/design.md#查找期刊)。
- [按最新编号查看全部震例](https://fueryang0624.github.io/QuakeAtlas/?scope=all&sort=id)可以查到后来补录的历史地震。首页默认按发震时间倒排。
- [一周震例文献](https://fueryang0624.github.io/QuakeAtlas/weekly/)可选择截止日期，回看连续七天公开的论文。按震例分组，可复制带震例链接的分享文案或复制本期链接。日期相同的简报会反映后来补录的论文。
- 从[近 7 天新论文](https://fueryang0624.github.io/QuakeAtlas/?tab=library&days=7&kind=research)或[近 30 天震源与观测专题](https://fueryang0624.github.io/QuakeAtlas/?tab=library&days=30&kind=research&method=core)开始。按发表时间订阅[近期论文](https://fueryang0624.github.io/QuakeAtlas/recent.xml)或[震源与观测专题](https://fueryang0624.github.io/QuakeAtlas/sources.xml)，可避免早期文章补录时进入新发表列表。
- 每个有论文的震例都能点开「研究概览」，按年度和交叉方法查看匹配列表。试试[堪察加研究概览](https://fueryang0624.github.io/QuakeAtlas/e/3145/#overview)、[海啸与 SWOT](https://fueryang0624.github.io/QuakeAtlas/e/3145/?term=SWOT&method=tsunami&kind=research)和[茨城强余震四种观测与反演](https://fueryang0624.github.io/QuakeAtlas/e/285/#compare)。
- [新爱尔兰近海的两种破裂模型](https://fueryang0624.github.io/QuakeAtlas/e/1379/#compare)展示按论文对照的读法，对比板片内部与板间界面起裂假设，以及卫星重力观测能分辨的尺度。
- 查看多场地震的交集。可在「研究概览」选择另一场地震，也可以在「共同震例」中筛选。比如[土耳其双震共同收录的大地测量研究](https://fueryang0624.github.io/QuakeAtlas/e/2609/?shared=2612&kind=research&method=geodesy#catalog)和[委内瑞拉双震共同收录的论文](https://fueryang0624.github.io/QuakeAtlas/e/3309/?shared=3310&kind=research#catalog)。共同收录含序列研究和背景比较，详情会说明关联依据。可复制筛选链接，或导出当前全部命中的 RIS，不限于第一页。
- [印度尼西亚弗洛勒斯地震与海啸](https://fueryang0624.github.io/QuakeAtlas/e/3344/#compare)联合阅读远震台阵反投影、BMKG 波形反演、淹没范围模拟和沿岸实测波高。
- [新增震例](https://fueryang0624.github.io/QuakeAtlas/events.xml) 和 [论文与预印本](https://fueryang0624.github.io/QuakeAtlas/feed.xml) 分开订阅。也可在站内复制某次地震或某个研究方向的 RSS，粘贴到 NetNewsWire 等阅读器。
- 每个震例有三种订阅，可以选[巴青最近 30 天发表的论文和预印本](https://fueryang0624.github.io/QuakeAtlas/e/3387/recent.xml)、[巴青的论文与预印本，含补录和版本更新](https://fueryang0624.github.io/QuakeAtlas/e/3387/papers.xml)或[巴青的全部资料](https://fueryang0624.github.io/QuakeAtlas/e/3387/feed.xml)。在「我的关注」中可分别导出三种范围的 OPML。「近 30 天」排除日期不完整及只有登记或发现日期的条目。没有新文献时订阅源会留空。全站另有[会议资料](https://fueryang0624.github.io/QuakeAtlas/conferences.xml)，包括 EGU 会议摘要。
- 按文献类型分别订阅[期刊论文](https://fueryang0624.github.io/QuakeAtlas/journals.xml)或[独立预印本](https://fueryang0624.github.io/QuakeAtlas/preprints.xml)。入库日期与出版日期分开，RSS 中会出现补录和版本更新。
- 按编号核对[缅甸地震的 86 份 gCAP 反演图和 77 组波形](https://fueryang0624.github.io/QuakeAtlas/?tab=library&paper=10.1785%2F0120220195)，可[下载原始资料链接表](https://fueryang0624.github.io/QuakeAtlas/collections/myanmar-gcap.csv)。
- 查看[青藏高原浅部滑移亏损剖面](https://fueryang0624.github.io/QuakeAtlas/?tab=library&paper=10.5281%2Fzenodo.18501186)和[日本东北、玛多地震的反投影代码](https://fueryang0624.github.io/QuakeAtlas/?tab=library&paper=10.5281%2Fzenodo.12801968)。
- 查找[GEOSCOPE 波形包](https://fueryang0624.github.io/QuakeAtlas/?method=geoscope)，从震例下载 IPGP 台网波形、查看记录时段和分量图。理论到时与 SCARDEC 合成波形分别列出，详情见[勘察加示例](https://fueryang0624.github.io/QuakeAtlas/e/3145/#observations)。
- [日本 NIED](https://fueryang0624.github.io/QuakeAtlas/?method=nied)和[新西兰 GeoNet](https://fueryang0624.github.io/QuakeAtlas/?method=nz-slip)支持按机构找震源模型，也可以在搜索框粘贴 GeoNet 事件编号或 NIED 数字文件名。
- 查看[USGS 有限断层模型](https://fueryang0624.github.io/QuakeAtlas/?method=usgs-model)和 [COMET 雷达响应](https://fueryang0624.github.io/QuakeAtlas/?method=comet)可直接筛选。在「观测与震源资料」里展开模型，查看矩率曲线、5%–95% 累计矩时段，下载原始滑移模型、预测形变和可用的降采样干涉图。资料来源与核对方法见[说明](docs/methods.md)。

[堪察加海啸观测](https://fueryang0624.github.io/QuakeAtlas/e/3145/#compare)、[巴青地表破裂](https://fueryang0624.github.io/QuakeAtlas/e/3387/#compare)和[会宁候选断层面](https://fueryang0624.github.io/QuakeAtlas/e/3417/#compare)的对照阅读，点击任一条进入该研究的双语说明。
- 书签只存在本机当前浏览器。可在「我的关注」查看关注震例的新收录与已收藏文章，或导出 JSON 带到另一台设备。关注后，期刊论文和预印本的条目或版本有变化时会出现更新标记，点开震例可查看前后数量并「标为已看」。翻译修订和数据集更新不会触发该标记。关注的震例也可以一次性导出为 OPML，在 NetNewsWire 等阅读器中导入。
- 论文详情可复制引文，下载 RIS 和 BibTeX。震例页支持将当前筛选结果一次性导出为 RIS。元数据字段不全时，请核对期刊原文。
- 期刊文章、独立预印本和其他资料的统计口径不同。共同研究会出现在多个震例下，全站按版本组去重。日期会说明是网页上线、出版、登记还是本站首次发现。

- 对照阅读还包括[缅甸实皆断层](https://fueryang0624.github.io/QuakeAtlas/e/3086/#compare)、[土耳其首震](https://fueryang0624.github.io/QuakeAtlas/e/2609/#compare)、[土耳其第二震](https://fueryang0624.github.io/QuakeAtlas/e/2612/#compare)、[委内瑞拉双震与海啸](https://fueryang0624.github.io/QuakeAtlas/e/3309/#compare)及[形变对双震滑动的约束](https://fueryang0624.github.io/QuakeAtlas/e/3310/#compare)。
- 系统也从论文反查中小震。题名与机构记录在地名、年份和震级等方面有唯一对应时，才给门槛以下的震例分配新编号，并标注可点击的依据文献。

## 逐秒看反投影

[56 场反投影图解](https://fueryang0624.github.io/QuakeAtlas/?scope=all&method=bp-figure)可以按年份、地区和震级筛选。打开[日本东北近海地震](https://fueryang0624.github.io/QuakeAtlas/e/277/#imaging)，拖动滑块或点击能量曲线，观察同一秒内有哪些辐射峰。在[对照阅读](https://fueryang0624.github.io/QuakeAtlas/e/277/#compare)里，可进一步比较海底位移、海啸反演和钻孔测温。

图解使用 Vera、Tilmann 和 Saul 发表的多台阵反投影资料。样本清单来自 [Zenodo S2](https://doi.org/10.5281/zenodo.10495468)，有逐震证据的文章和配套数据各归入对应震例。全站只计一篇论文和一个数据集。图解可以直接分享，导出 CSV 后可复核峰值与曲线。参见[数据授权和处理说明](docs/methods.md#反投影图解)。

## 自动更新

独立的[查新服务](docs/origin.md)约每 3 分钟核验台网速报，每 5 分钟查看三种重点期刊、EarthArXiv 和 DataCite 的更新线索，常规增量查新约每 30 分钟一轮。发现新震例或新研究线索时提前核查。每次成功的综合检索都会提交核查记录，包含零新增批次。快查时间随网站发布同步。网站「收录说明 → 数据源状态」区分服务器提交和 GitHub 检索，时间采用北京时间。2000–2009 年的较小地震只在有论文或预印本佐证时编号。[历史核对记录](data/history-check.json)与原有 2010 年起的期刊审核表分开。

[站点工作流](.github/workflows/site.yml) 计划在每小时第 11 分钟开始检查。[补查入口](.github/workflows/recovery.yml)在第 47 分钟复用同一流程和互斥队列。近期数据已经上线就跳过，数据已写入但网站还没发布时仅重发网站，缺少有效刷新时重新检索。它并行检查多家地震和书目来源，合并版本，生成有依据的导读，验证每份页面与订阅，再发布到 GitHub Pages。每日追加 NOAA 与历史元数据检查，每轮另轮换一批震例回查。调度可能排队，数据库也有索引延迟。

数据、编号与最后成功时间都随仓库保存，电脑休眠不影响任务。单一来源故障保留已有资料，完整校验失败时不发布新站点。台网与文献检索无须大模型密钥。服务器可用 DeepSeek Flash 补充新文及重点资料的双语导读，GitHub 上的 Qwen3-4B 另行处理近 30 天有确切发表日期的论文与预印本。模型不可用时先发布可核对的题录，未完成的导读进入有上限的候选列表。长时间打开页面时，浏览器会检查是否已有新版，保留当前检索和阅读位置。没有配置微信、邮件或其他站外消息。

中文期刊和研究机构按批次补读详情。新刊有优先位置，剩下的记录按上轮进度继续，单篇异常不会永远占住队首。重点震例按实际收到的检索响应记录进度，漏查先补，收到零结果也会保留查询时间。题录以原文和 DOI 为准。部分中文地名在自动翻译时按[常用译名](config/name_pairs.json)核验，来源给出的双语题名优先。原始摘要不写入公共仓库。

新地震归并完成后即可进入单场补查，随后在第 1、3、7、14、30、60、90 天分阶段补查地名与年份。震例页可展开「自动检索记录」，查看全库检查时间和已有的单场检索词。各阶段按额度与优先级排队。长期仍参与全库匹配。

如须立即刷新，在 [Actions](https://github.com/FuerYang0624/QuakeAtlas/actions/workflows/site.yml) 选择 **Run workflow**，保留 `refresh` 勾选。手动勾选 `deep` 才会额外回查 OpenAlex 历史月份、季度和旧题录导读。日常的修订检查保持自动运行。推送代码只重建网站，避免开发时反复请求数据库。

## 添加一场要追踪的地震

1. 维护者打开 [Actions → Run workflow](https://github.com/FuerYang0624/QuakeAtlas/actions/workflows/site.yml)，保留 `main` 和 `refresh`。
2. 在 `track` 填一个编号，例如 `QA-03387`，也可以粘贴 USGS 事件页链接。已入库或候选目录里的台网 ID 也能识别。可在 `place` 填一个具体地名或译名，例如 `Baqing`。不用填年份和震级。
3. 点击绿色 **Run workflow**。核实后已有事件沿用原编号，符合要求的新事件分配下一个编号。系统尝试立即检索一次，再将地名加入重点轮查。可在网站按最新编号或名称查找，展开「自动检索记录」查看。遇到外部限流时以实际成功记录为准。

每次只处理一场。重复提交同一地名不增加轮查次数，增加不同语言的地名会保留原词。地名仅用于检索，归属仍须独立匹配。若要调整名称或移除额外回查词，见[方法与边界](docs/methods.md#手动补录与质量控制)。读者可[建议补录震例](https://github.com/FuerYang0624/QuakeAtlas/issues/new?template=event.yml)或[提交文献与纠错](https://github.com/FuerYang0624/QuakeAtlas/issues/new?template=paper.yml)，均需维护者核对。

## 补查一篇文献

如果在期刊网站看到一篇尚未收录的论文，读者可以从震例页打开「跨库核查 → 补充文献与纠错」。维护者可在 [Run workflow](https://github.com/FuerYang0624/QuakeAtlas/actions/workflows/site.yml) 的 `doi` 栏输入单篇 DOI 或 doi.org 链接，其他输入可留空。程序按准确标识向 Crossref、DataCite 查询，缺摘要时尝试 OpenAlex。任务摘要列出可用题录数、收录结果与震例编号。即使同时填写震例编号，也会分别核对文献和震例，避免把无关内容强制挂接。

## 收录与证据

[方法与边界](docs/methods.md) 说明震例选择、检索范围、版本归并、双语导读和纠错方式。发现漏收或误配，可通过 [Issues](https://github.com/FuerYang0624/QuakeAtlas/issues) 提供震例编号、DOI、出版者或机构的公开链接。请勿上传受限论文全文或个人凭据。

## 本地复现

使用 Python 3.12。项目已含公开快照，构建和测试不需要密钥或网络请求。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python tools/build.py
python tools/validate.py
python -m http.server 8000 --bind 127.0.0.1 --directory public
```

浏览器打开 [本地站点](http://127.0.0.1:8000/)。部署副本时设置 `SITE_URL` 为带项目路径的 HTTPS 地址，改变订阅和分享链接。`python tools/update.py --dry --deep` 在线检查但不写入正式库。去掉 `--dry` 后才更新本地数据。站点构建产物在 `public/`，上游原始响应、模型和临时摘要均不在公开目录。

网站用于学术文献发现。地震参数、震源模型和研究结论以原始机构与论文为准。本站不提供实时地震预警。
