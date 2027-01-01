# 查新服务与历史核对

## 什么时候看到新资料

| 环节 | 目标周期 | 核验内容 |
|---|---|---|
| 速报 | 3 分钟 | USGS 4.5 级以上日目录和中国地震台网。核对来源、发震时间、震级、机构编号和近邻震例。只追加符合规则的新震例。 |
| 重点来源 | 5 分钟 | 通过 Crossref 监测 GRL、EPSL、PNAS 新登记题名，另查 EarthArXiv 最新列表和 DataCite 近五天的相关登记。识别新条目后请求提前核查，合并短时间内的重复信号。 |
| 研究资料 | 30 分钟 | 增量查论文、预印本、数据及报告，同时复核台网修订和地震产品。已有近期完整快照时合并本轮。 |
| GitHub Actions | 沿用两路错峰触发 | 独立补查，检查漏发版本。到期后再查历史资料、部分机构产品和双语导读。 |
| 网页发布 | 有实质变化后 | 普通快进提交。GitHub 重新检查数据、构建网页并发布。网页另有版本检查。 |

重点来源检查只用于发现变化，不凭题名或登记记录直接挂到震例。新震例也会请求提前核查。两轮完整增量查询的启动时间至少间隔 10 分钟，限制对上游的请求量。表中的分钟数是计划检查间隔。从发震到台网发布、期刊上线到公开索引收录、构建到 Pages 缓存刷新都可能有延迟。各源覆盖时段见[来源和方法](methods.md)。只有网站及其订阅源更新，没有接入私人推送通道。

