"""Fetch time series from the ECB Data Portal (SDMX 2.1 REST API).

API documentation: https://data.ecb.europa.eu/help/api/data
No API key is required.
"""

from __future__ import annotations

import io
import logging
from datetime import date

import pandas as pd
import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://data-api.ecb.europa.eu/service/data"
DEFAULT_TIMEOUT = 30  # seconds


class ECBFetchError(RuntimeError):
    """Raised when the ECB API cannot be reached or returns an unexpected response."""


def build_url(flow: str, key: str) -> str:
    """Build the request URL for one dataflow and series key.

    Example: build_url("EXR", "D.USD.EUR.SP00.A")
    -> https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A
    """
    return f"{BASE_URL}/{flow}/{key}"


def fetch_series(
    flow: str,
    key: str,
    start: date | str | None = None,
    end: date | str | None = None,
    session: requests.Session | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> pd.DataFrame:
    """Download one ECB time series and return it as a tidy DataFrame.

    Returns a DataFrame with columns ``date`` (datetime64) and ``value`` (float),
    sorted by date. Returns an empty DataFrame with the same columns when the
    ECB has no observations for the period (e.g. a weekend or holiday).
    """
    params: dict[str, str] = {"format": "csvdata"}
    if start is not None:
        params["startPeriod"] = str(start)
    if end is not None:
        params["endPeriod"] = str(end)

    url = build_url(flow, key)
    http = session or requests.Session()
    logger.info("Fetching %s with params %s", url, params)

    try:
        response = http.get(url, params=params, timeout=timeout)
    except requests.RequestException as exc:
        raise ECBFetchError(f"Could not reach ECB API: {exc}") from exc

    # The ECB API answers 404 when the query is valid but has no observations.
    if response.status_code == 404 or not response.text.strip():
        logger.warning("No data returned for %s/%s (%s to %s)", flow, key, start, end)
        return _empty_frame()

    if response.status_code != 200:
        raise ECBFetchError(
            f"ECB API returned HTTP {response.status_code} for {url}: {response.text[:200]}"
        )

    return parse_csv(response.text)


def parse_csv(text: str) -> pd.DataFrame:
    """Parse the ECB 'csvdata' format into a tidy date/value DataFrame."""
    raw = pd.read_csv(io.StringIO(text))
    missing = {"TIME_PERIOD", "OBS_VALUE"} - set(raw.columns)
    if missing:
        raise ECBFetchError(f"Unexpected ECB response, missing columns: {sorted(missing)}")

    df = pd.DataFrame(
        {
            "date": pd.to_datetime(raw["TIME_PERIOD"]),
            "value": pd.to_numeric(raw["OBS_VALUE"], errors="coerce"),
        }
    )
    df = df.dropna(subset=["value"]).sort_values("date").reset_index(drop=True)
    logger.info("Parsed %d observations", len(df))
    return df


def fetch_eur_fx_rate(
    currency: str,
    start: date | str | None = None,
    end: date | str | None = None,
    session: requests.Session | None = None,
) -> pd.DataFrame:
    """Daily ECB euro reference rate: units of ``currency`` per 1 EUR.

    Example: fetch_eur_fx_rate("USD", "2026-11-01", "2026-11-30")
    """
    key = f"D.{currency.upper()}.EUR.SP00.A"
    return fetch_series("EXR", key, start=start, end=end, session=session)


def _empty_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {"date": pd.Series(dtype="datetime64[ns]"), "value": pd.Series(dtype="float64")}
    )
