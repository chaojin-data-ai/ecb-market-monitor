# ECB Market Monitor

Automated pipeline that fetches public market data from the European Central Bank
(FX reference rates, interest rates) and produces a weekly report.

> Status: week 1 — fetching daily euro reference rates. See the roadmap below.

## Why

Analysts in financial services often rebuild the same market-data spreadsheets by hand.
This project automates the full path: **fetch → store → check → report**, using only
free, official ECB data (no API key needed).

## Data source

[ECB Data Portal API](https://data.ecb.europa.eu/help/api/data) (SDMX 2.1 REST).
Example series: `EXR/D.USD.EUR.SP00.A` = daily USD per EUR reference rate.

## Setup

```bash
git clone https://github.com/<your-username>/ecb-market-monitor.git
cd ecb-market-monitor
python -m venv .venv
# Windows (Git Bash):  source .venv/Scripts/activate
# macOS / Linux:       source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

```bash
ecb-monitor USD --start 2026-11-01 --end 2026-11-30
ecb-monitor CHF --start 2026-11-01 -v      # -v shows log messages
```

From Python:

```python
from ecb_monitor import fetch_eur_fx_rate

df = fetch_eur_fx_rate("USD", "2026-11-01", "2026-11-30")
print(df.tail())
```

## Tests

```bash
pytest
```

Tests use a fake HTTP session, so they run offline.

## Project structure

```
ecb-market-monitor/
├── src/ecb_monitor/
│   ├── fetch.py      # ECB API client: build URL, download, parse
│   └── cli.py        # command-line entry point
├── tests/
│   └── test_fetch.py
└── pyproject.toml
```

## Roadmap

- [x] Week 1 — project structure, fetch daily EUR FX rates, tests
- [ ] Week 2 — more series (€STR, EURIBOR 3M), robust error handling and logging
- [ ] Week 3 — incremental storage in DuckDB / Parquet
- [ ] Week 4 — more tests, type checking
- [ ] Week 5 — automated weekly report (charts + summary, HTML)
- [ ] Week 6 — GitHub Actions: tests on every push, scheduled weekly run

## License

MIT
