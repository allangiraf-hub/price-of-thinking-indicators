"""FRED series via the keyless fredgraph.csv endpoint.

FRED sometimes refuses requests from GitHub's servers (HTTP 403, as on 21 Dec 2026).
The request is retried; if it still fails, the last saved copy in data/fred/ is used, so
one blocked context source cannot stop the four indicators from being refreshed.
"""
from __future__ import annotations

import io
import time

import pandas as pd
import requests

from .config import DATA

CACHE = DATA / "fred"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; price-of-thinking-indicators/0.1; +https://indicators.priceofthinking.com)",
    "Accept": "text/csv,*/*",
}


def _parse(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text))
    df.columns = ["date", "value"]
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.dropna()


def fred_series(series_id: str, attempts: int = 3) -> pd.DataFrame:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    saved = CACHE / f"{series_id}.csv"
    last: Exception | None = None
    for i in range(attempts):
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            r.raise_for_status()
            df = _parse(r.text)
            CACHE.mkdir(parents=True, exist_ok=True)
            df.to_csv(saved, index=False)
            return df
        except Exception as e:  # noqa: BLE001 - retried, then the saved copy, then raised
            last = e
            if i + 1 < attempts:
                time.sleep(3 * (i + 1))
    if saved.exists():
        print(f"FRED {series_id} unreachable ({last}); using the saved copy")
        return _parse(saved.read_text())
    raise RuntimeError(f"FRED fetch failed for {series_id} after {attempts} attempts") from last
