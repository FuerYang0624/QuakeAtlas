# QuakeAtlas 界面设计

查地震时先确认地点、震级和日期，读论文时先辨别发表载体与时间。地震和期刊用不同的视觉信号，所有颜色都配有文字或数字。

    QuakeAtlas  震例目录   文献检索   周报   我的关注   收录说明      语言  RSS
    ┌────────────────────────────────────────────────────────────┐
    │ 地震与海啸文献库                 地球正射投影与目录震中     │
    │ 震例与文献统计                     · 震级、地点、日期      │
    │ [ 地名、方法、作者、刊名、DOI ]                 全球地图    │
    └────────────────────────────────────────────────────────────┘
    近期研究焦点 / 近期强震   [6.5+ / 7+]   ←  震级、地名、日期、近 90 天篇数  →
    震例目录、筛选及排序                       研究动态、发表与收录
    震级    中英文地名    日期和编号   资料      标题、期刊和指标
    ──────────────────────────────────────────────────────────────
    机构震源信息、研究方向          相关文献、检索、期刊选择和排序
                                   刊名  中科院  JCR  IF    日期
                                   论文题名、另一语种原题、作者
                                   震例、研究标签、DOI 和导读

## 视觉取舍

页面以纸白、炭黑和暖灰为底色，朱橙标出震中和正在使用的操作。首页和震例页标题优先使用宋体，正文采用苹方和系统黑体。英文、时间和震级用本地 Manrope 可变字体，数字按等宽列对齐。期刊指标用细线分隔，保留指标名、数值和多学科标记。相同级别在论文列表和期刊目录中采用同一种文字颜色。研究方法配有不同图形，选中状态也有文字反馈。

首页把快速访问从搜索框下几枚小字移到单独一行，长地名、日期和震级能一起读。保留左侧目录和右侧动态，取消重复的装饰性标题。地图用 GMT SRTM15+ 6′ 网格生成的地形纹理，震中与纹理使用同一投影。震级和震中标记不表示震害范围。

期刊与影响因子紧邻，分区颜色与震级色阶区分。主题标签可点，选中和清除有视觉与键盘反馈。期刊列表一次呈现一部分，先查刊名再定位文章。不能确认的指标留空，预印本与期刊论文分开。筛选视图可通过网址分享。

窄屏将两列变成单列，保留地点、震级、日期、编号和计数。用真实的长篇英文标题、多个学科、零命中、无网、键盘操作和减少动效偏好检查页面。

## 页面切换与缓存

站内普通点击使用 History API。先取得目标震例的资料或周报月份数据，再换正文。等待时仍可使用当前页面，150 毫秒后显示顶端细线。后一次操作优先，过期请求不会覆盖当前视图。导航和弹窗有各自的历史记录，返回时恢复文献筛选与阅读位置。首次直达链接保留静态 HTML、分享卡片和独立 RSS 地址。新建标签页、外部链接、文件下载及键盘组合点击仍由浏览器处理。

同一标签页复用已核实的目录、期刊表、全文献索引和近期打开的震例文件。震例缓存上限为 14 份文献列表，其他小文件按访问次序保留 22 份。目录修订号变化且校验通过后清空旧数据。打开期刊表只需预览文件。选定单刊后按其编号读取内容分片，核对数量和唯一性，必要时退回全库检索。

## 近期研究焦点

