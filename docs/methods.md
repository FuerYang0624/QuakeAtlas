# 震例文库的来源和方法

## 地震与海啸

资料来自 [USGS ComCat](https://earthquake.usgs.gov/fdsnws/event/1/)、[EMSC Seismic Portal](https://www.seismicportal.eu/fdsnws/event/1/)、[中国地震台网](https://www.ceic.ac.cn/)及[国家地震科学数据中心速报](https://data.earthquake.cn/datashare/report.shtml?PAGEID=earthquake_subao)。补充 [NOAA 显著地震](https://doi.org/10.7289/V5TD9V7K) 与 [NOAA 历史海啸](https://doi.org/10.7289/V5PN93H7) 目录。地图地形由 [GMT Earth Relief](https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html) 的 SRTM15+ 10′ 地形网格经 [terrain.py](../tools/terrain.py) 绘制。标记只代表目录震中。

- 发震时间自 2010 年起。全球任一接入机构震级达到 6.5、中国境内台网速报达到 4.5、国际目录识别为中国境内且达到 5.0 的地震纳入基础集合。另补入 USGS 显著性分值达到 600 且震级达到 5.5 的事件、NOAA 显著地震、已核对的专题震例和具备匹配解的海啸源事件。地域识别依赖原始地名，边界地区可能有偏差。
- USGS 震例列表明确列出 `finite-fault`、`moment-tensor` 或 `shakemap` 时，提供有限断层、矩张量和地震动图入口。这些机构产品可能修订，单列展示，不计入论文数。国内速报同时检查台网与国家地震科学数据中心，来自同一台网的不同入口只保留一个解。
- 同机构优先用事件 ID，跨机构比对时刻、震中和震级，具体容差见 [catalogue.py](../tools/catalogue.py)。对少量已核对例外，用 [agency_links.json](../config/agency_links.json) 指定关系。国内主显示按 CENC、USGS、EMSC、NOAA 排序，其他地区优先 USGS。不同震级标度不换算，深度也是各机构原值。
- 首批编号按时间生成，之后新增震例分配下一个编号，补录和参数修订不重排。重复项合并时通过 [redirects.json](../config/redirects.json) 保留已分配的地址。双震各自有独立编号。
- 发震时刻按 UTC 储存，页面同时标出北京时间。关联论文时考虑 UTC 和当地日期，境外当地日按经度近似，跨日或夏令时附近可能需核对。NOAA 海啸有效性 3 和 4 分开展示。目录海啸标识不代表某篇论文进行了海啸观测或反演。

## 论文与预印本

元数据来源包括 [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)、[OpenAlex](https://developers.openalex.org/)、[DataCite](https://support.datacite.org/docs/api)、[EarthArXiv](https://eartharxiv.org/) 的 DOI 登记、[arXiv](https://info.arxiv.org/help/api/index.html)、[地震地质](https://www.dzdz.ac.cn/)、[地震](https://dizhen.ief.ac.cn/)、[武汉大学学报（信息科学版）](https://ch.whu.edu.cn/)和[中国地震局地震预测研究所](https://www.ief.ac.cn/kydts/index.html)公开目录与简报。每条文献保留上游标识和可用的公开入口。

中文补充来源包括[地震预测研究所](https://www.ief.ac.cn/kydts/index.html)和[地球物理震源学术信息分享](https://pku-geophysics-source.group/)的公开简报。另以 OpenAlex 期刊标识查询地球物理学报、地震学报、地震地质、地震、国际地震动态、大地测量与地球动力学、武汉大学学报（信息科学版）和地球科学的书目。未返回 DOI 的期刊索引记录保留 OpenAlex 标识和索引链接。对《地震》和《地震地质》尝试核对期刊的 DOI、出版日期、中英文题名与公开摘要。在有多个完整日期时取较早的可验证日期，并区分上线与出版。目录覆盖取决于各期刊向数据库提交的记录。少数来源只在页面标出地震发生时间，不能据此判断文章何时发表。

还按刊检索 [14 种地球物理与地震期刊](../tools/supplement.py)，包括 BSSA、SRL、Seismica、EPS、JGR Solid Earth 和 GJI。这样也有机会找到只在摘要中提及震例的论文。若候选缺少摘要，按 DOI 分批补查。

1. 首轮回溯以年度关键词、预印本登记前缀、震例名称和中文期刊目录建立候选库。定期检查依据新登记、更新或公开日期拉取重叠窗口，另按震例轮换查漏。跨源的实际截止时间不同，查询上限和上游异常显示在检查记录中。
2. 题名、地名和可得摘要经 Unicode 归一化。对中英文震例别名、序列名及地名尝试匹配，检查发震年份、日期与震级。宽泛地区需要更多证据。匹配不确定时可能漏收。双震与跨震例比较可同时挂接多场事件。详情显示关联依据。
3. DOI 归一化后合并元数据，按显式版本链、已知预印本后缀、足够长的相同标题与第一作者线索等建立版本组。改题的预印本只有在震例、第一作者、作者群和题名相符、摘要词组重合度较高且候选正式版本唯一时才可推定关联。推定关系在详情中标明，可用 DOI 逐一检查。数据集独立保留。正式期刊版本优先，原始版本链接仍可查看。无 DOI 的部分机构简报使用本地稳定标识。未完备的作者与版本信息会造成漏合或误合。
4. 题名和可得摘要按 [topics.json](../config/topics.json) 加多个主题标签。命中方法词只代表研究主题线索，不能直接证明作者用了这种观测。导读使用 [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B-GGUF) 辅助处理题名和公开摘要，检查语言、格式与数值来源。部分重点资料另据发布页整理。只掌握标题时不生成方法或结论。阅读前请分清观测、反演、正演和推断，引用时核对原文。
5. 「新近发表」限于有发表或上线日期的论文及预印本，并优先呈现震源、海啸、大地测量、地震波和余震等方向。RSS 按入库或出现新版本的时间排序，最多显示最近 50 条。补录历史论文可能出现在 RSS 中，原始发表日期单列。

没有覆盖所有付费中文库、订阅全文、未登记的预印本或全部中小地震。无匹配仅表示当前公开数据和规则尚未确认归属。本站不接收用户的数据库访问密钥。原文的版权与使用条件由各发布方确定。

## 运行方式

- 定时查询由 GitHub Actions 运行。常规轮次滚动检查地震目录、书目与预印本，并按 DOI 补查缺失元数据。专题轮换包括已整理的重点震例和由新地震地名自动生成的查询。每天另外核查 NOAA、较早的出版记录和部分国内期刊历史分段。
- 先保存公开元数据，再用独立的限时步骤生成双语导读。每条通过格式、数字、术语和来源检查后才能写回。失败时保留题录。没有公开摘要、语言检查未通过或还在等待处理时，页面只显示能核实的部分。摘要原文、队列内容和未通过检验的个别输出不进入网站。模型不负责判断震例归属。
- 每次发布先运行离线测试和链接、编号、版本、订阅等一致性检查。定时任务遇到部分源不可访问时保留已收录结果。[来源状态](https://fueryang0624.github.io/QuakeAtlas/?tab=about)显示源站返回情况，返回数也包括筛选前候选，不能按返回数计算论文数量。
- [对照阅读](../config/routes.json)由不同研究问题组织，入口指向确实归属该震例的题录。依据公开资料另行整理的说明存放在 [readings.json](../config/readings.json)。有争议的震源解释分别标明证据、观测量和结论范围。

## 手动补录与质量控制

- [cases.tsv](../config/cases.tsv) 每行依次为机构事件 ID、中文名、英文名、用竖线分隔的检索别名和可选序列名。需用制表符分隔。可在震例原始资料中查询事件标识。选择地名时优先具体地名，避免把省份别称当作特定断层。
- [associations.json](../config/associations.json) 特别记录已核实的多震例比较、海啸远场观测等关联。论文列出多场地震时，在各相关震例下都能检索，全站只计一项。
- [selected.json](../config/selected.json) 用于核实过的补充资料，`attach` 为机构事件标识列表。提供 DOI 或官方链接和公开日期；查不到结论时保留题录。已知误报可将标识和理由加入 [exclude.json](../config/exclude.json)。
- 更改后执行在线刷新以合并补充条目，再构建并校验。已收录的历史条目不会因某次源站缺失而移除。重新归并现有文献时需复核影响范围和保留原有首次收录日期。
- [status.json](../data/status.json) 记录各来源查询状态和最后完整成功时间。「部分可用」表示读到了部分数据，但分页、请求或个别详情未完成。模型故障不应阻止新题录发布。工作流部署前检查编号、来源、存储白名单、RSS、版本关系及站内跳转目标。
