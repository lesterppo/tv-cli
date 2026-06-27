"""
Historical OHLCV data via Yahoo Finance (free, no auth).

Token-efficient output: positional arrays, same format as scanner responses.
Supports: stocks, crypto, forex. Multiple timeframes.
"""

import json
import urllib.request
import urllib.error
import time
from datetime import datetime
from pathlib import Path
from core.network import _enforce_rate_limit, _semaphore

YAHOO_CHART = "https://query1.finance.yahoo.com/v8/finance/chart"

# Valid ranges and intervals
INTERVALS = {"1d", "1wk", "1mo"}
RANGES = {"1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "max"}


def _yahoo_symbol(raw: str, market: str = "america") -> str:
    """Convert TradingView-style symbol to Yahoo Finance format."""
    raw = raw.strip().upper()
    if ":" in raw:
        exchange, symbol = raw.split(":", 1)
        exchange = exchange.upper()
        # Crypto
        if exchange == "BINANCE":
            return f"{symbol}-USD"
        if exchange == "COINBASE":
            return f"{symbol}-USD"
        # Forex
        if exchange in ("FX", "OANDA"):
            return f"{symbol}=X"
        # International
        if exchange == "LSE":
            return f"{symbol}.L"
        if exchange == "TSE":
            return f"{symbol}.T"
        if exchange == "HKEX":
            return f"{symbol}.HK"
        # US exchanges — just the symbol
        return symbol
    return raw


def _parse_timestamp(ts: int) -> str:
    """Unix timestamp to YYYY-MM-DD."""
    return datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d")


def history(symbols: list[str], range_str: str = "1mo",
            interval: str = "1d", market: str = "america") -> dict:
    """Fetch historical OHLCV data from Yahoo Finance.

    Returns scanner-compatible format:
      {"totalCount": N_bars, "data": [
        {"s": "AAPL", "d": [date, open, high, low, close, volume]},
        ...
      ]}

    Args:
        symbols: list of tickers (e.g. ["AAPL", "MSFT"])
        range_str: 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, max
        interval: 1d, 1wk, 1mo
        market: america, crypto, forex
    """
    if range_str not in RANGES:
        range_str = "1mo"
    if interval not in INTERVALS:
        interval = "1d"

    results = []
    for raw in symbols:
        raw = raw.strip()
        if not raw:
            continue
        ysym = _yahoo_symbol(raw, market)

        url = f"{YAHOO_CHART}/{ysym}?range={range_str}&interval={interval}"
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)",
            "Accept": "application/json",
        })

        with _semaphore:
            _enforce_rate_limit()
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        data = json.loads(resp.read())
                    break
                except (urllib.error.HTTPError, urllib.error.URLError,
                        ConnectionError, TimeoutError) as e:
                    if attempt == 2:
                        raise RuntimeError(
                            f"Yahoo Finance failed for {ysym}: {e}")
                    time.sleep(2 ** attempt)

        chart = data["chart"]["result"][0]
        quotes = chart["indicators"]["quote"][0]
        timestamps = chart["timestamp"]

        # Build OHLCV bars as positional arrays
        bars = []
        for i, ts in enumerate(timestamps):
            o = quotes["open"][i]
            h = quotes["high"][i]
            l = quotes["low"][i]
            c = quotes["close"][i]
            v = quotes["volume"][i]
            # Skip incomplete bars
            if o is None or c is None:
                continue
            bars.append({
                "s": raw,
                "d": [
                    _parse_timestamp(ts),
                    round(o, 4),
                    round(h, 4),
                    round(l, 4),
                    round(c, 4),
                    v or 0,
                ],
            })

        results.extend(bars)

    return {"totalCount": len(results), "data": results}


def history_compact(symbols: list[str], range_str: str = "1mo",
                    interval: str = "1d",
                    market: str = "america") -> dict:
    """Fetch OHLCV and return just close prices as a flat array.
    
    Token-optimized for AI agents that only need close prices.
    Returns: {"symbol": "AAPL", "range": "1mo", "interval": "1d",
              "dates": [...], "closes": [...], "volumes": [...]}
    """
    data = history(symbols, range_str, interval, market)
    result = {
        "symbol": symbols[0] if symbols else "",
        "range": range_str,
        "interval": interval,
        "dates": [],
        "closes": [],
        "volumes": [],
    }
    for bar in data["data"]:
        d = bar["d"]
        result["dates"].append(d[0])
        result["closes"].append(d[4])  # close at index 4
        result["volumes"].append(d[5])
    return result
