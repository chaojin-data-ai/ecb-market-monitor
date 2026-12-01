"""ECB market monitor: fetch public ECB data and build automated reports."""

from ecb_monitor.fetch import fetch_eur_fx_rate, fetch_series

__all__ = ["fetch_series", "fetch_eur_fx_rate"]
__version__ = "0.1.0"
