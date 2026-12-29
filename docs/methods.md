# 震例文库的来源和方法

## 地震与海啸

资料来自 [USGS ComCat](https://earthquake.usgs.gov/fdsnws/event/1/)、[EMSC Seismic Portal](https://www.seismicportal.eu/fdsnws/event/1/)、[中国地震台网](https://www.ceic.ac.cn/)及[国家地震科学数据中心速报](https://data.earthquake.cn/datashare/report.shtml?PAGEID=earthquake_subao)。补充 [NOAA 显著地震](https://doi.org/10.7289/V5TD9V7K) 与 [NOAA 历史海啸](https://doi.org/10.7289/V5PN93H7) 目录。地图地形由 [GMT Earth Relief](https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html) 的 SRTM15+ 10′ 地形网格经 [terrain.py](../tools/terrain.py) 绘制。标记只代表目录震中。

- 发震时间自 2010 年起。全球任一接入机构震级达到 6.5、中国境内台网速报达到 4.5、国际目录识别为中国境内且达到 5.0 的地震纳入基础集合。另补入 USGS 显著性分值达到 600 且震级达到 5.5 的事件、NOAA 显著地震、已核对的专题震例和具备匹配解的海啸源事件。地域识别依赖原始地名，边界地区可能有偏差。
- 另保留一份[待匹配的机构目录解](../data/reserve.jsonl)，从所获记录中保留全球任一机构震级达到 5.0、国内达到 4.0 的部分中小震。早期资料覆盖不一，境外 5.5 级以下候选震例自动补录时要求题名有完整日期。没有唯一文献证据时不占用编号，也不计入网站震例数。新论文或预印本需有 DOI（含 arXiv 的 DOI）或可核实的《中国地震》期刊文章编号，题名限定单一年份和单一震级。出现完整日期时要与目录日期吻合，无日期则需具体城镇名、县市名及更接近的震级。排除歧义与缺日期的余震题名，唯一对应后再通过常规归属规则，见 [discover.py](../tools/discover.py)。未通过时保留机构解，等待其他研究或新的目录修订。补录页链接回最先找到的依据文献。
- USGS 震例列表明确列出 `finite-fault`、`moment-tensor` 或 `shakemap` 时，提供有限断层、矩张量和地震动图入口。这些机构产品可能修订，单列展示，不计入论文数。国内速报同时检查台网与国家地震科学数据中心，来自同一台网的不同入口只保留一个解。
- 同机构优先用事件 ID，跨机构比对时刻、震中和震级，具体容差见 [catalogue.py](../tools/catalogue.py)。对少量已核对例外，用 [agency_links.json](../config/agency_links.json) 指定关系。国内主显示按 CENC、USGS、EMSC、NOAA 排序，其他地区优先 USGS。不同震级标度不换算，深度也是各机构原值。
- 首批编号按时间生成，之后新增震例分配下一个编号，补录和参数修订不重排。重复项合并时通过 [redirects.json](../config/redirects.json) 保留已分配的地址。双震各自有独立编号。
- 发震时刻按 UTC 储存，页面同时标出北京时间。关联论文时考虑 UTC 和当地日期，境外当地日主要按经度近似。对国际日期变更线附近可明确识别的汤加、斐济和克马德克群岛采用当地时区，其他跨日或夏令时附近记录可能需核对。NOAA 海啸有效性 3 和 4 分开展示。目录海啸标识不代表某篇论文进行了海啸观测或反演。

## 论文与预印本

震例页的「跨库核查」提供按发震时刻检索的外链，参考 International Seismological Centre (2026), [On-line Event Bibliography](https://doi.org/10.31905/EJ3B5LV6)。同一时段可能有多场地震，请同时检查震中位置及震级。另有可复制的中英文地名查询。两者仅在读者主动打开时访问，检索返回数不计入本库。

元数据来源包括 [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)、[OpenAlex](https://developers.openalex.org/)、[DataCite](https://support.datacite.org/docs/api)、[EarthArXiv](https://eartharxiv.org/) 的[原站新稿](https://eartharxiv.org/rss/preprints/)与 DOI 登记、[arXiv](https://info.arxiv.org/help/api/index.html) 检索与 [physics.geo-ph 逐日公告](https://rss.arxiv.org/atom/physics.geo-ph)、[内陆地震](https://nldz.magtechjournal.com/CN/current)、[地震地质](https://www.dzdz.ac.cn/)、[地震](https://dizhen.ief.ac.cn/)、[武汉大学学报（信息科学版）](https://ch.whu.edu.cn/)和[中国地震局地震预测研究所](https://www.ief.ac.cn/kydts/index.html)公开目录与简报。每条文献保留上游标识和可用的公开入口。部分 Crossref 条目将机构地址写在作者列表中。存在个人署名且机构地址特征明确时，单独展示疑似机构行，作者检索和引文导出使用其余署名。集体作者和单独机构署名按原表保留。

EarthArXiv 每轮读取原站新稿，每日加查地球物理与地震学、构造、海洋学、遥感四个主题的[更新索引](https://eartharxiv.org/sitemap.xml)，回看至少六天。先取题录和版本号，再按震例匹配。每轮最多核对 18 份详情，优先查新稿，同时为积压与重试条目留位。到达时间预算或遇到限流时保留未读编号与原日期。原站明确指向正式发表版本时才提取该链接。相同 DOI 的版本更新沿用最早可核实的投稿日期，修订时间单列。原站与 DOI 登记互相补充，受收录延迟、分类和元数据完整度影响。

[EGUsphere](https://egusphere.copernicus.org/) 与四刊 [Solid Earth](https://se.copernicus.org/)、[Natural Hazards and Earth System Sciences](https://nhess.copernicus.org/)、[Earth System Science Data](https://essd.copernicus.org/) 和 [Ocean Science](https://os.copernicus.org/) 每轮检查近期列表。短介绍用于筛选线索，导读以题录页摘要为据。核对出版者、期刊、文章地址和 DOI，区分公开讨论的预印本和正式文章。外部预印本在此开展讨论时，采用原预印本 DOI。若原始公开日期不详，使用首次发现日期，暂不列入按发表日期计算的周报。

中文补充来源包括[中国地震局地球物理研究所](https://www.cea-igp.ac.cn/kydt/index.html)、[地球物理勘探中心](https://www.gec.ac.cn/index/list-7.html)、[中国地震局工程力学研究所](https://www.iem.ac.cn/zxgl/zhxw)、[地震预测研究所](https://www.ief.ac.cn/kydts/index.html)和[地球物理震源学术信息分享](https://pku-geophysics-source.group/)的公开简报。另以 OpenAlex 期刊标识查询地球物理学报、地震学报、地震地质、地震、国际地震动态、大地测量与地球动力学、武汉大学学报（信息科学版）和地球科学的书目。未返回 DOI 的期刊索引记录保留 OpenAlex 标识和索引链接。对[《中国地震》](https://zgdz.ijournals.cn/)校验官网文章编号和题名，保留在线发表日期与期刊提供的英文标题。没有 DOI 时直接链接期刊页面。对《地震》《内陆地震》和《地震地质》尝试核对期刊的 DOI、出版日期、中英文题名与公开摘要。在有多个完整日期时取较早的可验证日期，并区分上线与出版。目录覆盖取决于各期刊向数据库提交的记录。少数来源只在页面标出地震发生时间，不能据此判断文章何时发表。

地球物理研究所和物探中心分别检查科技支撑简报与震后科考成果，排除只有考察行程和会议的消息。同一次地震的连续简报分期列出。地球所简报写明北京时间、经纬度与震级时，用三个条件复核唯一的震例，处理同日同震级和跨时区日期差。工程力学研究所的「综合信息」中，仅纳入有震例依据的强震动记录、震源、波场和模拟等技术材料。它们归为机构简报，保留发布日期和原页链接，和期刊论文、预印本分开统计。

对 [EGU 年会摘要](https://meetingorganizer.copernicus.org/EGU26/)单独识别会议编号。即使由预印本平台登记，也按会议资料统计。Copernicus 历史讨论稿另按预印本收录。会议、观测资料和技术简报不计入周报中的期刊论文与预印本数。

还按刊检索 [14 种地球物理与地震期刊](../tools/supplement.py)，包括 BSSA、SRL、Seismica、EPS、JGR Solid Earth 和 GJI。另按 OpenAlex 的[地震与构造](https://openalex.org/topics/T10110)和[地震与海啸效应](https://openalex.org/topics/T14146)主题检索近 18 天的论文与预印本，每次至多取 4 页。这样也有机会找到只在摘要中提及震例的论文。主题命中只用于扩展候选范围，仍须核对具体震例。若候选缺少摘要，按 DOI 分批补查。

1. 首轮回溯以年度关键词、预印本登记前缀、震例名称和中文期刊目录建立候选库。定期检查依据新登记、更新或公开日期拉取重叠窗口，另按震例轮换查漏。跨源的实际截止时间不同，查询上限和上游异常显示在检查记录中。
2. 题名、地名和可得摘要经 Unicode 归一化。对中英文震例别名、序列名及地名尝试匹配，检查发震年份、日期与震级。宽泛地区需要更多证据。匹配不确定时可能漏收。双震与跨震例比较可同时挂接多场事件。详情显示关联依据。
   - 缺少年份、日期与震级时，必须能在题名中识别出具体震名。易与 2004 年海啸混淆的亚齐不能据地名归入 2012 年东印度洋双震。在中小震所在地区发表的其他文章需重新判断。少量有 DOI 的相关论文会留在「跨库核查 → 待核线索」，只作复核入口。线索不出现在研究统计、全文库检索、RSS 和周报中。每轮在原有 OpenAlex 批量查询中留出最多 20 个位置，优先查从未复核或最久未查的 DOI。成功请求才更新核查时间。补齐摘要、题名或修订资料并通过同一匹配规则后，线索进入正式记录。已匹配或撤回的记录从待核列表移除。
3. DOI 归一化后合并元数据，按显式版本链、已知预印本后缀、足够长的相同标题与第一作者线索等建立版本组。改题的预印本只有在震例、第一作者、作者群和题名相符、摘要词组重合度较高且候选正式版本唯一时才可推定关联。对不同平台重复发布、改题或中间名写法不同的预印本，另检查足够长的摘要是否一致，且作者名单、震例、题名和候选数量均须通过校验。为跨轮次比对，部分预印本只存规范化摘要的 SHA-256 校验值。不会只凭摘要相同合并记录，期刊的编者按可能同时介绍多篇文章。推定关系在详情中标明，可用 DOI 逐一检查。数据集独立保留。正式期刊版本优先，原始版本链接仍可查看。无 DOI 的部分机构简报使用本地稳定标识。未完备的作者与版本信息会造成漏合或误合。
4. 题名和可得摘要按 [topics.json](../config/topics.json) 加多个主题标签。命中方法词只代表研究主题线索，不能直接证明作者用了这种观测。导读使用 [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B-GGUF) 辅助处理题名和公开摘要，检查语言、格式与数值来源。另查题名与导读震级的一致性，多震级混在一起且难以区分时，暂时不给出含震级的自动导读。规则不能保证量纲、事件归属和科学理解都正确。部分重点资料另据发布页整理。只掌握标题时不生成方法或结论。阅读前请分清观测、反演、正演和推断，引用时核对原文。
5. 「新近发表」限于有发表或上线日期的论文及预印本，并优先呈现震源、海啸、大地测量、地震波和余震等方向。RSS 按入库或出现新版本的时间排序，最多显示最近 50 条。补录历史论文可能出现在 RSS 中，原始发表日期单列。`recent.xml` 和 `sources.xml` 则严格取近 30 天有完整公开日期的论文与独立预印本，以最近一次云端核查的北京时间为日期基准。前者覆盖全部方向，后者关注震源、破裂、余震、地震波、形变与海啸。两种订阅均最多 50 条，网站可检索更早的条目。

没有覆盖所有付费中文库、订阅全文、未登记的预印本或全部中小地震。无匹配仅表示当前公开数据和规则尚未确认归属。本站不接收用户的数据库访问密钥。原文的版权与使用条件由各发布方确定。

[arXiv 公告](https://info.arxiv.org/help/atom_specifications.html)和跨学科 API 搜索分别检测。两路按相同 arXiv 编号归并，以较高版本为准。更新公告中的日期仅表示修订被公布，缺少首发时间时标作发现日期。版本变化进入按收录排序的列表，不重置已经核实的首发日期。

[地震工程学报](https://cjournal.hep.com.cn/1000-0844/CN/current)和[世界地震工程](https://cjournal.hep.com.cn/1007-6069/CN/current)按当期目录检查。逐篇核对刊名、题名和 DOI，优先采用已到达的网络上线日期，不用稿号推断发表年份。同一个站点的两刊按顺序访问，遇到限流则留到下轮。回溯只访问公开目录和题录，不发布原文或完整摘要。

OpenAlex 的全库关键词、地球物理期刊、国内期刊与地震海啸专题共用访问额度。收到限流响应后，本轮停止请求该来源，未轮到的项目保留原尝试和成功时间。下轮从后一个项目开始，防止排在末尾的专题始终查不到。

### USGS 地学出版物

[USGS Publications Warehouse](https://pubs.usgs.gov/documentation/web_service_documentation) 用于查找美国地质调查局参与的论文、开放文件报告及配套图件，与提供发震时间和位置的地震目录分开。每轮分别查询最近公开、最近修改的条目，重叠回看至少四天，按 DOI 合并。只用出版日期或可核对的出版年份排序，元数据修改时间不当作发表日期。报告、底图单列在研究简报里，专著章节、整本文集不计入期刊论文。入库前仍需核对研究震例。

如需复现历史回查，可在本地运行 `python tools/usgs_works.py --history`。该命令按 earthquake、tsunami、aftershock、coseismic 查找 2010 年以来的候选元数据，仅写入本地缓存。公开快照只保留引文、来源链接、索引词和整理后的导读。摘要用于判断相关性，作者联系字段不参与处理。

### 期刊目录补查

[60 种期刊的 ISSN 清单](../config/journals.tsv)包括地震学、震源物理、大地测量、遥感、海洋、海啸及部分中英文区域期刊。每轮向 Crossref 按 ISSN 分组请求最近登记的论文，不要求题名出现地震名称。深度检索也复查最近更新的元数据，补充上线日期、摘要与版本关系。期刊名称和 ISSN 依据 OpenAlex 期刊记录整理，排除校验位错误的号码。ISSN 仅用于取得候选，收录仍须满足震例匹配规则。期刊可能没有为个别文章注册 Crossref DOI，或尚未交付完整元数据。

### 论文里的震例扮演什么角色

有些多震例研究把地震列在样本表中，标题只写区域或方法。逐行核对后，这些研究也会出现在相应震例下。原表的数据行从 1 开始计数，不含表头。详情中先列出当前震例，行号始终按原表显示。

- [Berngardt 等的表 1](https://doi.org/10.1002/2016JA023511) 列出 28 场地震。核对发震时刻、震级和位置。没有检出电离层扰动的样本也包含在内。
- [Kolínský 等的表 1](https://academic.oup.com/view-large/136097941) 列出 20 场地震。按 UTC 时间、震级和深度核对，结合地点确认。论文用多场远震考察面波的传播方向。
- [圣克鲁斯群岛海啸研究的图 1](https://nhess.copernicus.org/articles/15/1371/2015/) 同时给出主震及两次余震的机制。对照 [Mw 7.1 正断层余震](https://earthquake.usgs.gov/earthquakes/eventpage/usc000f1se/moment-tensor) 与 [Mw 7.0 走滑余震](https://earthquake.usgs.gov/earthquakes/eventpage/usc000f1ts/moment-tensor) 的发震时间及矩张量。余震页标出“余震对照”，海啸滑动模型只对应主震。

这类关联存放在 `config/selected.json` 的 `sampleTable` 和顺序排列的 `attach` 列表，或 `config/readings.json` 的逐震 `roles`。不按地区批量推断样本。合并版本后全库计一次，单场计数可以重叠。

## 反投影图解

图解和 CSV 改编自 Felipe Vera、Frederik Tilmann、Joachim Saul 的 [Zenodo 10495468 存档](https://doi.org/10.5281/zenodo.10495468)。原始数据采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权。方法见 [JGR: Solid Earth 论文](https://doi.org/10.1029/2023JB027260)。这一固定数据版本含 2010 至 2022 年间 56 个样本。文献检索持续更新，反投影图仅在有公开成像数据、授权和可核对时刻的震例下提供。站点不自行处理原始波形。

- S1 的相干性峰值文件给出经纬度、相对时间和归一化能量。时间曲线取自同一场地震的辐射能量序列。保留同秒多峰，不为峰点强行连线。散点的颜色表示时间，大小随相对能量增大。不同事件各自归一化，不能跨事件直接比较能量大小。
- S2 记录人工判断的终点及对应破裂长度，S3 记录自动判断的终点。时间很长的曲线默认放大破裂区段，可切换全程。滑块范围沿用 S1 的位置采样。CSV 包含完整辐射时间序列和同期的全部位置，某秒有多个位置时，时间序列值重复出现，按秒取一条即可。没有峰位的时间段坐标留空。
- 平面坐标以 S2 的经纬度为中心进行球面等距方位投影，半径取 6371 km，东和北为正向。文件将原始经纬度与相对能量保留至六位小数，导出的平面坐标保留至 0.01 km。小数精度不代表实际空间分辨率。台阵几何、深度震相和传播路径都会影响成像，不可用峰点位置直接替代滑动分布。
- 表中 UTC 时刻、震中距离和震级必须对应唯一台网事件。第 11、49、52 号样本的目录名与 S2 时刻有出入。第 49 号原表的时间格式也有异常，使用 S1 目录的 2019-02-22 10:17 UTC 和震中位置，对照 [USGS 记录](https://earthquake.usgs.gov/earthquakes/eventpage/us2000jlfv/) 确认。另两例保留 S2 时刻。第 45 号的 300 秒窗覆盖南桑威奇双震，起点接近 [第一震](https://earthquake.usgs.gov/earthquakes/eventpage/us6000f4ly/) 。只保留一份成像结果，不能将所有峰都解释成第一震。
- 复现时运行 `python tools/ruptures.py --import-data`。程序核对固定版本文件的 SHA-256 和 56 场震例的唯一性，只写入衍生的 `config/vera2024.jsonl`。常规构建读取此文件，无须重复下载原始压缩包。

## 运行方式

[云端执行判断](../tools/cloud_plan.py)读取最新入库时间和线上版本。北京时间每小时第 11 分钟安排一次检查，第 43 分钟另有[补查](../.github/workflows/recovery.yml)。两个入口共用同一 [Actions 工作流](../.github/workflows/site.yml) 和互斥队列，检查上一次实际入库时间。备用入口手动运行时只做离线校验和重新发布，需要查新时请使用主工作流的 refresh。距上次定时入库不足 45 分钟，或手动入库不足 25 分钟，且网站已反映同一轮数据时跳过。若入库成功但部署缺失，优先重建网站，无须重新请求书目库。首次检查、错过前一轮或没有近期数据时进行完整检索。上游仍可能延迟或错过调度，见 [GitHub 的调度说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)。页面的刷新记录只列出已写入数据的检索任务，跳过、失败、重发和单独的代码推送另见 Actions。

- 定时查询由 GitHub Actions 运行。常规轮次滚动检查地震目录、书目与预印本，并按 DOI 补查缺失元数据。专题轮换包括已整理的重点震例和由新地震地名自动生成的查询。每天另外核查 NOAA、较早的出版记录和部分国内期刊历史分段。
- 先保存公开元数据，再用独立的限时步骤生成双语导读。每条通过格式、数字、术语和来源检查后才能写回。失败时保留题录。没有公开摘要、语言检查未通过或还在等待处理时，页面只显示能核实的部分。摘要原文、队列内容和未通过检验的个别输出不进入网站。模型不负责判断震例归属。
- 每次发布先运行离线测试和链接、编号、版本、订阅等一致性检查。定时任务遇到部分源不可访问时保留已收录结果。[来源状态](https://fueryang0624.github.io/QuakeAtlas/?tab=about)显示源站返回情况，返回数也包括筛选前候选，不能按返回数计算论文数量。
- [对照阅读](../config/routes.json)由不同研究问题组织，入口指向确实归属该震例的题录。依据公开资料另行整理的说明存放在 [readings.json](../config/readings.json)。有争议的震源解释分别标明证据、观测量和结论范围。

## 手动补录与质量控制

- 可用 `python tools/extend_reserve.py --first 2010` 预览 USGS ComCat 5.0 至不足 5.5 级的历史候选，核对后加 `--write` 写入候选库。重复执行会排除已有机构编号和相近的目录解。日常更新由云端的滚动查询完成，无需每天重跑历史目录。
- 执行 `python tools/recheck.py` 可以按现行规则复核旧题名关联。默认只在缓存写入修改清单。核对后加 `--write` 可保存调整，来源明确的同一研究其他版本和人工核对记录会保留。研究所公开简报的历史补查可用 `python tools/fieldnotes.py igp --pages 3` 或 `python tools/fieldnotes.py gec --pages 3`，每轮增量检索会另查首页。
- 按研究主题补查历史元数据可用 `python tools/topics.py --first 2010 --last 2026 --limit 10`，每次从上轮完成的页之后继续，限流即停。历史主题补查限有摘要、DOI、以这两个主题为主要分类且不在上述 14 种期刊中的文章。关键词历史元数据补查可用 `python tools/backfill.py earthquake --start 2020 --end 2020 --step 3`。每个季度核对返回的不同 DOI 数与上游搜索总数。出现短页会继续向后取数。若结果未取完，使用更小的时间窗重试。临时题录只进本地缓存，`python tools/library.py --rebuild` 生成本机缓存范围内的候选清单，发布前需要与在用数据合并并审查差异。
- 先归并本轮震源目录，随后给近期震例安排额外的题名检索。以发震时刻起算，首轮和满 1、3、7、14、30、60、90 天分别进入补查队列。每轮最多增加 3 个查询，优先处理新震与关注清单，再处理其余到期项。普通轮查已命中相同目标时共享结果。晚到的震例从当前阶段开始，避免重复请求。到第 105 天结束这组加查，此后仍参与全库增量匹配及常规轮查。失败的请求不记成功，不推进该震例阶段。
- 震例页的「自动检索记录」区分全库最近检查与 Crossref 最近一次定向查询。时间只说明接口成功返回，不能据此断定已搜全。每次定向回查最多读取 120 条候选，中文地名、英文地名及拼音轮换，入库前还要重新核对具体地震。
- [dated.json](../config/dated.json) 按机构事件 ID 增补仅在题名明确写出发震日期时使用的地名。对比研究保留多个日期，目录同时考虑 UTC 和当地日期。对土耳其哈塔伊等同时是受灾地区和后续震中的地点，结合日期、震级与事件名区分主震序列研究与后续地震。无法细分的受灾区研究标明为序列关联。
- [watch.json](../config/watch.json) 指定重点震例额外回查词。每轮在新增元数据之外，按清单长度轮查 1 至 4 个重点词、国内外近期事件、3 个已有专题与部分自动生成的地点，去掉重复检索词。重点词不超过 48 项时，12 个成功轮次可遍历列表。其余正式震例按来源和地名滚动覆盖，个别检索可能因为限流、分页或缺少地点暂缓。
- [Run workflow](https://github.com/FuerYang0624/QuakeAtlas/actions/workflows/site.yml) 的 `track` 与 `place` 对应 `python tools/update.py --track QA-03387 --place Baqing`。可以先加 `--dry` 检查，不写入正式索引。若本库和候选目录均无该事件，仅凭事件 ID 向 [USGS](https://earthquake.usgs.gov/fdsnws/event/1/) 官方面向事件的接口取回震源参数。时刻、震级、地震类型或标识检查不通过时拒绝补录。输入的自定义地名只进入轮查清单，不给论文匹配增加证据。移除某一额外回查词，删除 [watch.json](../config/watch.json) 中对应的一行并保持合法 JSON 即可。原有编号、全库匹配和已收录文献仍保留。
- [cases.tsv](../config/cases.tsv) 每行依次为机构事件 ID、中文名、英文名、用竖线分隔的检索别名和可选序列名。需用制表符分隔。可在震例原始资料中查询事件标识。选择地名时优先具体地名，避免把省份别称当作特定断层。
- [associations.json](../config/associations.json) 特别记录已核实的多震例比较、海啸远场观测等关联。论文列出多场地震时，在各相关震例下都能检索，全站只计一项。
- [selected.json](../config/selected.json) 用于核实过的补充资料，`attach` 为机构事件标识列表。提供 DOI 或官方链接和公开日期；查不到结论时保留题录。已知误报可将标识和理由加入 [exclude.json](../config/exclude.json)。
- 更改后执行在线刷新以合并补充条目，再构建并校验。已收录的历史条目不会因某次源站缺失而移除。重新归并现有文献时需复核影响范围和保留原有首次收录日期。
- 每日查询 [Crossref 撤稿元数据](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/)。如果题名明确标为撤回、撤稿，或 Crossref 的 `update-to` 指向本库 DOI 且类型为撤稿或撤回，移出相应版本并保留排除记录。普通更正不移除原论文。OpenAlex 明确返回 [is_retracted](https://help.openalex.org/data/works/attributes/) 标记时，也会隐藏对应 DOI，待复核。排除清单可追溯人工核实的撤稿和重复出版通知。源站未标注、缺少对应 DOI 或早期元数据未覆盖时仍可能漏查。
- [status.json](../data/status.json) 记录各来源查询状态和最后完整成功时间。「部分可用」表示读到了部分数据，但分页、请求或个别详情未完成。模型故障不应阻止新题录发布。工作流部署前检查编号、来源、存储白名单、RSS、版本关系及站内跳转目标。
