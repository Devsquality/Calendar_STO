# Send Time Optimization

Finds the best time of day to send marketing email to each country, from Mailjet campaign and click data, and turns the
result into two static pages. The repo ships with **sample data only**: run the pipeline on your own Mailjet account to
build the report.

- `send-time-optimization.html` (generated, not committed): click-rate heatmaps per country and 3-hour send window, on the recipient's local
  clock and on HQ time (the clock your scheduler uses), plus a Move / Keep / Testing call per country.
- `calendar/send-calendar.html`: a day view of every country's send window on HQ time. It handles daylight saving
  per date, so the times are right all year.

`how-to-read-the-heatmaps.txt` explains how to read the grids.

## How it works

1. **Pull** (Mailjet REST API, read only, `mj.py` does the requests)
   - `pull_clicks.py`: click rows per campaign (`clickstatistics`) into `data/clicks/<campaignID>.json`
   - `pull_via_messages.py <campaignID> ...`: fallback for campaigns where `clickstatistics` times out, rebuilt from
     `message` + `messagehistory`
   - `join_country.py`: a country for each clicker in multi-country sends
2. **Analyze**: `analyze.py` times every click from the campaign start (72 h window), filters link-scanner and burst
   clicks, and writes `data/result-v4.json`. With `FAST=0` it skips the 10-second filter and writes
   `data/result-v4-nofast.json`, which is used to check that each call holds either way.
3. **Build**: `build.py` fills `page.tpl.html` and writes `send-time-optimization.html`. Campaign titles are never
   shown, only the email type and a running number.

## Setup

- Python 3.9+ (standard library only)
- `.env` with `MAILJET_API_KEY=<api key>:<secret key>` (or point `ENV_FILE` at another file)
- Optional `data/config.json`:

  ```json
  { "hq_tz": "Europe/London",
    "campaign_types": [["Webinar", "WEBINAR"], ["Promotion", "PROMO|SALE"]] }
  ```

  `HQ_TZ` in the environment overrides `hq_tz`. The default is UTC. Set the same zone in `HQ_TZ` at the top of the
  calendar script.

Campaign metadata goes in `data/all-campaigns-v2.json`, and hand-written page copy goes in `data/prose-v5.json`.
`data/` is git-ignored because it holds contact-level data.

## Rebuild after new data

```bash
./run_pull.sh                     # new click rows
python3 analyze.py && FAST=0 python3 analyze.py
RES=data/result-v4-nofast.json RECS_OUT=data/recs-v4-nofast.json OUT=/tmp/x.html python3 build.py
python3 build.py                  # writes send-time-optimization.html
```

If a country's status changes, update the `WINDOWS` array at the top of the calendar script.
