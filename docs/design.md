# QuakeAtlas 界面设计

查地震时先确认地点、震级和日期，读论文时先辨别发表载体与时间。地震和期刊用不同的视觉信号，所有颜色都配有文字或数字。

    QuakeAtlas  震例目录   文献检索   周报   我的关注   收录说明      语言  RSS
    ┌────────────────────────────────────────────────────────────┐
    │ 地震与海啸文献库                 地球正射投影与目录震中     │
    │ 震例与文献统计                     · 震级、地点、日期      │
    │ [ 地名、方法、作者、刊名、DOI ]                 全球地图    │
    └────────────────────────────────────────────────────────────┘
    近期大震  [6.5+ / 7+]   地点及震级    地点及震级    地点及震级    地点及震级
    震例目录、筛选及排序                       研究动态、发表与收录
    震级    中英文地名    日期和编号   资料      标题、期刊和指标
    ──────────────────────────────────────────────────────────────
    机构震源信息、研究方向          相关文献、检索、期刊选择和排序
                                   刊名  中科院  JCR  IF    日期
                                   论文题名、另一语种原题、作者
                                   震例、研究标签、DOI 和导读

## 视觉取舍

采用深蓝地球和白色文库。以 #0C1F4D 表示深海，#142343 排正文，#526380 排说明，#2453CE 标操作与选中状态，#EB523D 标震中，#F4F7FD 辅助定位。英文和数字用本地提供的 Manrope 可变字体，中文优先苹方和系统黑体。字号依次强调题名、刊名、作者与题录细节。数字按等宽表格对齐。

首页把快速访问从搜索框下几枚小字移到单独一行，长地名、日期和震级能一起读。保留左侧目录和右侧动态，取消重复的装饰性标题。地图用 GMT SRTM15+ 的 10′ 地形纹理，震中与纹理使用同一投影。震级和震中标记不表示震害范围。

期刊与影响因子紧邻，分区颜色与震级色阶区分。主题标签可点，选中和清除有视觉与键盘反馈。期刊列表一次呈现一部分，先查刊名再定位文章。不能确认的指标留空，预印本与期刊论文分开。筛选视图可通过网址分享。

窄屏将两列变成单列，保留地点、震级、日期、编号和计数。用真实的长篇英文标题、多个学科、零命中、无网、键盘操作和减少动效偏好检查页面。

## 近期大震

