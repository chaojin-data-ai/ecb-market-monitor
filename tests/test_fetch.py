"""Tests for ecb_monitor.fetch.

The tests use a fake HTTP session, so they run offline and never call the real API.
"""

import pandas as pd
import pytest
import requests

from ecb_monitor.fetch import (
    ECBFetchError,
    build_url,
    fetch_eur_fx_rate,
    fetch_series,
    parse_csv,
)

SAMPLE_CSV = """KEY,FREQ,CURRENCY,CURRENCY_DENOM,EXR_TYPE,EXR_SUFFIX,TIME_PERIOD,OBS_VALUE
EXR.D.USD.EUR.SP00.A,D,USD,EUR,SP00,A,2026-11-03,1.0850
EXR.D.USD.EUR.SP00.A,D,USD,EUR,SP00,A,2026-11-02,1.0832
EXR.D.USD.EUR.SP00.A,D,USD,EUR,SP00,A,2026-11-04,
"""


class FakeResponse:
    def __init__(self, status_code: int, text: str):
        self.status_code = status_code
        self.text = text


class FakeSession:
    """Records the last request and returns a prepared response."""

    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.last_url = None
        self.last_params = None

    def get(self, url, params=None, timeout=None):
        self.last_url = url
        self.last_params = params
        if self.error:
            raise self.error
        return self.response


def test_build_url():
    assert build_url("EXR", "D.USD.EUR.SP00.A") == (
        "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A"
    )


def test_parse_csv_sorts_and_drops_missing_values():
    df = parse_csv(SAMPLE_CSV)
    assert list(df.columns) == ["date", "value"]
    assert len(df) == 2  # the row without OBS_VALUE is dropped
    assert df["date"].is_monotonic_increasing
    assert df.loc[0, "value"] == pytest.approx(1.0832)


def test_parse_csv_rejects_unexpected_format():
    with pytest.raises(ECBFetchError):
        parse_csv("A,B\n1,2\n")


def test_fetch_eur_fx_rate_builds_correct_request():
    session = FakeSession(FakeResponse(200, SAMPLE_CSV))
    df = fetch_eur_fx_rate("usd", "2026-11-01", "2026-11-30", session=session)

    assert session.last_url.endswith("/EXR/D.USD.EUR.SP00.A")
    assert session.last_params == {
        "format": "csvdata",
        "startPeriod": "2026-11-01",
        "endPeriod": "2026-11-30",
    }
    assert len(df) == 2


def test_fetch_series_returns_empty_frame_when_no_data():
    session = FakeSession(FakeResponse(404, "No results found"))
    df = fetch_series("EXR", "D.USD.EUR.SP00.A", "2026-11-07", "2026-11-08", session=session)

    assert df.empty
    assert list(df.columns) == ["date", "value"]
    assert pd.api.types.is_datetime64_any_dtype(df["date"])


def test_fetch_series_raises_on_server_error():
    session = FakeSession(FakeResponse(500, "Internal Server Error"))
    with pytest.raises(ECBFetchError, match="HTTP 500"):
        fetch_series("EXR", "D.USD.EUR.SP00.A", session=session)


def test_fetch_series_raises_on_network_error():
    session = FakeSession(error=requests.ConnectionError("no network"))
    with pytest.raises(ECBFetchError, match="Could not reach"):
        fetch_series("EXR", "D.USD.EUR.SP00.A", session=session)