收录说明中的**独立服务器更新**列出最近改变公开内容的批次。没有变化时服务器只在本机保存检查时间与轮转位置，避免空提交。**GitHub 运行记录**可从 [Actions](https://github.com/FuerYang0624/QuakeAtlas/actions) 核实。个别源异常时，其他来源继续工作，失败窗口留待复查。成功检查不保证上游已发布全部资料。

## 运维与权限

- 独立 Linux 用户服务使用仓库级可写部署密钥。服务器专用目录权限 0700，私钥 0600。GitHub 主机公钥应先与官方公布的指纹核对。私钥、检查缓存、未筛选的检索结果均不入库。撤销权限可在仓库 Settings → Deploy keys 操作。
- 工作目录为 `~/.local/share/quakeatlas`，含 `repo`（本仓库 SSH 克隆）、`venv`（按 requirements.txt 安装）、`repo_key`、`known_hosts` 和受审查的 `engine/tools` 与 `engine/config`。使用 [用户服务定义](../deploy/quakeatlas-origin.service)。需要退出会话后常驻时由服务器管理员为该用户启用 linger。
- 每次取最新 main，在一次性工作树内运行。只接受已核准的 tools 和 requirements.txt 的 Git 对象 ID，拒绝不规则文件、意外产物和非快进覆盖。脚本或依赖变更时，先在服务器核对差异，再停服务，按已审核版本重新安装依赖、部署 tools、config 并同步本机 release.json。例行数据变化不需要重新核准。
- 每轮开始前读取 main。若写入前主分支发生变化，废弃旧结果，重新核查。增量结果在推送前执行构建和数据校验。速报先单独核对新增记录，全部提交均由 Pages 工作流复验。
- `systemctl --user status quakeatlas-origin` 和 `journalctl --user -u quakeatlas-origin` 查看进程与检查记录。私有的 events.json 和 literature.json 记录最近检查。停用可执行 `systemctl --user disable --now quakeatlas-origin`，不影响 GitHub 原有检索任务。

停止用户服务后，可以在上述工作目录内核对一次，下面的操作不写入远端。

```bash
venv/bin/python -E -B engine/tools/origin.py --home "$PWD" --once events --dry
venv/bin/python -E -B engine/tools/origin.py --home "$PWD" --once literature --dry
```

## 如何复核 2000–2009 年资料

[历史核对清单](../data/history-check.json) 保存逐年计数、候选窗口和入库分类。按 UTC 年份检查 USGS M ≥ 6.5，对照地震目录独立计数。2010 年以来已经结束的年份，另查每个 USGS 编号是否在原目录内。合并多机构后按可用机构最大震级筛查，主显示震级可能略低。小震需与论文或预印本建立具体关联。台站数据、海啸观测、矩张量和有限断层产品单列。

复核时在服务端的隔离副本中使用**扩展前**的数据快照和扩展版代码，指定私有 `ATLAS_CACHE`，记下上游访问日期。以下为一次性流程，不能在已扩展的主库重复编号。

1. `python tools/early_events.py usgs regional emsc china control`。复核全球及中国候选、独立计数和原库编号。台网可查询的早期时段有限。
2. `python tools/early_ocean.py` 或 Verify seismic catalogues 的 historical 选项，补 NOAA 和 DataCite。核对每年的计数，将缓存 raw 下的 early-*.json 去掉 early- 前缀放入 early 子目录，保留原始回执。
3. 分别运行 `python tools/early_sources.py 来源`，来源按 isc、refs、cn、core、titles、warehouse、regional、gcmt、geoscope、gfz 逐项检查。各窗口独立缓存，核对页数、条数与摘要校验值。部分解目录会有缺年，GFZ 这批历史接口未能核实，不能计作全覆盖。
4. `python tools/early_products.py` 核对 USGS 各产品编号、附件和日本防灾科学技术研究所公开结果。用 `python tools/extend_history.py` 预览关联，检查邻近事件、余震、同名地点、题录更正和跨版本合并，再在隔离副本用 `--apply` 一次写入。
5. 对照原有震例和文献链接，执行 `python tools/build.py`、`python tools/validate.py`，以及 tests 内的回归检查。只有通过审核的公开题录、来源和计数进入仓库。公开索引有补录与修订，同样的请求在不同日期可能产生不同结果。

## 可选的双语导读

查新和入库只依赖公开来源。服务器完成一次检索决策后，独立的导读进程才读取待处理文献。模型超时、凭证不可用、余额不足、未通过文本校验都不会阻止速报和论文检索。GitHub 的本地 Qwen3-4B 仍可为近期研究补缺。

- [服务器阅读程序](../tools/deepseek_notes.py)只访问 [DeepSeek 的官方模型接口](https://api-docs.deepseek.com/zh-cn/)，使用 `deepseek-flash`。研究者不需要在网页输入密钥，浏览网页不会请求模型。对外发送的研究材料限公开题名、可获得的摘要或数据集说明、地名对照。个人文献库、登录信息、检索记录、作者联系方式不作为提示词字段。
- 没有可用摘要时只翻译题名。补查须对应同一 DOI、规范化原题和版本。生成文本检查数字、震级及标度、时间、地名、方向和部分方法用语，保留期刊提供的译题及人工整理。自动校验不能代替原文核对。原摘要和未验证输出不会进入仓库。
- 使用服务器私有目录内的 `deepseek.key` 和 `reading.json`，均由运行用户所有，权限 0600。不要把它们放在克隆目录或构建文件中。移走密钥或将 `enabled` 设为 false 即可关闭后续 API 批次。配置文件中 `daily_fen` 是人民币分，`batch` 是单轮上限，`backfill` 控制是否可以补充更早的资料。默认没有配置时不调用。
- 每次请求前先按输入字节数和最大输出量预留预算，收到用量后按[官方计价表](https://api-docs.deepseek.com/zh-cn/quick_start/pricing)的高峰、未命中价估算，按北京时间分日。超时或缺少用量回执时保留预留额。仅计算本服务，实际扣费以供应商账单为准。费率改变时需复核程序内的 INPUT_RATE 与 OUTPUT_RATE。
- `reading-usage.json` 存本机用量估计，`reading-check.json` 存处理批次。题录和导读提交分开。主分支并发更新时，只有标识、题名、版次和摘要校验值仍相符的已核验结果可以复用。
