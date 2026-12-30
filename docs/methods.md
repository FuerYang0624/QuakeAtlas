# 震例文库的来源和方法

## 地震与海啸

资料来自 [USGS ComCat](https://earthquake.usgs.gov/fdsnws/event/1/)、[EMSC Seismic Portal](https://www.seismicportal.eu/fdsnws/event/1/)、[中国地震台网](https://www.ceic.ac.cn/)及[国家地震科学数据中心速报](https://data.earthquake.cn/datashare/report.shtml?PAGEID=earthquake_subao)。补充 [NOAA 显著地震](https://doi.org/10.7289/V5TD9V7K) 与 [NOAA 历史海啸](https://doi.org/10.7289/V5PN93H7) 目录。地图地形由 [GMT Earth Relief](https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html) 的 SRTM15+ v2.7 全球 6′ 和 1′ 像元配准网格经 [terrain.py](../tools/terrain.py) 绘制。标记只代表目录震中。

网页底图取自 [earth_relief_06m_p.grd](https://oceania.generic-mapping-tools.org/server/earth/earth_relief/earth_relief_06m_p.grd)，原网格为 3600 × 1800。经度从西向东，纬度翻转为北上，西北向光照，海陆分别设色。制图时将纹理抗锯齿缩放为 2880 × 1440，再由浏览器进行正射或等距圆柱投影。可用 `python tools/terrain.py earth_relief_06m_p.grd` 重绘，2026 年 12 月 29 日所用网格的 SHA-256 为 `b881500f34739b844658ecb00ce86d9352f9a2a45a1e88f26b914d496ea1b38e`。

- 发震时间自 2010 年起。全球任一接入机构震级达到 6.5、中国境内台网速报达到 4.5、国际目录识别为中国境内且达到 5.0 的地震纳入基础集合。另补入 USGS 显著性分值达到 600 且震级达到 5.5 的事件、NOAA 显著地震、已核对的专题震例和具备匹配解的海啸源事件。地域识别依赖原始地名，边界地区可能有偏差。
- 另保留一份[待匹配的机构目录解](../data/reserve.jsonl)，从所获记录中保留全球任一机构震级达到 5.0、国内达到 4.0 的部分中小震。早期资料覆盖不一，境外 5.5 级以下候选震例自动补录时要求题名有完整日期。没有唯一文献证据时不占用编号，也不计入网站震例数。新论文或预印本需有 DOI（含 arXiv 的 DOI）或可核实的《中国地震》期刊文章编号，题名限定单一年份和单一震级。出现完整日期时要与目录日期吻合，无日期则需具体城镇名、县市名及更接近的震级。排除歧义与缺日期的余震题名，唯一对应后再通过常规归属规则，见 [discover.py](../tools/discover.py)。未通过时保留机构解，等待其他研究或新的目录修订。补录页链接回最先找到的依据文献。
- USGS 震例列表明确列出 `finite-fault`、`moment-tensor` 或 `shakemap` 时，提供有限断层、矩张量和地震动图入口。这些机构产品可能修订，单列展示，不计入论文数。国内速报同时检查台网与国家地震科学数据中心，来自同一台网的不同入口只保留一个解。
- 同机构优先用事件 ID，跨机构比对时刻、震中和震级，具体容差见 [catalogue.py](../tools/catalogue.py)。对少量已核对例外，用 [agency_links.json](../config/agency_links.json) 指定关系。国内主显示按 CENC、USGS、EMSC、NOAA 排序，其他地区优先 USGS。不同震级标度不换算，深度也是各机构原值。
- 首批编号按时间生成，之后新增震例分配下一个编号，补录和参数修订不重排。重复项合并时通过 [redirects.json](../config/redirects.json) 保留已分配的地址。双震各自有独立编号。
- 发震时刻按 UTC 储存，页面同时标出北京时间。关联论文时考虑 UTC 和当地日期，境外当地日主要按经度近似。对国际日期变更线附近可明确识别的汤加、斐济和克马德克群岛采用当地时区，其他跨日或夏令时附近记录可能需核对。NOAA 海啸有效性 3 和 4 分开展示。目录海啸标识不代表某篇论文进行了海啸观测或反演。

### 震源与观测资料

[机构目录校验](../tools/directories.py)把主目录与候选小震一起比对。发震时差上限 18 秒、震中距上限 65 公里，结合震级差收紧条件。两边都唯一才展示对应编号。补充的机构解不更改原有发震时刻、震中、震级或震例编号。台网修订可能造成暂时缺项。

- [GFZ GEOFON](https://geofon.gfz.de/citation/) 用 FDSN 目录查询 M ≥ 4.5，并对 M ≥ 5.25 读取 QuakeML 中的首选震源机制引用。有该引用才显示机制入口。资料来自 GEOFON 及 GEVN 合作台网，参见 [Quinteros 等，2021](https://doi.org/10.1785/0220200415)。
- [Global CMT Project](https://www.globalcmt.org/CMTsearch.html) 查询 Mw ≥ 6 的 CMTSOLUTION，按官方分页继续到末页。用首行的参考震源核对发震时刻和位置，另列反演矩心深度。每日的深度检查回查最近 125 天。参见 [Ekström 等，2012](https://doi.org/10.1016/j.pepi.2012.04.002)。
- International Seismological Centre (2026), [On-line Event Bibliography](https://doi.org/10.31905/EJ3B5LV6)，参见 [Di Giacomo 等，2014](https://doi.org/10.1785/0220130143)。先按事件编号合并分散的书目，再按 DOI 去重。每轮查近 184 天，另轮查 2010 年以来的一个历史季度，超过 500 个震例时拆分。书目中的 DOI 用于查漏，仍要通过学科筛查，并有独立的日期、年份加地点或震级、特定震名等证据才可关联。失败的 DOI 请求保留待查队列。网页原始书目链接按发震分钟查询，须核对显示的 ISC 编号。
- 对《地球物理学报》《地震学报》《地震地质》《地质力学学报》和《武汉大学学报（信息科学版）》，另用 [DOI Handle 服务](https://www.doi.org/the-identifier/resources/factsheets/doi-resolution-documentation) 核对 ISC 英文题录。要求书目链接与所列 DOI 一致，刊名与 DOI 规则匹配，登记指向相符的期刊或登记平台。每轮最多核对 12 个，网络故障不取消其他来源。若只掌握年度，出版日期仅列年份。登记核对不能证明文章结论，也不能保证下载权限。
- 点击查询才向 [EarthScope](https://service.earthscope.org/fdsnws/) 或 [Copernicus Data Space](https://documentation.dataspace.copernicus.eu/APIs/OData.html) 发送当前震例的公开时间与位置。前者检索震中 5° 内有效的公开 BHZ、HHZ 通道，可按震前 1 分钟至震后 30 分钟请求 miniSEED。只读取台站信息无法保证波形可用，下载时请按台网要求引用。后者查询震前后各 24 天覆盖震中点的 Sentinel-1 SLC 产品，时间为 UTC，最多展示返回的 100 景。按相对轨道、升降轨、模式与极化分组。震中点与有限断层范围并不等同，使用前还需检查子波束、共同突发覆盖、时空基线及相干性。

### 有限断层模型与同震雷达资料

- [USGS 有限断层产品](https://earthquake.usgs.gov/data/finitefault/)单列各模型的编号、更新时间和原始附件。网站从 2010 年起查 ComCat 中带 `finite-fault` 的震例，按地震与产品元数据中的机构标识和别名核对。仅在产品清单明确给出该版本的附件、长度和 USGS 路径时提供链接。有多套断层面时分别展示。历史打包目录单列，已有独立版本时不再把同一事件的旧合订包计为一套新解。
- FSP、PARAM、GeoJSON 和地震矩率描述反演模型。DISP 是模型预测的地表位移，不能用作实测 GNSS。降采样干涉图属于反演输入资料，不等同于 Sentinel-1 原始雷达影像。比较不同模型时，应核对断层几何、数据带宽和反演约束。
- 矩率图使用清单内 `moment_rate.mr`。先比对文件长度和校验值，再检查时间间隔、非负性与单位。旧版纯数字序列按秒、dyn·cm/s 检验，转换因子为 10⁻⁷。带表头的序列按 N·m/s 检验。只有矩率乘采样间隔求和与同版标量矩相差不到 5% 时才绘图。阴影区间从累计地震矩达到 5% 的第一个采样点至达到 95% 的第一个采样点。曲线按自身峰值归一化，去除末尾低于峰值十万分之一的近零填充，按时间分箱显示均值。峰值时刻、百分位和时间跨度从原样本计算。5%–95% 跨度不代表完整破裂持续时间。仅凭图的高度不能比较两个地震的能量或地震矩。
- [COMET 地震响应目录](https://comet.nerc.ac.uk/earthquakes/COMET_EIDP.html)通过 USGS 事件编号对接。列名、链接、日期和编号必须一致。两类产品均要求起震时差不超过 18 秒、震中相距不超过 65 千米、震级差不超过 1。进入 [LiCSAR](https://doi.org/10.3390/rs12152430) 响应页后，还应核对影像日期是否跨越地震、轨道和相干性。使用产品时请按原站要求注明 COMET、Copernicus 和数据年份。
- [更新程序](../tools/source_products.py)每轮检索 USGS 的变动，优先新事件和修订产品，深查时再轮检旧产品、复查 COMET 目录。单项失败保留可用记录，不合格的曲线不展示。模型、附件与响应网页不计入论文数。

### 日本与新西兰的区域反演资料

- [NASA JPL ARIA 的 COSEIS 目录](https://aria-share.jpl.nasa.gov/COSEIS-ONE_STOP_SHOP/catalog.json)同时收录应急与历史产品。按项目给出的 USGS 编号回查，在相差不超过 12 秒、35 千米和 0.6 级时，才接受对应震例。候选库中有这类观测证据的震例可获得新编号，沿用原有编号和永久链接。每次刷新核对数据版本、时间、目录与产品名、采集时段和参与震例，目录回退、内容异常缩水或解析失败时保留上次有效清单。
- 单份影像按产品标识只计一次。按目录的 `contributing_events` 给各相关震例分别挂接，保留原始主震、双震、前震或余震标记。目录名所指地震可能和标注的主震不同。Sentinel-1 为视线向位移，Sentinel-2 为震前与震后两个合成时段之间的水平偏移。合成期内的其他地震也可能有贡献。页面显示产品信息，用户自行向 [JPL](https://aria-share.jpl.nasa.gov/COSEIS-ONE_STOP_SHOP/) 请求原产品。文件大小来自首次核对的公开存档，未知时留空。
- [ESM 3.0](https://doi.org/10.13127/esm.3) 由 Mascandola 等和 ORFEUS Strong-Motion SMC 发布，托管于 INGV。先查[发震目录](https://esm-db.eu/fdsnws/event/1/query-options.html)，从 2010 年分年查询，接口条件为 `minmagnitude=4.6`。接口可以按任一震级筛选，表中给出的首选震级有时更低。与震例主解核对时，要求时差不超过 12 秒、水平距离不超过 35 千米、震级差不超过 0.6，两个方向均须唯一。双震冲突不凭时间或地名硬配。
- 按核准的 ESM 编号读取[公开台站表](https://esm-db.eu/esmws/flatfile/1/query-options.html)，逐行核对事件编号及坐标。只发布有记录的事件和台网小计，台站按每场的“台网代码 + 台站代码”去重。跨震例复用一个台站时会分别计数。CSV 在原站生成，最新数目可能变化。台站表与加速度波形的权限、分量和处理版本应分别核对。常规轮查当年记录，深查按年份轮换回查旧台站表。临时空响应或请求失败时沿用已核准的结果。
- [日本防灾科研 NIED 强震反演目录](https://www.kyoshin.bosai.go.jp/ja/inversion/)列出发布方的图文说明、事件时刻、Mj 震级和部分数字模型。JST 比 UTC 快 9 小时。目录只有分钟精度，在日本周边用发震时刻和震级复核。若同一时间窗的候选超过一场，先不挂接。2016 年熊本主震的曲面断层与矩形断层计算保留为两个解。公开说明可以直接看，[数字资料集](https://doi.org/10.17598/NIED.0031)需在原站注册后按相应文件名下载。没有数字文件的报告不算作数据下载。
- [GeoNet 震源模型库](https://github.com/GeoNet/data/tree/main/rupture-models)按具体版本和文件名引用。读取 model.meta 的事件编号，用 [GeoNet FDSN](https://service.geonet.org.nz/fdsnws/event/1/) 的首选震源时间、位置和震级核对目录。采用 Pacific/Auckland 当地日期以处理跨日和夏令时，UTC 时差不超过 14 秒，震中距不超过 55 千米，震级差不超过 0.65。多个候选均符合时不自动匹配。2011 年 12 月基督城两场地震共享同一套形变反演，2016 年凯库拉则有两套独立版本。
- 子断层数取 CSV 的非空数据行数。滑动峰值取以米为单位的滑动列最大值，同时检查 FSP 事件编号。深度取值或单位有疑点时不展示滑动峰值，保留原表并加提示。2021 年东角的插图名与事件编号不一致，图件只在原目录保留。模型参数不可当作实测地表位移。请遵守 [GeoNet 使用条件](https://www.geonet.org.nz/policy)，并引用相应模型的原始论文。感谢新西兰 GeoNet 计划及 NHC、Earth Sciences NZ、LINZ、NEMA 和 MBIE 提供资料。
- 日本目录每轮核对，GeoNet 文件树在深查时核对。文件有更新才重新读取元数据、CSV、FSP 及台网解。响应不完整、核对失败或网络受限时沿用之前已验证的文件。站内仅存目录标识、原站链接与少量摘要字段，原始模型留在发布机构。日本 DOI 题录通过 [JaLC](https://api.japanlinkcenter.org/api-docs/index.html) 核验。只有明确的出版月份时，日期保留至月。

### 观测点与测站时间序列

- [NGL 地震专题](https://geodesy.unr.edu/)单独跟踪位移表、位移图和台站分布图。以文件内的 USGS 事件标识匹配震例，发布日只作时间校验。波多黎各 2020 年地震经 [ComCat 多标识](https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&eventid=us70006vll)确认。土耳其双震分别关联两份表，委内瑞拉双震的位移图只表示合计结果。表中横向位移取每站东、北分量的平方和开根号后换算为毫米，展示表内最大值。无论观测窗长度和台站分布如何，都不能直接将该值当作断层面峰值滑动量。不同发布版本的记录数不可相加作独立台站数。引用时请同时注明 [Blewitt 等（2018）](https://doi.org/10.1029/2018EO104623) 和原始台站来源。
- [Nevada Geodetic Laboratory](https://geodesy.unr.edu/) 的[最终日解](https://geodesy.unr.edu/NGLStationPages/DataHoldings.txt)、[快速日解](https://geodesy.unr.edu/NGLStationPages/DataHoldingsRapid24hr.txt)和 [5 分钟快速解](https://geodesy.unr.edu/NGLStationPages/DataHoldingsRapid5min.txt)按站码独立核对日期范围。经度转换为 −180° 至 180°，距离为球面震中距。起止日之间可能缺测。位置序列使用 IGS20，不能直接当同震位移。请同时注明原始网络、NGL 和 [Blewitt 等，2018](https://doi.org/10.1029/2018EO104623)。
- [NOAA NCEI 全球历史海啸数据库](https://doi.org/10.7289/V5PN93H7)按起震年取观测记录，要求公开、无疑义标记、海啸有效性 3 或 4、成因代码 1 至 3。将海啸 ID、地震 ID、有效性及 UTC 起震日期与震例交叉核对。记录条数不等于独立台站数。缺失字段留空，零值原样保留，走时按来源小时及分钟字段换算，距离按源站公里值保留三位小数。
- CSV 中 `water_value_m` 需按 `method_code` 和 `method` 解读。验潮记录、深海传感器、现场水位高度、爬高和淹没水深等[分别定义](https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ngdc.mgg.hazards%3AG02151)，不可混为一种高度。横向距离来自 `runupHoriz`。观测表不含波形样本，可凭原始记录号回源核对。识别出浮标号码的深海站还提供 [DART 资料入口](https://www.ngdc.noaa.gov/hazard/dart/)，时间和可用性以 NOAA 档案为准。
- [核对程序](../tools/observatories.py)在每日深度更新时复查三个站表、本年和上一年的海啸记录，并轮查一个最早核对的年份。遇到限流、重复记录、日期越界、数量异常或分页不全，受影响的快照沿用上次结果。站表和观测表按需读取，独立于题录与论文数。

### 按站找海啸观测

- [NOAA PMEL 专题](https://nctr.pmel.noaa.gov/database_devel.html)提供震例说明，部分含海啸传播模拟和实测波形对比。程序核对机构专题正文的 UTC 时间、地图位置和震级。要求时间差不超过 90 秒、震中距离不超过 55 km、震级差不超过 0.35，并且候选唯一、震例有 NCEI 地震与海啸编号。2012 年[海达瓜伊](https://nctr.pmel.noaa.gov/queencharlotte20121027/)的当地日期与 UTC 相差一天，2014 年[格雷罗](https://nctr.pmel.noaa.gov/guerrero20140418/)的地图年份与报告正文不一致，分别以正文的 UTC 时刻核对。
- [DART 与沿岸验潮资料](https://www.ngdc.noaa.gov/hazard/data/DART/)按 USGS 事件 ID、NOAA 两个编号及 UTC 发震日匹配。现有八次地震允许直接查看测站文件，未核实或非地震成因的目录留待核对。2012 年[苏门答腊](https://nctr.pmel.noaa.gov/sumatra20120411/)文件时间段覆盖两次大震，关联到报告采用的第一场主震，归因时须分窗。
- 清单使用每份数据文件的第 2 至 7 列日历时间。比较时请使用原始秒级时间，勿将第一列当作跨文件统一的起算点。按[资料说明](https://www.ncei.noaa.gov/products/natural-hazards/tsunamis-earthquakes-volcanoes/tsunamis/recent-significant-events/kamchatka-jul-2025-tsunami-dart-summary)，第 8 至 10 列是观测、拟合潮汐与残差，单位为米。残差中还可能包含漂移、气象及仪器信号。本站只统计数据行、含缺测标记的行和重复时刻，不从序列推算海啸振幅或到时。
- 不同时间窗即使重叠也保留原始文件。同一站在一场地震中只计一次。下载的 CSV 包含站号、起止时刻、缺测和重复标记数及 NOAA 原始链接。站点、文件和专题都不计为论文。深度更新核对 PMEL 目录及新增专题页，并轮查 NCEI 已确认的目录。来源异常时保留上次成功记录。复核程序见 [sea_level.py](../tools/sea_level.py)。

### 形变资料与反演模型

[日本国土地理院研究开放数据](https://research-opendata.gsi.go.jp/opendata.html)按发布编号匹配。震例关联使用经过核对的 USGS 标识和 UTC 日期，兼顾当地日期跨日的情况。保留资料说明、原站使用条件、文件入口和已核实的数据 DOI。GNSS 坐标、雷达视线向形变、几何方向、反演滑动、数值破裂模拟分别标注。没有独立数据 DOI 的附件随震例提供，避免增加论文数。

[NASA JPL 的 ARIA 响应档案](https://aria-share.jpl.nasa.gov/)收录 GPS 序列、形变图、干涉产品、辅助量与说明。文件大小取自官方目录，文件名标注了单位时才提示单位。屏蔽损失、植被和洪水产品，另行展示的 COSEIS 文件也不重复计数。时间窗跨越双震时保留同组文件和两场震例的链接。Ridgecrest 的 SRL-Data_Mine 版本与应急初版分开标明。文件数包含辅助量，说明文档另计，均不作为论文数。

常规和深度更新逐次复查两个机构的总目录，按队列重查下载页或文件清单。新 ARIA 档案只在所含 COSEIS 文件能唯一对应已知主震、UTC 日期也相符时自动关联。其余新资料可在来源页看到待核对入口，核实后写入 [geodetic-sources.json](../config/geodetic-sources.json)。目录截断、文件数异常下降、来源超时或标识改变时保留上次通过核验的内容。站内检索可使用 GSI、ARIA 或研究方向下的 NISAR 文件筛选。

## 学科范围

震例页只收录研究对象符合地学范围且能关联到具体地震的论文。文献库另设「专题研究」，用于检索尚无确定震例的实验、方法和区域研究。只在补充材料、题名、公开摘要或其他可复核证据能确定震例后才计入该震例，按 DOI 和版本组去重。

重点期刊按印刷与电子 ISSN 检索。对 GRL、EPSL、PNAS 可在仓库根目录执行 `python tools/audit_serials.py --through 2026 --publish` 重建[年度核对表](../config/journal-audit.json)。逐年比对 Crossref 返回总数和不同 DOI 数。游标重复时再按登记时间或分月取记录，年度不一致就保留先前的核对表。该表统计全学科原始题录，不能代表地震论文召回率。新登记与后续修订分开记录时间，上次失败的时间段会回查。[OpenAIRE Graph v4](https://graph.openaire.eu/docs/access/quickstart/) 按批取回研究成果记录。只为 DOI 唯一且原题匹配的版本补充摘要，原始摘要不进入公开库。

只在地理位置、日期等证据能指向一个震例时才建立关联。没有具体震例的论文也可以按研究内容检索。例如题名中既出现地壳或俯冲板片，又给出地震成像、剪切波分裂等方法，或者摘要同时给出大地测量手段和形变结果。由摘要判定时只保存证据类别和中文导读等整理内容。地核波速约束、实验室黏滑、冰震波形等研究可进入专题检索，不据此新建构造地震。改题、修订或撤稿时重新核对。

### 空题名与跨学科同名术语

如果 DOI 注册记录缺题名，先比对原刊 DOI、刊名和出版年。已核对的来源保存在 [题名回查表](../config/catalogue-recoveries.json)。表里有书评和目录，找回题名不等于收录为研究论文。现场调查类短文另存[原刊核验记录](../config/field-reports.json)，标出页码、图号和实测量。只有 DOI、题名、日期、期刊均相符的原刊证据能补足范围判断。修订或撤回单独检查。

反投影用于地震破裂成像，也用于合成孔径雷达或声呐成像。只有遥感图像聚焦、图像融合或超分辨率信息的论文不按地震反投影收录。标题把反投影与地震波、震源或断层破裂联系起来时，保留后续核验。

### 怎样读逐刊核对表

打开[逐刊核对](https://fueryang0624.github.io/QuakeAtlas/?tab=about#coverage)，可以按刊名、常用缩写和 ISSN 查单刊，也能筛出仍有年份待核、索引没有返回记录或存在缺题名的期刊。点「站内」的篇数可查看通过学科筛选的论文，包括只研究方法、尚未对应单次地震的成果。

- Crossref 一栏只列出按该刊全部监测 ISSN 查过、各组总数与去重 DOI 数相符的年份。OpenAlex 以独立来源编号、ISSN、发表年份及作品编号核对，两列可能指向相同论文，请勿相加。期号、上线日、登记日可能跨年，年间差额需要核对原件。
- 目录核对只回答对应索引的返回页是否完整。零条也可能源于未登记、数据库覆盖不足或无 DOI。刊名未能明确落到具体分刊时保留未分配数。缺失题名可在其他索引用同一 DOI 或出版商永久页面补核，[查证链接](../config/catalogue-recoveries.json)与待核 DOI 分开列出。
- [《地震地质》](https://www.dzdz.ac.cn/CN/0253-4967/current.shtml)和[《地震》](https://dizhen.ief.ac.cn/CN/1000-3274/current.shtml)以同一文章标识、年份、期号和起页配对中英文原题。缺 DOI 时可用原刊编号。[2014 年第 1 期](https://www.dzdz.ac.cn/CN/volumn/volumn_1284.shtml)与[第 2 期](https://www.dzdz.ac.cn/CN/volumn/volumn_1285.shtml)重复使用 DOI，另在[2016 年第 4 期](https://www.dzdz.ac.cn/CN/volumn/volumn_1295.shtml)、[2021 年第 1 期](https://www.dzdz.ac.cn/CN/volumn/volumn_1320.shtml)发现不同题名同号。这些记录改用各自的原文页。旧收藏依[更正表](../config/work-redirects.json)跳转。英文题名去重仅使用原刊提供的对照题名、刊名和年份，模型译题不参与。
- [Journal of Geodesy and Geoinformation Science](https://www.sciopen.com/journal/join_journal/archive?journalId=1696361263807488001&issn=2096-5990) 在 SciOpen 的刊号为 2096-5990。逐期读取论文链接、出版日期和作者。详情页的 DOI、刊名、刊号、原题及日期与目录一致时才采用公开摘要。每次查最新一期，深查时轮换另一卷期，含历史清单中已离开当前页面的期次。
- 中国科协科技期刊平台的[大地测量与地球动力学](https://castjournals.cast.org.cn/joweb/ddcl/CN/allvolumes)、[测绘学报](https://castjournals.cast.org.cn/joweb/chxb/CN/allvolumes)和[地球物理学进展](https://castjournals.cast.org.cn/joweb/dqwlxjz/CN/allvolumes)按各自刊名、DOI 格式与文章地址识别。《大地测量与地球动力学》的 DOI 年份可早于刊期，出版年取自卷期。该刊的“当期”页可能滞后，每轮同时查过刊表的最新一期。另两刊在深查时复核过刊表。三刊均在深查时轮换旧期。出版年只有年精度时不补造月日。
- [四刊原刊回执](../config/publisher-issues.json)以列明的卷期为限，可用 `python tools/publisher_issues.py` 重新检查。每期的 SHA-256 对应去重后按字典序排列、以换行符相连的小写 DOI。只有原刊列表与解析编号个数一致、各期互不重复，才纳入回执。回执计数包括非地震论文，不能与年度索引相加。研究综述按内容筛选，书评和审稿意见仍排除。
- [《地震研究》](https://dzyj.paperopen.com/)使用原刊当期及过刊目录。以原刊显示的出版日期为准，卷期年份可晚于实际出版日期。每次查最新一期，深查再轮换一期历史目录。原刊同一 DOI 指向多篇文章时保留各自的文章编号。2022 年第 2、4 期出现两组此类冲突。另查中国科协平台的[《地球物理学进展》](https://castjournals.cast.org.cn/joweb/dqwlxjz/CN/current)和[《测绘学报》](https://castjournals.cast.org.cn/joweb/chxb/CN/current)最新目录。校验刊名、链接路径、DOI 和期号，仅将标题与公开摘要用于学科和震例判断。
- [观测与方法筛选](../tools/observables.py)也检查 GNSS 与 InSAR 速度场和应变率、断层加载、DAS 与台阵波形。含冰川名称的论文可凭海啸的产生、传播或观测入库，保留实际成因。若讨论海啸导致冰架崩解，不能反过来将冰架判为海啸源。
- 对题名只标研究区域或介质的论文，另检查原始摘要中的方法证据。例如[地幔过渡带成分反演](https://pubmed.ncbi.nlm.nih.gov/36409910/)须同时命中震相与走时观测，[俯冲带剪切生热](https://pmc.ncbi.nlm.nih.gov/articles/PMC6243260/)核对热流与摩擦，[高压波速实验](https://pubmed.ncbi.nlm.nih.gov/41348731/)区分实验室测量和对板片的推断。只保留线索类型，没有独立事件依据时不用于震例计数。
- 多震例的实测数据和背景对照分开标明。例如[高频 GPS](https://link.springer.com/article/10.1007/s10291-018-0785-z)同时使用芦山和日本东北地震记录，[应变率场](https://link.springer.com/article/10.1186/s40623-021-01474-5)将应变分布与日本东北地震后的沉降区作空间对照。关联包括此类有明确证据的对照，不表示每篇都做过该地震的震源反演。
- 震相拾取、接收函数、剪切波分裂、高频 GNSS、地壳形变等方法可独立命中专题。少数跨学科论文有[逐篇证据](../config/subject-evidence.json)。原题、刊名、年份或版本改变即失效，绝不由这条证据单独生成震例关联。文献中的数值试验和假设情景不能当作观测量。

[原刊分期表](../config/dzyj-issues.json)可用 `python tools/dzyj.py` 重建。[年度分刊表](../config/catalogue-audit.json)是历史核对快照，与云端持续运行的增量检索独立。全量复查按下列方式分批运行，避免并发向同一服务发起大规模请求。空白、超时和不完整年份不记作已核对。

```bash
# 每次选一个组，组名见 config/catalogue-groups.json，另有 grl、epsl、pnas
python tools/catalogue_audit.py --fetch seis --through 2026
# OpenAlex 各组分别核对。另有 pnas、regional、extra 组
python tools/catalogue_audit.py --oa-fetch core --secondary .cache/oa-core --through 2026
python tools/catalogue_audit.py --oa-fetch extra --extra .cache/oa-extra --through 2026
# 只在准备好需要的历史回执后重建快照。另行存放的三刊 Crossref 回执可用 --core 指定
python tools/catalogue_audit.py --through 2026 --secondary .cache/oa-core --pnas .cache/oa-pnas --regional .cache/oa-regional --extra .cache/oa-extra --publish
```

历史核对按 [OpenAlex 分页约定](https://help.openalex.org/api/paging/)每页 100 条。组内超过 10,000 条时先拆刊，复核原年度总数、独立编号、年份、ISSN 与完整性后才写入回执。历史核对覆盖的年份只代表成功枚举到该期刊当年可访问的题录，不能保证所有论文均有完整摘要、主题判定或震例关联。

#### 形变资料与反演模型

[日本国土地理院研究开放数据](https://research-opendata.gsi.go.jp/opendata.html)按发布编号匹配。震例关联使用经过核对的 USGS 标识和 UTC 日期，兼顾当地日期跨日的情况。保留资料说明、原站使用条件、文件入口和已核实的数据 DOI。GNSS 坐标、雷达视线向形变、几何方向、反演滑动、数值破裂模拟分别标注。没有独立数据 DOI 的附件随震例提供，避免增加论文数。

[NASA JPL 的 ARIA 响应档案](https://aria-share.jpl.nasa.gov/)收录 GPS 序列、形变图、干涉产品、辅助量与说明。文件大小取自官方目录，文件名标注了单位时才提示单位。屏蔽损失、植被和洪水产品，另行展示的 COSEIS 文件也不重复计数。时间窗跨越双震时保留同组文件和两场震例的链接。Ridgecrest 的 SRL-Data_Mine 版本与应急初版分开标明。文件数包含辅助量，说明文档另计，均不作为论文数。

常规和深度更新逐次复查两个机构的总目录，按队列重查下载页或文件清单。新 ARIA 档案只在所含 COSEIS 文件能唯一对应已知主震、UTC 日期也相符时自动关联。其余新资料可在来源页看到待核对入口，核实后写入 [geodetic-sources.json](../config/geodetic-sources.json)。目录截断、文件数异常下降、来源超时或标识改变时保留上次通过核验的内容。站内检索可使用 GSI、ARIA 或研究方向下的 NISAR 文件筛选。

## 学科范围与证据

先依据原题、来源期刊及从题名和公开摘要提取的专业术语[筛查研究对象](../tools/scope_filter.py)，再核对震例。自动生成的译名与导读不参与判断。综合期刊、预印本和数据集也可进入文库。仅写有地名、震级或 “earthquake” 不能单独作为学科依据。

- 对未写震名的接收函数、面波和体波层析成像、海底地震仪、微震噪声和 GNSS 速度场等研究，单独按观测方法、研究对象和地球物理背景筛查。例行排除医疗传感、油气勘探和工程结构监测等同名技术。单靠研究方法不能把论文挂到某次地震。
- 优先保留震源、破裂与滑动、波形、地震定位、强震动、大地测量、地质构造、海啸传播及反演，以及滑坡、液化、场地响应等物理过程。以医院为台站的地震动记录和以宏观烈度为目标的问卷调查可以收录。
- 以患者健康、心理创伤、救援组织、教育、社会治理、保险或经济损失为对象的论文不进入文库。只用地震动或海啸淹没深度计算建筑、铁路受损概率，或只用 GIS 估计人口暴露，缺少地学观测或物理模拟成果的研究也暂缓收录。
- 版本归并前逐条核查，补查 DOI、预印本、小震发现和跨库线索沿用此范围。只有范围明确的结果进入网页、周报、RSS 和导读队列。证据不足的部分 DOI 可留在内部补查队列。范围调整与撤稿分别处理，历史版本仍可核对。
- 判别时先看研究对象。手机 GPS 记录的居民出行、震后室内氡暴露、微生物群落和房屋加固都不属于本库范围。即使刊在水文或地质期刊，也要经过同一轮筛查。用公众相片估算地震烈度、用视频约束海啸源、在跨学科期刊发表的雷达同震位移研究可保留。
- 题名证据不足时，原始摘要须提供至少两类独立地学线索，例如断层几何和 GNSS 观测。只保存线索类别，临床、社会影响和纯结构损伤研究不能通过这条补充路径。摘要不能替代震例的时间与地点依据。
- 海啸名称也会出现在疾病、疏散、房屋和生态研究中。综合来源的题名如果只有海啸名称，需再核实波源、传播、测站、爬高、沉积等证据。海啸模拟和地震目录分析可以同时使用疏散记录，单独研究疏散行为则不收录。
- 判断遥感研究时，先看作者实际估计了什么。用雷达影像划分建筑受损等级、只研究工程构件性能或人口脆弱性时，单有 SAR、GNSS 或地震名称不足以进入文库。真正反演地面位移、震源、地震动或海啸源的跨学科工作仍可收录。举例来说，伊朗双震的 [DInSAR 形变研究](https://doi.org/10.4095/296205)可查，按街区进行的[建筑损毁分类](https://doi.org/10.1109/IGARSS.2017.8127264)留在主库之外。
- 征稿、会讯及专刊前言不计作研究论文。方法标签反映原题或摘要中的线索。原文明确说明缺少数据、未使用某方法或数据包不含波形时，相关短语不触发该标签。例如未提供本地强震记录的论文，若还分析了区域台站波列，仍可归入波形研究。标签不保证原始数据可下载。
- 结合上下文判断容易混淆的词。例如 families of dynamic models 指一组动力学模型，学校可以是液化调查地点。只说研究区曾受地震影响，缺少主震日期、震级或震序依据时，暂不归入具体震例。摘要仅以“曾引发海啸”描述历史地震时，不能单凭该描述添加海啸标签。
- 复核包括所有期刊、会议及相关版本。上游只返回截短信息时，可沿用同一版次、同一题名的有效记录。题名或版次改变时重新检查，跨出学科范围的条目不计作出版商撤稿。短时间内出现大批异常时暂停发布以便核对。
- 题名发生实质变化时，原有摘要、观测方法和震例关系须重查。如果原先只有题名中的地点作为依据，而后来补到的摘要明确指向另一年的主震，则重新匹配或暂缓收录。卫星成像日期、考察日期等不能单独推翻已有归属。历史地震、假设情景和区域统计不能仅凭地点归入现代事件。多震研究按原文中的观测对象关联，例如[鄂霍次克海深震反演](https://doi.org/10.1093/gji/ggv352)对应 2012 年和 2013 年两次地震。已人工核实的归属和排除依据可分别查阅[关联表](../config/associations.json)和[排除表](../config/exclude.json)。
- 规则可能漏掉题名简略或跨学科的相关成果。[提交 DOI 及地学证据](https://github.com/FuerYang0624/QuakeAtlas/issues/new?template=paper.yml)可以请求复核。

## 论文与预印本

震例页的「跨库核查」提供按发震时刻检索的外链，参考 International Seismological Centre (2026), [On-line Event Bibliography](https://doi.org/10.31905/EJ3B5LV6)。同一时段可能有多场地震，请同时检查震中位置及震级。另有可复制的中英文地名查询。两者仅在读者主动打开时访问，检索返回数不计入本库。

元数据来源包括 [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)、[OpenAlex](https://developers.openalex.org/)、[DataCite](https://support.datacite.org/docs/api)、[EarthArXiv](https://eartharxiv.org/) 的[原站新稿](https://eartharxiv.org/rss/preprints/)与 DOI 登记、[arXiv](https://info.arxiv.org/help/api/index.html) 检索与 [physics.geo-ph 逐日公告](https://rss.arxiv.org/atom/physics.geo-ph)、[内陆地震](https://nldz.magtechjournal.com/CN/current)、[地震地质](https://www.dzdz.ac.cn/)、[地震](https://dizhen.ief.ac.cn/)、[武汉大学学报（信息科学版）](https://ch.whu.edu.cn/)和[中国地震局地震预测研究所](https://www.ief.ac.cn/kydts/index.html)公开目录与简报。每条文献保留上游标识和可用的公开入口。部分 Crossref 条目将机构地址写在作者列表中。存在个人署名且机构地址特征明确时，单独展示疑似机构行，作者检索和引文导出使用其余署名。集体作者和单独机构署名按原表保留。

[DataCite 历年核对表](../config/deposit-audit.json)按发表年份逐页检索，用同一个 UTC 登记截止时间锁定范围。每页同时检查请求、数量、游标、DOI 和年份，跨年份再次查重。结果可用 `python tools/deposits.py --through 2026 --cutoff 2026-12-30T06:00:00Z` 复查。加 `--publish` 后，只有连续年份均完成才写入核对表。DOI 指纹按每年小写 DOI 升序、一行一个并保留末尾换行计算 SHA-256。上游会更正和撤回记录，晚些复查时同一个截止时间的结果也可能发生变化。候选数包含多个版本和范围外的结果，筛选与合并后的站内资料另计。

[DataCite](https://support.datacite.org/docs/queries) 日常更新分两轮核对。每轮固定时间上界并用[游标翻页](https://support.datacite.org/docs/pagination)，游标缺失或循环时暂停，记录数和去重后的 DOI 数不符时复查缺页，仍不一致则保留上次成功时间，下一轮回查。收到限流信号时停止该通道。先按登记日期查数据集、预印本、会议论文和报告，随后按题名、主题词和说明补查观测、模型、代码与工作流。后者每轮复查最近三天的登记，深查另核对修订。按 DOI 去重，单独检查返回总数、时间边界与页面完整性。一轮失败时保留其他来源已经核实的结果，缺页不计为成功。

专题资料先核对 DOI 前缀与资料库署名，再检查研究对象、资料类型与作者。对普通文本、代码和工作流还要从源说明确认存在可复用的文件或输入输出。例如[缅甸地震的动力破裂模型](https://doi.org/10.5281/zenodo.17443089)登记为 Text，但同时提供模型配置、初始应力和计算结果。详情保留原始登记类型。资料入口覆盖 Zenodo、PANGAEA、GFZ Data Services、USGS、EarthScope、OpenTopography、NOAA、figshare 等。开放存档不代表经过同行评议，代码、反演结果和观测资料均不计入期刊论文。单台站、系列总集和独立模型可以各有 DOI，同一份资料的不同版本合并展示。暂时不能核到具体震例的资料保留为专题。REGNOM 坐标时间序列提及 2010 年地震是为了说明建站背景，不以此确认单震归属。

[缅甸区域震源机制研究](https://doi.org/10.1785/0120220195)可按原始编号联查 [86 份 gCAP 补充图](https://doi.org/10.21979/N9/VM0ORM)和 77 份同题、独立登记的波形资料。DR-NTU 确认的 5,495 个文件包含不同分量。查看[对应表](../config/myanmar-gcap.tsv)或[下载含 DOI 和原站文件链接的 CSV](https://fueryang0624.github.io/QuakeAtlas/collections/myanmar-gcap.csv)。编号 1 至 8 和 10 只核到图件，#85 与 #86 的作者标签是 2022 年，另保留论文题名的 2016–2021。时间标签不自行换算时区。

[复核工具](../tools/myanmar.py)按资料库题名、署名、编号和波形 DOI 匹配，每个编号还检查对应的公开文件数量、许可、版本状态和补充图文件 ID。可在新缓存目录执行 `python tools/myanmar.py --cache .cache/ntu-verify`。这是一组按论文版本整理的固定索引，同题波形可逐 DOI 查找，不作为修订版显示。资料和图件仍由 DR-NTU 提供，使用时请遵守原站 CC BY-NC 4.0 许可。

[Shu 与 Xu 的 GEONET 资料集](https://doi.pangaea.de/10.1594/PANGAEA.914110)包含 1,221 站的 1 Hz PPP 位移序列。日本东北震例页可查四位站号、站点 DOI 和整套下载。坐标表依据各站 DataCite 题录的 IsPartOf、题名与台站号复核，由 [geonet.py](../tools/geonet.py) 从含 geoLocations 的分页元数据生成。原始点位用 point，只有极小范围框的 148 站用几何中心并注明 box-center，统一舍入至小数点后六位。站号表用于定位资料，不提供测站基准坐标。原资料遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，坐标表附源 DOI。

原有题名检索除地震、海啸与破裂关键词，还查 InSAR、NISAR、震源和余震等题名。只有地点和年份的干涉图或偏移量产品先做待核线索，不发订阅。影像获取日和发震日须分开判断。以[巴青数据](https://doi.org/10.5281/zenodo.25743163)为例，L060A 文件名中的 20260929 和 20261023 跨过 10 月 22 日主震，N091D 的 20261018 和 20261030 还跨过 25 日较强余震。归到主震资料不代表每份位移都能单独解释为主震形变。版本 DOI 和总记录 DOI 只计一项。

EarthArXiv 每轮读取原站新稿，每日加查地球物理与地震学、构造、海洋学、遥感四个主题的[更新索引](https://eartharxiv.org/sitemap.xml)，回看至少六天。先取题录和版本号，再按震例匹配。每轮最多核对 18 份详情，优先查新稿，同时为积压与重试条目留位。到达时间预算或遇到限流时保留未读编号与原日期。原站明确指向正式发表版本时才提取该链接。相同 DOI 的版本更新沿用最早可核实的投稿日期，修订时间单列。原站与 DOI 登记互相补充，受收录延迟、分类和元数据完整度影响。

[EGUsphere](https://egusphere.copernicus.org/) 与四刊 [Solid Earth](https://se.copernicus.org/)、[Natural Hazards and Earth System Sciences](https://nhess.copernicus.org/)、[Earth System Science Data](https://essd.copernicus.org/) 和 [Ocean Science](https://os.copernicus.org/) 每轮检查近期列表。短介绍用于筛选线索，导读以题录页摘要为据。核对出版者、期刊、文章地址和 DOI，区分公开讨论的预印本和正式文章。外部预印本在此开展讨论时，采用原预印本 DOI。若原始公开日期不详，使用首次发现日期，暂不列入按发表日期计算的周报。

中文补充来源包括[中国地震局地球物理研究所](https://www.cea-igp.ac.cn/kydt/index.html)、[地球物理勘探中心](https://www.gec.ac.cn/index/list-7.html)、[中国地震局工程力学研究所](https://www.iem.ac.cn/zxgl/zhxw)、[地震预测研究所](https://www.ief.ac.cn/kydts/index.html)和[地球物理震源学术信息分享](https://pku-geophysics-source.group/)的公开简报。另以 OpenAlex 期刊标识查询地球物理学报、地震学报、地震地质、地震、国际地震动态、大地测量与地球动力学、武汉大学学报（信息科学版）和地球科学的书目。未返回 DOI 的期刊索引记录保留 OpenAlex 标识和索引链接。对[《中国地震》](https://zgdz.ijournals.cn/)校验官网文章编号和题名，保留在线发表日期与期刊提供的英文标题。没有 DOI 时直接链接期刊页面。对《地震》《内陆地震》和《地震地质》尝试核对期刊的 DOI、出版日期、中英文题名与公开摘要。在有多个完整日期时取较早的可验证日期，并区分上线与出版。目录覆盖取决于各期刊向数据库提交的记录。少数来源只在页面标出地震发生时间，不能据此判断文章何时发表。

地球物理研究所和物探中心分别检查科技支撑简报与震后科考成果，排除只有考察行程和会议的消息。同一次地震的连续简报分期列出。地球所简报写明北京时间、经纬度与震级时，用三个条件复核唯一的震例，处理同日同震级和跨时区日期差。工程力学研究所的「综合信息」中，仅纳入有震例依据的强震动记录、震源、波场和模拟等技术材料。它们归为机构简报，保留发布日期和原页链接，和期刊论文、预印本分开统计。

对 [EGU 年会摘要](https://meetingorganizer.copernicus.org/EGU26/)单独识别会议编号。即使由预印本平台登记，也按会议资料统计。Copernicus 历史讨论稿另按预印本收录。会议、观测资料和技术简报不计入周报中的期刊论文与预印本数。

还按刊检索 [21 种地球物理与综合期刊](../tools/supplement.py)，包括 BSSA、SRL、Seismica、EPS、JGR Solid Earth 和 GJI。另按 OpenAlex 的[地震与构造](https://openalex.org/topics/T10110)和[地震与海啸效应](https://openalex.org/topics/T14146)主题检索近 18 天的论文与预印本，每次至多取 4 页。这样也有机会找到只在摘要中提及震例的论文。主题命中只用于扩展候选范围，仍须核对具体震例。若候选缺少摘要，按 DOI 分批补查。

1. 首轮回溯以年度关键词、预印本登记前缀、震例名称和中文期刊目录建立候选库。定期检查依据新登记、更新或公开日期拉取重叠窗口，另按震例轮换查漏。跨源的实际截止时间不同，查询上限和上游异常显示在检查记录中。
2. 题名、地名和可得摘要经 Unicode 归一化。对中英文震例别名、序列名及地名尝试匹配，检查发震年份、日期与震级。宽泛地区需要更多证据。匹配不确定时可能漏收。双震与跨震例比较可同时挂接多场事件。详情显示关联依据。
   - 日文题名中的明治、大正、昭和、平成和令和年号换算为公历后再匹配。区域地震样本、海沟地震统计和气象海啸需要单独的事件依据。例如[千岛–堪察加的 DAS 实验](https://journals.rcsi.science/0032-8162/article/view/437233)观测于 2024 年，不挂在 2025 年主震下。[弗洛勒斯震源研究](https://doi.org/10.12962/joe.v5i1.5021)的摘要明确给出 2015 年 2 月 27 日，按这个日期确定震例。
   - 缺少年份、日期与震级时，必须能在题名中识别出具体震名。易与 2004 年海啸混淆的亚齐不能据地名归入 2012 年东印度洋双震。在中小震所在地区发表的其他文章需重新判断。少量有 DOI 的相关论文会留在「跨库核查 → 待核线索」，只作复核入口。线索不出现在研究统计、全文库检索、RSS 和周报中。每轮在原有 OpenAlex 批量查询中留出最多 20 个位置，优先查从未复核或最久未查的 DOI。成功请求才更新核查时间。补齐摘要、题名或修订资料并通过同一匹配规则后，线索进入正式记录。已匹配或撤回的记录从待核列表移除。
3. DOI 归一化后合并元数据，按显式版本链、已知预印本后缀、足够长的相同标题与第一作者线索等建立版本组。改题的预印本只有在震例、第一作者、作者群和题名相符、摘要词组重合度较高且候选正式版本唯一时才可推定关联。对不同平台重复发布、改题或中间名写法不同的预印本，另检查足够长的摘要是否一致，且作者名单、震例、题名和候选数量均须通过校验。为跨轮次比对，部分预印本只存规范化摘要的 SHA-256 校验值。不会只凭摘要相同合并记录，期刊的编者按可能同时介绍多篇文章。推定关系在详情中标明，可用 DOI 逐一检查。数据集独立保留。正式期刊版本优先，原始版本链接仍可查看。另一种情况是长题名完全一致、正式版本唯一、震例重合、发表年份相差至多四年，并且完整的多作者名单吻合。这时允许部分姓名省略中间名或调整署名顺序。某篇论文只通过其他版本关联到震例时，原始关联失效后要重新核对整组，避免版本互相引用成为唯一依据。无 DOI 的部分机构简报使用本地稳定标识。未完备的作者与版本信息会造成漏合或误合。
4. 题名和可得摘要按 [topics.json](../config/topics.json) 加多个主题标签。命中方法词只代表研究主题线索，不能直接证明作者用了这种观测。导读使用 [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B-GGUF) 辅助处理题名和公开摘要，检查语言、格式与数值来源。另查题名与导读震级的一致性，多震级混在一起且难以区分时，暂时不给出含震级的自动导读。规则不能保证量纲、事件归属和科学理解都正确。部分重点资料另据发布页整理。只掌握标题时不生成方法或结论。阅读前请分清观测、反演、正演和推断，引用时核对原文。
5. 「新近发表」限于有发表或上线日期的论文及预印本，并优先呈现震源、海啸、大地测量、地震波和余震等方向。RSS 按入库或出现新版本的时间排序，最多显示最近 50 条。补录历史论文可能出现在 RSS 中，原始发表日期单列。`recent.xml` 和 `sources.xml` 则严格取近 30 天有完整公开日期的论文与独立预印本，以最近一次云端核查的北京时间为日期基准。前者覆盖全部方向，后者关注震源、破裂、余震、地震波、形变与海啸。两种订阅均最多 50 条，网站可检索更早的条目。

没有覆盖所有付费中文库、订阅全文、未登记的预印本或全部中小地震。无匹配仅表示当前公开数据和规则尚未确认归属。本站不接收用户的数据库访问密钥。原文的版权与使用条件由各发布方确定。

[arXiv 公告](https://info.arxiv.org/help/atom_specifications.html)和跨学科 API 搜索分别检测。两路按相同 arXiv 编号归并，以较高版本为准。更新公告中的日期仅表示修订被公布，缺少首发时间时标作发现日期。版本变化进入按收录排序的列表，不重置已经核实的首发日期。

[地震工程学报](https://cjournal.hep.com.cn/1000-0844/CN/current)和[世界地震工程](https://cjournal.hep.com.cn/1007-6069/CN/current)按当期目录检查。逐篇核对刊名、题名和 DOI，优先采用已到达的网络上线日期，不用稿号推断发表年份。同一个站点的两刊按顺序访问，遇到限流则留到下轮。回溯只访问公开目录和题录，不发布原文或完整摘要。

OpenAlex 的全库关键词、地球物理期刊、国内期刊与地震海啸专题共用访问额度。收到限流响应后，本轮停止请求该来源，未轮到的项目保留原尝试和成功时间。下轮从后一个项目开始，防止排在末尾的专题始终查不到。

### USGS 地学出版物

[USGS Publications Warehouse](https://pubs.usgs.gov/documentation/web_service_documentation) 用于查找美国地质调查局参与的论文、开放文件报告及配套图件，与提供发震时间和位置的地震目录分开。每轮分别查询最近公开、最近修改的条目，重叠回看至少四天，按 DOI 合并。只用出版日期或可核对的出版年份排序，元数据修改时间不当作发表日期。报告、底图单列在研究简报里，专著章节、整本文集不计入期刊论文。入库前仍需核对研究震例。

如需复现历史回查，可在本地运行 `python tools/usgs_works.py --history`。该命令按 earthquake、tsunami、aftershock、coseismic 查找 2010 年以来的候选元数据，仅写入本地缓存。公开快照只保留引文、来源链接、索引词和整理后的导读。摘要用于判断相关性，作者联系字段不参与处理。

补查时可另运行 `python tools/warehouse_archive.py --through 2026`，用 `--offline` 复验缓存。程序核对 33 组英文题名词，earthquake 和 seismic 分年查，按 USGS 编号去重并核对每页记录数。要写入[汇总回执](../config/warehouse-audit.json)时加 `--publish`。回执统计检索命中，包含未入库的记录，不能用于推算某次地震的论文总数。

### 预印本与报告的检索

- [按预印本平台筛选](https://fueryang0624.github.io/QuakeAtlas/?tab=library&kind=preprint)或[按报告机构筛选](https://fueryang0624.github.io/QuakeAtlas/?tab=library&kind=report)。没有明确震例的记录也可进入专题库。先核对平台、DOI、作者和摘要可用性，再检查原始题名、学科与研究对象。USGS 报告还要匹配出版库入口与报告系列。专题记录不用于推断发震时间。
- 预印本平台包括 EarthArXiv、ESS Open Archive、EGUsphere、Copernicus Discussions、Research Square 和 arXiv。深度检查会轮流向 Crossref 补查已登记的版本 DOI，每次最多 12 个。请求失败时保留之前的位置。未能核实对应论文时，仍可从预印本查看来源列出的 DOI。
- 同一研究有正式发表版本时，默认列在期刊论文下面，详情页保留已核实的题名、日期与 DOI。暂时未能归并的不同题名可能重复出现。对[格思里](https://doi.org/10.1029/2021JB023564)、[伊斯基亚](https://doi.org/10.1109/TGRS.2021.3111400)和[门通](https://doi.org/10.1785/0120230142)的版本关系，核对了作者顺序、震例、资料与主要结果，页面保留推定标记。引用前仍应查看正式文本。
- [独立预印本订阅](https://fueryang0624.github.io/QuakeAtlas/all-preprints.xml)及[研究报告订阅](https://fueryang0624.github.io/QuakeAtlas/reports.xml)各列出最近入库或有版本变化的 50 项，包含专题。原有 `preprints.xml` 仍限震例。历史补录的收录时间与论文发表时间分开显示。

### 双语导读校验

译题仅依据原题。导读同时参照原题和可用摘要。生成后核对原文中出现的具体日期、震级标度、观测仪器与研究方法，并筛查明确的断层运动方向矛盾和同数值的距离、速度单位错配。遇到生成中断时可保留已通过的完整译题，舍弃未完成的导读。上游缺摘要时不以题名推演结论。这些规则无法核实所有地名、数值对应、推断或因果关系，引用参数仍须核对论文原文。

双震原题把标度写在一组数值之前时，依次核对组内的标度、数值和顺序。例如 `Mw 6.4, 6.2` 表示两次矩震级分别为 6.4 和 6.2 的地震。自动译题漏写标度时，只有原题中该数值对应唯一明确标度，才恢复标度。原题只写 M 或 magnitude 时不推定为 Mw。出版方提供的译题保留原文。经核对的[译题](../config/titles.json)和带原题及版本号的[双语导读](../config/readings.json)只在对应版本上复用。

### 机构震源档案

[法国 IPGP 的 GEOSCOPE 地震目录](https://geoscope.ipgp.fr/index.php/en/earthquake-data/catalogs-of-earthquakes)按年列出地震。2010–2013 年保留机构档案地址，2014 年起链接到事件页。按时间、位置和震级双向核对，遇到两条候选放弃自动匹配。2014 年起如果两边都有台网事件标识，还要求编号相同。机构页面可能含宽频带波形、震相到时及 SCARDEC 反演结果。目录入选不代表反演成功，也不修改震例主参数。日常更新检查本年，深查再核实上年和一个轮换的历史年份。

[Jia 等的 40 场深源地震研究](https://doi.org/10.1029/2025AV001701)与[子震源参数表](https://doi.org/10.5281/zenodo.15263621)按 `SubeventModels/subevent_source_parameters.txt` 中的 Event 块编号对应。第 22–40 组为 2010 年以来的 19 场，共 68 个子震源。用日期、首个子源的位置和深度以及该组矩震级，与目录交叉核对。2010 年 7 月 23 日的三场地震按三组分别归属。2015 年 11 月 24 日的两场地震矩震级相同，另核对位置和深度。模型参数来自反演，不能替代目录的发震时刻或定位。模型与论文分开计数。

台网附件从 GEOSCOPE 的震例页读取。自动震源参数图和两节面示意图作为 SCARDEC 模型资料列出。仅有反演图时不计为可下载的台网波形。只记录原页实际列出的 IPGP 文件，核对机构发震时刻、年、事件代码及路径。没有通过校验时保留目录入口，不按命名习惯拼接下载地址。常规更新优先检查新震例，同时轮换旧记录，每次至多 2 页，深查至多 6 页。上游连接失败时保留已经核实的清单。

- 旧版 SEED 压缩包和新版 miniSEED ZIP 含台网记录。台站清单可用于检查记录时段。历史 VHZ 与现代 LHZ 图是垂直分量记录图，不能与区域位置图混用。
- 到时表是理论值。SCARDEC 震源参数来自反演，P / PP 与 S / SS 波形图用于比较观测和模型合成。页面不提供原文件完整性或连续性的保证。
- 核对多震例数据时按原文的方法与数据表判读。例如[坎特伯雷液化案例](https://par.nsf.gov/servlets/purl/10281037)涉及 2010 年 9 月、2011 年 2 月和 2016 年 2 月三次地震，不能按题名的年段归到 2016 年 11 月。两版 DesignSafe 资料合并显示，仍可逐个 DOI 打开。地震仅用作背景示例时，资料保留在专题研究。

### 期刊目录补查

[OpenAlex](https://openalex.org/sources) 另查 16 个中文刊源和 Science of Tsunami Hazards。滚动核对近 85 天，仅在手动指定 `deep` 时按季度从 2010 年回看。每页最多 200 条，逐条检查刊源、日期、条目编号与返回总数。缺页、重复页或检索中途总数变动会阻止该窗口推进。地学和重点综合期刊另有 21 种，每轮查近 15 天。手动指定 `deep` 时从上个完整月份起向前轮换，每次一月，覆盖 2010 年以来的各月。若有缺页，保留月份供复查。此进度独立于中文期刊。

无 DOI 的补充题录须有可核验的来源和稳定的作品编号。中文刊源和 Science of Tsunami Hazards 链接 OpenAlex 作品页。对 BSSA、SRL，另核对出版方 GeoScienceWorld 的期刊路径、卷、期、起始页、记录号、英文标题和署名。仅在刊源与原文地址一致时接受，直接打开期刊页。例如 [StressTransfer 地震台网论文](https://publikationen.bibliothek.kit.edu/en/1000175375)另有作者机构记录。当索引缺少可用 DOI 时不猜测编号。对照刊名、题名、年份与署名合并重复版本，长题名在同年同刊仅有一个对应出版条目时可兼容中文姓名与拼音差异。论文只以某次地震作背景时，保留符合条件的专题条目，排除不可靠的震例关联。


[年度核验工具](../tools/audit_serials.py)把超过 12,400 条的期刊年分成 12 个月。每月按 DOI 唯一性检查，缺页时换排序方向，全年取并集再对照原始年计数。缺失的月份可续传，缓存与查询不一致时停止。只对已知创刊前的年份接受两次独立的零计数，例如 [Scientific Reports 于 2011 年 6 月创刊](https://www.nature.com/articles/s41598-021-92477-5)。目录核验是有时间边界的快照，增量检查独立运行。

[逐刊核对的 ISSN 清单](../config/journals.tsv)包括地震学、震源物理、大地测量、遥感、海洋、海啸及部分中英文区域期刊。PNAS、GRL 和 EPSL 分别使用纸本和电子刊号检索。PNAS 全名中的 Proceedings 不表示会议，PNAS Nexus 作为独立期刊。每轮向 Crossref 按 ISSN 分组请求最近登记的论文，不要求题名出现地震名称。深度检索也复查最近更新的元数据，补充上线日期、摘要与版本关系。新增专刊覆盖《Journal of Earthquake and Tsunami》、PEPI、JGR Earth Surface、海洋动力学、InSAR 与遥感观测等方向。刊名和印刷、电子 ISSN 按 OpenAlex 期刊记录和 Crossref 公开题录核对，自动检查号码重复和校验位。历史目录保留 260 种期刊与 4 组连续出版物。定时逐刊检查使用[90 种重点期刊](../config/monitor.tsv)的 154 个刊号，优先检查 GRL、EPSL 和 PNAS。三刊修订检查中断时，下次普通轮次也会从上一次成功检查的位置继续。清单以首个刊号和刊名与历史目录核对，兼顾电子刊号。清单外的成果仍可由震例、主题、预印本及机构来源发现。会议与简报使用同一核对流程并分开计数。ISPRS Archives 与 ISPRS Annals 归入会议资料，Eos（含历史刊名）和 Temblor 的科研报道归入研究简报。两种同名的 Geodesy and Cartography 和两种 Advances in Geosciences 根据刊号分开，缺刊号时采用可区分的 DOI 前缀。证据冲突时不指定版本。还覆盖 Geophysics、Journal of Geodetic Science、IEEE 遥感期刊、日本和韩国的地学期刊、印度与地中海区域地震研究及海洋资料。对勘探、土木类题录区分地震物理和工程用途，保留注采诱发地震与微震震源研究，对仅研究油气储层评价、楼房沉降、河流含沙量和会议讲话的记录单独过滤。2016 年 ISPRS 两种写法的 DOI 仅在同一系列、题名、非空作者列表和日期逐项相同时归并，保留两个入口。J-STAGE 缺少题名的记录按 DOI、期刊和日期核对，另用原图或出版方摘要核实观测方法与震例。仅能确定年份的记录保留年精度。普通期刊各组分别保存新登记与修订的进度，某一组被限流、漏页或超时就留在该时间段，下轮继续补查。期刊可能没有为个别文章注册 Crossref DOI，或尚未交付完整元数据。

另用 [Europe PMC](https://europepmc.org/RestfulWebService) 对同一份刊号清单分组补查，优先查核心刊，再覆盖其余刊号。只统计 Europe PMC 实际返回的候选，其学科覆盖与 Crossref 不同。核对正式刊号、DOI、出版类型及撤稿标记，剔除新闻、社论和更正。双刊号指向不同期刊时不采用。对仅能从摘要判断方向的研究，如实验断层摩擦、微震触发、板块边界应力，要求相互支持的物理线索。没有震例证据的论文仅进「专题研究」，不会写入震例或增加某次地震的篇数。另一条路径会按 ISC 卷、期、起始页定位《地球物理学报》存档，核对 DOI、期刊、出版年和英文题名后补入原刊的中英文题名。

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

[云端执行判断](../tools/cloud_plan.py)读取最新入库时间和线上版本。每小时第 11 分钟安排一次检查，第 47 分钟另有[补查](../.github/workflows/recovery.yml)。两个入口共用同一 [Actions 工作流](../.github/workflows/site.yml) 和互斥队列，检查上一次实际入库时间。距上次定时入库不足 45 分钟，或手动入库不足 25 分钟，且网站已反映同一轮数据时跳过。若入库成功但部署缺失，优先重建网站，无须重新请求书目库。首次检查、错过前一轮或没有近期数据时进行完整检索。上游仍可能延迟或错过调度，见 [GitHub 的调度说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)。页面的刷新记录只列出已写入数据的检索任务，跳过、失败、重发和单独的代码推送另见 Actions。

- 在补查工作流中手动选择 Run workflow 时，会实际查询上游。定时入口仍按数据时间判断，避免连续重复查询。查看来源状态和工作流中的触发类型可区分定时抓取、人工补查和仅发布网站。
- 定时查询由 GitHub Actions 运行。常规轮次滚动检查地震目录、书目与预印本，并按 DOI 补查缺失元数据。专题轮换包括已整理的重点震例和由新地震地名自动生成的查询。每天另外核查 NOAA、较早的出版记录和部分国内期刊历史分段。
- 先保存公开元数据，再用独立的限时步骤生成双语导读。每条通过格式、数字、术语和来源检查后才能写回。失败时保留题录。没有公开摘要、语言检查未通过或还在等待处理时，页面只显示能核实的部分。摘要原文、队列内容和未通过检验的个别输出不进入网站。模型不负责判断震例归属。
- 常规定时任务只为近 30 天有确切发表日期的期刊论文与预印本安排导读，优先处理新入库记录。没有合适的题录时跳过模型。历史补译只在手动指定 `deep` 时进行。曾有摘要的记录也可按 DOI 重新查询，单次合计不超过 80 个 DOI，共用原有查询预算。只返回标题时，仅尝试译题。三次连续未通过校验才暂停该条 30 天。网络中断不消耗校验次数，已完成的部分不会被覆盖。
- 每次发布先运行离线测试和链接、编号、版本、订阅等一致性检查。定时任务遇到部分源不可访问时保留已收录结果。[来源状态](https://fueryang0624.github.io/QuakeAtlas/?tab=about)显示源站返回情况，返回数也包括筛选前候选，不能按返回数计算论文数量。
- [对照阅读](../config/routes.json)由不同研究问题组织，入口指向确实归属该震例的题录。依据公开资料另行整理的说明存放在 [readings.json](../config/readings.json)。有争议的震源解释分别标明证据、观测量和结论范围。

## 手动补录与质量控制

- 可用 `python tools/extend_reserve.py --first 2010` 预览 USGS ComCat 5.0 至不足 5.5 级的历史候选，核对后加 `--write` 写入候选库。重复执行会排除已有机构编号和相近的目录解。日常更新由云端的滚动查询完成，无需每天重跑历史目录。
- 执行 `python tools/recheck.py` 可以按现行规则复核旧题名关联。默认只在缓存写入修改清单。核对后加 `--write` 可保存调整，来源明确的同一研究其他版本和人工核对记录会保留。研究所公开简报的历史补查可用 `python tools/fieldnotes.py igp --pages 3` 或 `python tools/fieldnotes.py gec --pages 3`，每轮增量检索会另查首页。
- 按研究主题补查历史元数据可用 `python tools/topics.py --first 2010 --last 2026 --limit 10`，每次从上轮完成的页之后继续，限流即停。历史主题补查限有摘要、DOI、以这两个主题为主要分类且不在上述 21 种期刊中的文章。关键词历史元数据补查可用 `python tools/backfill.py earthquake --start 2020 --end 2020 --step 3`。每个季度核对返回的不同 DOI 数与上游搜索总数。出现短页会继续向后取数。若结果未取完，使用更小的时间窗重试。临时题录只进本地缓存，`python tools/library.py --rebuild` 生成本机缓存范围内的候选清单，发布前需要与在用数据合并并审查差异。
- 先归并本轮震源目录，随后给近期震例安排额外的题名检索。以发震时刻起算，首轮和满 1、3、7、14、30、60、90 天分别进入补查队列。每轮最多增加 3 个查询，优先处理新震与关注清单，再处理其余到期项。普通轮查已命中相同目标时共享结果。晚到的震例从当前阶段开始，避免重复请求。到第 105 天结束这组加查，此后仍参与全库增量匹配及常规轮查。失败的请求不记成功，不推进该震例阶段。
- 震例页的「自动检索记录」区分全库最近检查与 Crossref 最近一次定向查询。时间只说明接口成功返回，不能据此断定已搜全。每次定向回查最多读取 120 条候选，中文地名、英文地名及拼音轮换，入库前还要重新核对具体地震。
- [dated.json](../config/dated.json) 按机构事件 ID 增补仅在题名明确写出发震日期时使用的地名。对比研究保留多个日期，目录同时考虑 UTC 和当地日期。对土耳其哈塔伊等同时是受灾地区和后续震中的地点，结合日期、震级与事件名区分主震序列研究与后续地震。无法细分的受灾区研究标明为序列关联。
- [watch.json](../config/watch.json) 指定重点震例额外回查词。每轮在新增元数据之外，按清单长度轮查 1 至 4 个重点词、国内外近期事件、3 个已有专题与部分自动生成的地点，去掉重复检索词。重点词不超过 48 项时，12 个成功轮次可遍历列表。其余正式震例按来源和地名滚动覆盖，个别检索可能因为限流、分页或缺少地点暂缓。
- [Run workflow](https://github.com/FuerYang0624/QuakeAtlas/actions/workflows/site.yml) 的 `track` 与 `place` 对应 `python tools/update.py --track QA-03387 --place Baqing`。可以先加 `--dry` 检查，不写入正式索引。若本库和候选目录均无该事件，仅凭事件 ID 向 [USGS](https://earthquake.usgs.gov/fdsnws/event/1/) 官方面向事件的接口取回震源参数。时刻、震级、地震类型或标识检查不通过时拒绝补录。输入的自定义地名只进入轮查清单，不给论文匹配增加证据。移除某一额外回查词，删除 [watch.json](../config/watch.json) 中对应的一行并保持合法 JSON 即可。原有编号、全库匹配和已收录文献仍保留。
- [cases.tsv](../config/cases.tsv) 每行依次为机构事件 ID、中文名、英文名、用竖线分隔的检索别名和可选序列名。需用制表符分隔。可在震例原始资料中查询事件标识。选择地名时优先具体地名，避免把省份别称当作特定断层。
- [associations.json](../config/associations.json) 特别记录已核实的多震例比较、海啸远场观测等关联。论文列出多场地震时，在各相关震例下都能检索，全站只计一项。
- [titles.json](../config/titles.json) 为逐条核对的译题，保存原题和修订号。两者同时匹配才使用该译文，期刊提供的对译优先保留。新增的[双语导读](../config/readings.json)也核对原题与修订号。对记录、反演与解释分开表述，论文震级和地震目录震级各保留原标度。译题逐项核对明确的年月日。只有原题给出单一、无歧义的日期，译题年份相符且恰好交换了月日，才自动对调。多震对比和观测时段不据此改写。能登、实皆等译名由原题地名约束。
- [selected.json](../config/selected.json) 用于核实过的补充资料，`attach` 为机构事件标识列表。提供 DOI 或官方链接和公开日期；查不到结论时保留题录。已知误报可将标识和理由加入 [exclude.json](../config/exclude.json)。
- 更改后执行在线刷新以合并补充条目，再构建并校验。已收录的历史条目不会因某次源站缺失而移除。重新归并现有文献时需复核影响范围和保留原有首次收录日期。
- 每日查询 [Crossref 撤稿元数据](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/)。如果题名明确标为撤回、撤稿，或 Crossref 的 `update-to` 指向本库 DOI 且类型为撤稿或撤回，移出相应版本并保留排除记录。普通更正不移除原论文。OpenAlex 明确返回 [is_retracted](https://help.openalex.org/data/works/attributes/) 标记时，也会隐藏对应 DOI，待复核。排除清单可追溯人工核实的撤稿和重复出版通知。源站未标注、缺少对应 DOI 或早期元数据未覆盖时仍可能漏查。
- [status.json](../data/status.json) 记录各来源查询状态和最后完整成功时间。「部分可用」表示读到了部分数据，但分页、请求或个别详情未完成。模型故障不应阻止新题录发布。工作流部署前检查编号、来源、存储白名单、RSS、版本关系及站内跳转目标。
