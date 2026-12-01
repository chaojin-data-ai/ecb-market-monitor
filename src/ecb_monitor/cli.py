"""Command-line entry point.

Usage:
    ecb-monitor USD --start 2026-11-01 --end 2026-11-30
    python -m ecb_monitor USD --start 2026-11-01
"""

from __future__ import annotations

import argparse
import logging
import sys

from ecb_monitor.fetch import ECBFetchError, fetch_eur_fx_rate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch ECB euro reference rates.")
    parser.add_argument("currency", help="Currency code, e.g. USD, GBP, CHF, CNY")
    parser.add_argument("--start", help="Start date YYYY-MM-DD")
    parser.add_argument("--end", help="End date YYYY-MM-DD")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show log messages")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        df = fetch_eur_fx_rate(args.currency, start=args.start, end=args.end)
    except ECBFetchError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if df.empty:
        print("No data for this period (weekend or holiday?).")
        return 0

    print(df.to_string(index=False))
    print(f"\n{len(df)} observations, mean {df['value'].mean():.4f} {args.currency.upper()} per EUR")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
