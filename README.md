# WeChat News Exports

This public repository stores daily WeChat public-account CSV exports and periodic Markdown summaries. The daily feed combines the 21C API primary source with a whitelisted RIOnews supplement, then deduplicates articles by URL.

## Downloads

Daily CSV files are stored in `csv/` and named by article publish date:

```text
csv/YYYY-MM-DD.csv
```

Weekly and monthly rollups, when published, are stored here:

```text
csv/weekly/YYYY-Www.csv
reports/weekly/YYYY-Www.md
reports/monthly/YYYY-MM.md
```

## Collection Quality Monitoring

### 自动补抓

查看[补抓台账](quality/backfill/state.json)可核对每次尝试、结果以及各发布日期实际新增了多少篇。补抓在上游定时抓取结束后检查，北京时间 13:15 再检查一次；同一对象每天最多尝试一次。

- **日文件缺失或无有效文章**：发现当天登记，从次日开始连续最多 3 天，日期、标题、渠道和链接校验通过才算找回。
- **渠道超过停更阈值**：从检测当日开始连续最多 3 天，按渠道和历史名称回查，自上一次观测发文后找回的文章，按北京时间发文日去重写回对应 CSV。暂停监测的渠道不参与。同一段停更到期不会重复开单。
- 台账的 `recovered` 表示已找到，`exhausted` 表示窗口已过，`no_match` 表示本次未找到，`source_error` 表示有上游查询失败。未找到不等于公众号没有发文。


### Continuous account monitoring

From 2026-12-03, the [tracking roster](channels/seed_accounts.csv) selects 183 monitored accounts. Other sources discovered in the daily CSVs remain in the inventory with monitoring paused; prior records are retained. It updates automatically, records daily observed post counts and unknown/missing-data states, detects suspected interruptions, and maintains one GitHub issue with current incidents and repair suggestions.

- [Channel inventory](channels/channel_summary.csv)
- [Daily channel count matrix](channels/channel_daily_counts.csv): one channel per row, one date per column; adds dates as CSVs arrive and updates past counts after backfills.
- [Current monitoring report](quality/channel_monitor/latest.md)
- [Daily history](quality/channel_monitor/daily_history.csv)
- [Setup, thresholds and crawler-event contract](channels/README.md)
- [DingTalk group robot setup](channels/DINGTALK.md): warning/critical items and a link to the daily channel count matrix; signing, chunking, retries and delivery deduplication are included. Keyword-only robots use the default keyword `wechat` and do not need `DINGTALK_SECRET`.

`channel-monitor` monitors and notifies after a completed daily CSV is published to this repository; it has no clock-based schedule. It selects the latest actual CSV date instead of assuming that yesterday's CSV already exists. Maintenance code pushes only test and refresh the matrix; account-list/config changes also refresh current reports and the managed issue, without group notifications. Zero observed articles are not proof of crawler failure; confirmed failures require structured crawler events. Missing dates inside the historical matrix are marked unknown, not zero activity.

The local crawler also publishes collection-volume checks for operational review:

```text
quality/daily_collection_counts.csv
quality/account_daily_counts.csv
reports/quality/YYYY-MM-DD.md
```

- `daily_collection_counts.csv` tracks total articles, active/tracked accounts, duplicate indicators, and source concentration by day.
- `account_daily_counts.csv` contains one row per account per day, including zero-post days, daily share, and suspected same-title duplicates.
- The daily quality report compares collection volume with the prior 14-day weekday/weekend median, explains recently added-account contributions, and lists suspected duplicate titles.

Empty daily CSV files are blocked from automatic publication unless an operator explicitly overrides the safety check.

## Published Fields

New daily and weekly article CSVs omit `digest` and retain `clean_text`. Legacy digest-only rows use that text as a fallback when read or republished. Historical archives are preserved. The public ingestion workflow also removes the redundant column from legacy-format future uploads.

The CSV files include article metadata, source account, publish time, digest, original URL, and cleaned text fields produced by the local pipeline.

