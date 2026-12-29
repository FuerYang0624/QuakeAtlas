# Journal indicators

QuakeAtlas adapted the [ShowJCR snapshot maintained by hitfyd](https://github.com/hitfyd/ShowJCR/tree/4687a8f608f20aaf004299992f5d347dba009361) on 29 December 2026. The separate lookup in `journals.json` includes selected 2025 CAS major divisions, 2025 JIF values and subject-specific JIF quartiles. It keeps published indicators distinct from local serial-number metadata. The [upstream licence](LICENSE.txt) is GPL-3.0. No endorsement by the publishers, CAS or Clarivate is implied.

The [reproducible conversion](https://github.com/FuerYang0624/QuakeAtlas/blob/main/tools/journal_metrics.py) verifies the pinned upstream files by SHA-256, matches full titles and curated ISSNs, omits ambiguous assignments, strips unused columns, and converts the retained data to UTF-8 JSON. `serials` contains local title mappings for recognized journals outside the metric tables. The combined result is provided under the accompanying GPL-3.0 terms without warranty.

Run `python tools/journal_metrics.py` in the source checkout to recreate this version. Cached source files may be supplied with `--cache`. See [the project notes](https://github.com/FuerYang0624/QuakeAtlas/blob/main/docs/design.md) for the edition dates, missing data and sorting policy.