首页[默认门槛为 M ≥ 6.5](https://fueryang0624.github.io/QuakeAtlas/)，也可[只看 M ≥ 7.0](https://fueryang0624.github.io/QuakeAtlas/?quick=7)。采用震例页主震级，保留机构提供的震级类型。快速访问与下方震例目录的筛选各自独立。地球背景绘制目录中达到 6.5 的历史震中，亮圈与标签对应当前聚焦的震例。鼠标悬停或键盘聚焦会改变地球视角。

默认选取距目录检查日不超过两年的震例，按北京时间计算。只计近 90 天有完整发表日期的期刊论文和独立预印本。期刊版和预印本合并后只按首选版本的发表日计一次，只有登记日期、首次收录时间或年月的条目不计。先按 90 天篇数降序排列，并列时依次比较近 30 天篇数、主震级和发震日期。每个序列只显示排名最高的一场，不累加同一序列内的篇数。至多显示 12 场，点击篇数查看对应文献。研究焦点不使用访问日志，不能反映震害程度。

点击震例或目录行，地球转到选中位置。再点一次、点箭头或点地球标签可进详情。滚轮、左右拖动、两侧翻页和方向键均可切换视野。按住修饰键可按浏览器习惯打开新标签。通过 `?locate=3310` 保存当前选择。偏好减少动态效果时直接定位。

点击栏目名切换至[近期强震](https://fueryang0624.github.io/QuakeAtlas/?focus=recent)。以最近一次成功生成目录的 UTC 日期为基准，在当天及此前 119 天内选取最多十二场。先保留满足门槛的最新一场，再从余下候选中按下式取高分，最终按发震时间从新到旧展示。同日按目录的原始发震时刻排序，页面日期用北京时间。没有满足门槛的事件时显示空状态。

```text
age = UTC 检查日期与发震日期的日数差
R = 已归并版本的期刊论文数 + 未与期刊论文合并的预印本数
S = USGS sig，缺失时用 100 × M² / 6.5
score = [min(2000, S) + min(360, 100 × log₂(1 + R)) + 100 × I(M ≥ 7)] × 2^(−age / 55)
```

[USGS 显著性](https://earthquake.usgs.gov/earthquakes/browse/significant.php)综合震级、震感报告和 PAGER 等信息。其余加权、上限和时间衰减是本站为快速访问设置的取舍。计算在 [discovery.js](../site/discovery.js)，目录导出在 [build.py](../tools/build.py)。

## 震例对读

点击目录旁的「震例对读」，或打开[堪察加与委内瑞拉双震Ⅱ](https://fueryang0624.github.io/QuakeAtlas/?pair=3145,3310)。默认优先使用已选震例，其余位置从研究焦点依次补齐。可以按地名、日期或 QA 编号更换任意一侧。更换时优先列出另一侧的同序列震例，便于[对读委内瑞拉双震](https://fueryang0624.github.io/QuakeAtlas/?pair=3309,3310)。复制链接仅包含两个公开的震例编号和界面语言。

统计对象为已归并版本的期刊论文和独立预印本。每个方向显示篇数，条长表示该方向篇数除以本场总篇数，两侧共用 0–100% 刻度。多方向研究可重复列在不同的行。单场无论文时占比留空。首屏按两侧占比之和排列六个方向，其他类排在最后。共同收录指同一个归并条目同时关联两场震例，包含序列研究和对比案例。点条形、总篇数、近 90 天篇数或共同收录篇数可查看原始清单。

[comparison.js](../site/comparison.js) 首次使用时才读取 `comparison.json`，核对目录修订号，后续选取其他震例复用这份统计。构建时 [validate.py](../tools/validate.py) 逐场根据实际清单重算每个方向和所有共同收录篇数。若服务端与当前页面版本不同，保留原有论文入口，待用户载入新版后再显示匹配的图表。

## 交互地图

首页定位提示使用预留的空间，不推移下方目录。转动中调整窗口大小或载入地形时，下一帧沿原路径继续。

[atlas-map.js](../site/atlas-map.js) 使用以太平洋为中心的球面墨卡托投影，经度在日界线连续环绕。比例尺按中心纬度估计，不能跨纬度量算长度。地图、标注与震中共用一个投影。按鼠标落点或两指中心缩放，拖动或按方向键平移，双击放大，Home 复位。轻点标注阅读文献，从标注处开始拖动也能平移地图。侧栏列出当前可见的震例，重叠震中仍可单独选择。地名、时间或 QA 编号在全库查询。

「复制地图链接」保留地图中心、缩放倍数、选中震例、标注和板块边界开关，以及公开的震级、论文或海啸筛选。打开[委内瑞拉双震](https://fueryang0624.github.io/QuakeAtlas/?map=-67.9,10.52,50&locate=3310&plates=1)或[堪察加震区](https://fueryang0624.github.io/QuakeAtlas/?map=160.239,52.495,19&locate=3145&plates=1)即可复现示例视角。不同屏幕的可见范围会略有差异。地图搜索词、目录筛选和个人关注列表不写进链接。关闭地图后，首页保留链接中的震例选择。

[GMT Earth Relief](https://www.generic-mapping-tools.org/remote-datasets/earth-relief.html) 的 SRTM15+ v2.7 网格经 [terrain.py](../tools/terrain.py) 渲染。球面预览与世界视图先用 6′ 地形，放大后按需读取 1′ 地形。断网时仍可查找震例和拖动地图。浏览器报告恢复连接时，会补取视野内未成功载入的地形，保留选中震例和视野。用 `python tools/terrain.py --tiles <目录>` 可从 [GMT 的 72 个原始 JP2 分块](https://oceania.generic-mapping-tools.org/server/earth/earth_relief/earth_relief_01m_p/) 重建 288 个本地图块。海陆晕渲只供地形定位。

可选边界采用 [P. Bird (2003), An updated digital model of plate boundaries](https://doi.org/10.1029/2001GC000252)。C. Heine 整理的 [PB2002 GMT 文件](https://github.com/DOI-USGS/neic-finitefault/blob/main/pb2002_boundaries.gmt) 按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可使用，移除行尾空白，保留原始经纬度与分段。地图将各类边界统一绘制为紫褐线。全球模型无法分辨具体发震断层。

## 查找期刊

在[期刊目录](https://fueryang0624.github.io/QuakeAtlas/?tab=library#journals)输入刊名、常用简称或 ISSN。输入 GRL 或 0094-8276 可定位 [Geophysical Research Letters](https://fueryang0624.github.io/QuakeAtlas/?tab=library&kind=article&journal=Geophysical%20Research%20Letters)。在震例内查刊时，列表和篇数会沿用当前的地点、共同震例、时间、关键词和研究方向限制。点刊名可只看该刊，点指标可查具体学科和来源。期刊表头能切换正序和倒序。可分享筛选链接，也可导出全部匹配条目的 RIS。

| 选项 | 排序依据 |
| --- | --- |
| 期刊 A–Z | 规范化刊名，相同期刊按发表日期倒序 |
| 同刊篇数 | 当前筛选结果中的期刊论文数，按刊归组 |
| 影响因子 | 2025 JIF 按数值降序，保留原表中的 <0.1 |
| JCR | 最佳 JIF 分区从 Q1 起。多种分区以 + 标示，详情展示分学科结果 |
| 中科院 | 2025 升级版大类分区从 1 区起 |

同一指标并列时，优先显示日期较新的论文。缺项排在有指标的期刊之后。预印本、会议资料、数据集和简报不使用期刊指标。不同年份论文均引用标注版本的期刊指标，不能据此推断单篇论文质量。不同分区表和学科之间也不宜直接换算。

[中国科学院文献情报中心声明](https://las.cas.cn/news/tzgg/202603/t20260327_8178738.html)自 2026 年起不再发布更新。本站保留 2025 年的大类分区。JCR 和 IF 采用 [Clarivate 于 2026 年发布的 2025 指标年](https://ir.clarivate.com/news-events/press-releases/news-details/2026/Clarivate-Releases-Journal-Citation-Reports-2026/default.aspx)，按[分学科 JIF 分区](https://supportcenter.clarivate.com/s/article/Journal-Citation-Reports-Quartile-rankings-and-other-metrics?language=en_US)展示。

本站使用 [ShowJCR 社区存档](https://github.com/hitfyd/ShowJCR/tree/4687a8f608f20aaf004299992f5d347dba009361)整理的独立[指标快照](../site/metrics/README.md)与[附带许可](../site/metrics/LICENSE.txt)。本地名单优先用 ISSN 对照，其他期刊按规范化完整刊名匹配。未指定的缩写、前缀和相似标题不会获得推测分区。中英文不同版本独立核对。未能匹配、ISSN 冲突或数据缺失时留空。补充的题录刊号来自项目监测表、[中文期刊目录脚本](../tools/china.py)与[《中国地震》官网](https://zgdz.ijournals.cn/)。

同名的《科学通报》中文版和历史英文版按刊名与 DOI 系列共同识别。以[巴青地震论文](https://api.crossref.org/works/10.1360/csb-2026-1675)的 0023-074X 和[旧英文版论文](https://api.crossref.org/works/10.1007/s11434-013-5998-5)的 1001-6538 为例，两个版本与现刊 Science Bulletin 各自独立。原始题录保留来源给出的刊名。

部分中文期刊另按印刷 ISSN 核对[中国科学引文数据库 2025–2026 年来源期刊目录](https://keyanchu.yeu.edu.cn/_upload/article/files/82/20/22f6199b494ca98bbb42fc53a098/f3261cf2-1e71-4ed1-a7e6-715e756b4fe2.pdf)及[维普 2026 版影响因子](https://www.cqvip.com/journal/search?code=s_121990%26s_122047)。例如[武汉大学学报（信息科学版）](https://www.cqvip.com/journal/92848A/detail)为 CSCD 核心库来源期刊。仅在没有 CAS、JCR 和 JIF 对应值时显示补充项，且始终与国际指标分开。维普影响因子不会进入 JIF 列及其排序。年度复核时须逐条检查 [journals.js](../site/journals.js) 中的刊号、年份、指标与来源链接。

```sh
python tools/journal_metrics.py --if-needed
python -m unittest discover -s tests -p 'test_discovery.py' -v
python tools/build.py
python tools/validate.py
```

云端入库后，建站程序按规范化刊名和已核实的 ISSN 清单决定是否重查。只有刊名集合、刊号映射或固定来源版本变化才访问存档。已有期刊新增论文、作者顺序调整和日期修订都能直接复用本地表。普通页面构建可离线运行。

下载的两个表和许可文件均按 SHA-256 核对。校验完成后整体替换指标文件。下载超时或校验失败时，存储库保留上一份可用文件，论文照常发布，下一轮入库再试。读者的查询不会发送给指标来源。新增期刊只在当前指标年份中匹配。更换年份仍需核对源表、许可、字段和测试数据，运行 `python tools/journal_metrics.py` 可按已指定的来源重建。

期刊表有单独的版本号。首页遇到新期刊时会同时更新论文和指标。若分区表尚未完整发布，先隐藏指标，后续检查通过再恢复，避免新论文引用错版分区。

## 阅读与范围

打开带双语导读的文献可选「双语」「中文」或「EN」，偏好保存在当前浏览器，不改变原题、译题、书签或导出引文。收录说明的「译题与导读校验」统计最近一次云端核验的记录数，以及其中有译题或双语导读被采纳的条数。一条记录可能只更新了译题。研究方法、单位、方向和数值仍需核对原始论文。具体见[学科范围](../tools/scope_filter.py)、[导读核验](../tools/notes.py)和[云端生成](../tools/cloud_notes.py)。

## 检查与刷新

GitHub Actions 负责检索、核验和部署。计划与实际执行可能有时差，可对照[运行日志](https://github.com/FuerYang0624/QuakeAtlas/actions)和[数据源状态](https://fueryang0624.github.io/QuakeAtlas/?tab=about#checks)。最近检查、接口最近成功、论文发布日期和首次收录日期各有含义。检查时间不保证所有来源本轮均有新数据。

页面处在前台时约每分钟读取一次 `release.json`，切回页面也会复核，短时间的重复检查会合并。版本一致且首页顶部空闲时，在完整校验新版目录后同步最近震例、计数和研究动态。检索和阅读期间保留当前位置，提示用户自行载入新版。脚本版本不同时需要显式刷新。检索页优先显示与当前发布版本一致的期刊计数和首批论文，后台再读取完整索引。书签仍保存在当前浏览器。

## 界面验证与资源

[USGS 速报](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php) 独立列出过去 24 小时 M ≥ 4.5 的地震。可见首页约每分钟直接请求这一公开数据源，不附带凭据、来源页、搜索或书签。节流模式仅在打开速报栏时请求。遇到来源延迟明确标记。仅以机构编号关联目录，速报本身不会自动添加入库或改变文献统计。

英文字体为本地 [Manrope](https://github.com/googlefonts/manrope) 可变字重，取自 [Fontsource](https://fontsource.org/fonts/manrope)，随附 [SIL OFL](../site/manrope-OFL.txt)。分享图是整个文库的静态封面，以 2011 年日本东北地震所在的西太平洋为视角，不代表链接中某个震例的震中。

日常离线测试覆盖期刊身份、分区、排序和大震筛选。可选浏览器检查需要 Node.js、Playwright 和 Chrome。先按[本地复现](../README.md#本地复现)启动站点，在另一终端从项目根目录运行。`tests/refresh.cjs` 会在临时浏览器中模拟版本变更、地形断网恢复、慢速索引和指标不可用，不写入真实数据。重绘分享封面后再构建一次站点。

```sh
QA_URL=http://127.0.0.1:8000/ node tests/browser.cjs
QA_URL=http://127.0.0.1:8000/ node tests/refresh.cjs
QA_URL=http://127.0.0.1:8000/ node tests/navigation.cjs
QA_URL=http://127.0.0.1:8000/ node tests/atlas.cjs
QA_URL=http://127.0.0.1:8000/ node tests/comparison.cjs
node tools/share_preview.cjs
```

已安装 Playwright WebKit 时，还可运行 `QA_URL=http://127.0.0.1:8000/ node tests/compatibility.cjs` 检查窄屏原生选单、地图、对读和后退。设置 `QA_ENGINE=chrome` 可在 Chrome 中运行同一组检查。