This repository does not publish crawler credentials, exporter auth keys, SQLite databases, raw article snapshots, or local filesystem paths.

## Update Flow

The source download and merge run locally. After each daily run, the generated CSV file is committed here for public download. Weekly summaries are generated for the previous Saturday–Friday window, and monthly summaries are generated for the previous calendar month.

## Automated Weekly and Monthly Summaries

### Industry classifications from 行业图景.xlsx

Daily news is semantically classified with **glm-5.3-flash** against the uploaded framework's 125 paths and 8 levels. The workflow runs after daily CSV publication/normalization and reuses cached decisions. See [分类文件夹](classified/README.md) for daily tables, category counts, weekly merges, completeness checks and historical backfills. Classified weekly tables merge the daily results without another AI request; full article bodies remain in the CSVs.

This repository generates periodic summaries directly from its own `csv/YYYY-MM-DD.csv` files. It does not need the crawler's private SQLite database.

- Weekly: 北京时间每周六 14:23 定时检查，汇总上周六至本周五的 7 个日文件；当日文件齐全时也可由入库事件提前生成，迟到或补抓后自动更新。首期 2026-W49 对应 11 月 28 日至 12 月 4 日；文件按周五所在的 ISO 周命名。更早的周报沿用原周期。
- Monthly: the first day of each month at 08:50 Beijing time, covering the previous calendar month. Publish only Markdown; daily records remain linked in the report and historical monthly CSVs are retained.
- Manual: open **Actions → periodic-summary → Run workflow** and choose week, month, or both.

The generator fails if a daily CSV in the requested period is missing, preventing an incomplete report from being published silently. An explicitly partial local report can be generated with `--allow-missing`.

Run locally with Python 3.11+:

```bash
python scripts/generate_periodic_summary.py --period week --week last-week
python scripts/generate_periodic_summary.py --period month --month last-month
python -m unittest discover -s tests -v
```

### Optional Z.AI trend analysis

The deterministic source statistics, tags, article ranking, and archive are always generated. To add an AI-generated trend analysis section, configure these GitHub Actions settings:

- Secret `ZAI_API_KEY`: your Z.AI API key; never commit it to the repository.
- Variable `ZAI_BASE_URL`: optional API base URL; defaults to `https://api.z.ai/api/paas/v4`.
- Variable `ZAI_MODEL`: optional model name; defaults to `glm-5.1`.
- Variable `ZAI_REQUIRED`: optional. Set to `true` to fail the workflow when the model request fails; otherwise the statistical report is still published.

The model request sends representative article titles, sources, and short summaries to Z.AI through `POST /chat/completions`. Full local crawler credentials and private SQLite data are never sent.

## Cross-repository AI trend reports

The `cross-repo-ai-trend-summary` workflow combines matching weekly/monthly summaries from this repository and [`wodewoping-png/news-spider`](https://github.com/wodewoping-png/news-spider), then asks Z.AI to produce one overall trend report.

- Weekly output: `reports/trends/weekly/YYYY-Www.md`
- For Saturday–Friday reports, weekly web evidence is the publication-date CSV produced by `news-spider`, with its matching JSON manifest. Missing/pending evidence, mismatched checksums, or date/count mismatches stop generation before the model call. The Markdown records the input SHA-256.
- Saturday's trend schedule follows the news-spider CSV schedule. Sunday retries unpublished reports after the upstream retry; the upstream CSV remains usable if the model fails. Merge the paired news-spider producer change first.
- Monthly output: `reports/trends/monthly/YYYY-MM.md`
- Model: `ZAI_MODEL`, defaulting to the requested `glm-5.2`
- Required secret: `ZAI_API_KEY`
- Replaceable prompt template: `templates/cross-repo-trend-prompt.md`

If the news-spider monthly workbook is absent, the monthly trend uses the matching daily news CSVs (one file required for every calendar day). The current prompt is a provisional structure and can be replaced after the final report template is provided, while keeping the workflow and source-loading logic unchanged.