首页[默认门槛为 M ≥ 6.5](https://fueryang0624.github.io/QuakeAtlas/)，也可[只看 M ≥ 7.0](https://fueryang0624.github.io/QuakeAtlas/?quick=7)。采用震例页主震级，保留机构提供的震级类型。快速访问与下方震例目录的筛选各自独立。地球背景绘制目录中达到 6.5 的历史震中，亮圈与标签对应当前聚焦的震例。鼠标悬停或键盘聚焦会改变地球视角。

这组快捷入口是研究文献的选读提示。它不使用访问日志，也不衡量灾情或预报后续活动。以最近一次成功生成目录的 UTC 日期为基准，在当天及此前 119 天内选取最多四场。先保留满足门槛的最新一场，再从余下候选中按下式取高分，最终按发震时间从新到旧展示。同日按目录的原始发震时刻排序，页面日期用北京时间。没有满足门槛的事件时显示空状态。

```text
age = UTC 检查日期与发震日期的日数差
R = 已归并版本的期刊论文数 + 未与期刊论文合并的预印本数
S = USGS sig，缺失时用 100 × M² / 6.5
score = [min(2000, S) + min(360, 100 × log₂(1 + R)) + 100 × I(M ≥ 7)] × 2^(−age / 55)
```

[USGS 显著性](https://earthquake.usgs.gov/earthquakes/browse/significant.php)综合震级、震感报告和 PAGER 等信息。其余加权、上限和时间衰减是本站为快速访问设置的取舍。计算在 [discovery.js](../site/discovery.js)，目录导出在 [build.py](../tools/build.py)。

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

本站使用 [ShowJCR 社区存档](https://github.com/hitfyd/ShowJCR/tree/4687a8f608f20aaf004299992f5d347dba009361)整理的独立[指标快照](../site/metrics/README.md)与[附带许可](../site/metrics/LICENSE.txt)。本地名单优先用 ISSN 对照，其他期刊按规范化完整刊名匹配。未指定的缩写、前缀和相似标题不会获得推测分区。中英文不同版本独立核对。未能匹配、ISSN 冲突或数据缺失时留空。补充的题录刊号来自项目监测表、[中文期刊目录脚本](../tools/china.py)与[《中国地震》官网](https://zgdz.ijournals.cn/)。[Dusunen Adam 期刊官网](https://www.dusunenadamdergisi.org/abstracting-and-indexing)和[原论文页](https://dusunenadamdergisi.org/article/1651)确认了同刊的不同英文写法，两个题录名仅在检索和统计时归并，原始记录仍保留。

```sh
python tools/journal_metrics.py --if-needed
python -m unittest discover -s tests -p 'test_discovery.py' -v
python tools/build.py
python tools/validate.py
```

云端入库后，建站程序按规范化刊名和已核实的 ISSN 清单决定是否重查。只有刊名集合、刊号映射或固定来源版本变化才访问存档。已有期刊新增论文、作者顺序调整和日期修订都能直接复用本地表。普通页面构建可离线运行。

下载的两个表和许可文件均按 SHA-256 核对。校验完成后整体替换指标文件。下载超时或校验失败时，存储库保留上一份可用文件，论文照常发布，下一轮入库再试。读者的查询不会发送给指标来源。新增期刊只在当前指标年份中匹配。更换年份仍需核对源表、许可、字段和测试数据，运行 `python tools/journal_metrics.py` 可按已指定的来源重建。

期刊表有单独的版本号。首页遇到新期刊时会同时更新论文和指标。若分区表尚未完整发布，先隐藏指标，后续检查通过再恢复，避免新论文引用错版分区。

## 检查与刷新

GitHub Actions 负责检索、核验和部署。计划与实际执行可能有时差，可对照[运行日志](https://github.com/FuerYang0624/QuakeAtlas/actions)和[数据源状态](https://fueryang0624.github.io/QuakeAtlas/?tab=about#checks)。最近检查、接口最近成功、论文发布日期和首次收录日期各有含义。检查时间不保证所有来源本轮均有新数据。

页面处在前台时约每十分钟读取一次轻量元数据，切回页面也会复核，短时间的重复检查会合并。版本一致且首页顶部空闲时，在完整校验新版目录后同步最近震例、计数和研究动态。检索和阅读期间保留当前位置，提示用户自行载入新版。脚本版本不同时需要显式刷新。检索页优先显示与当前发布版本一致的期刊计数和首批论文，后台再读取完整索引。书签仍保存在当前浏览器。

## 界面验证与资源

英文字体为本地 [Manrope](https://github.com/googlefonts/manrope) 可变字重，取自 [Fontsource](https://fontsource.org/fonts/manrope)，随附 [SIL OFL](../site/manrope-OFL.txt)。分享图是整个文库的静态封面，以 2011 年日本东北地震所在的西太平洋为视角，不代表链接中某个震例的震中。

日常离线测试覆盖期刊身份、分区、排序和大震筛选。可选浏览器检查需要 Node.js、Playwright 和 Chrome。先按[本地复现](../README.md#本地复现)启动站点，在另一终端从项目根目录运行。`tests/refresh.cjs` 会在临时浏览器中模拟版本变更、慢速索引和指标不可用，不写入真实数据。重绘分享封面后再构建一次站点。

```sh
QA_URL=http://127.0.0.1:8000/ node tests/browser.cjs
QA_URL=http://127.0.0.1:8000/ node tests/refresh.cjs
node tools/share_preview.cjs
```
