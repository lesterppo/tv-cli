"""
Extended feature commands: candles, premarket, sectors, macro, find.
"""

import sys
from core.network import post
from core.endpoints import (
    get_url, expand_symbol, resolve_columns,
    CANDLE_PATTERNS, PREMARKET_COLS, POSTMARKET_COLS,
    CLASSIFICATION_COLS, PERFORMANCE_COLS, VOLATILITY_COLS,
    LIQUIDITY_COLS, find_indicator,
)


def _validate_symbols(symbols: list[str]) -> list[str]:
    clean = []
    for s in symbols:
        s = s.strip()
        if not s:
            print("[tv-cli] Skipping empty symbol", file=sys.stderr)
            continue
        clean.append(s)
    return clean


def candles(symbols: list[str], market: str = "america") -> tuple[dict, int]:
    """Detect which candle patterns are currently active for symbols.
    
    Returns only patterns that have triggered (value = 1), 
    with their names and which timeframe they triggered on.
    """
    symbols = _validate_symbols(symbols)
    if not symbols:
        return {"totalCount": 0, "data": []}, 2

    url = get_url(market)
    expanded = [expand_symbol(s, market) for s in symbols]
    cols = ["name", "close"] + CANDLE_PATTERNS
    payload = {
        "symbols": {"tickers": expanded},
        "columns": cols,
    }
    result = post(url, payload)

    # Filter: only show triggered patterns (value != 0 and not null)
    active_results = []
    for row in result.get("data", []):
        sym = row["s"]
        vals = row["d"]
        name = vals[0]
        close_val = vals[1] if len(vals) > 1 else None
        triggered = []
        for i, pattern in enumerate(CANDLE_PATTERNS):
            idx = 2 + i
            if idx < len(vals) and vals[idx] is not None and vals[idx] != 0:
                # Extract readable pattern name
                short = pattern.replace("Candle.", "")
                triggered.append({"pattern": short, "value": vals[idx]})
        if triggered:
            active_results.append({
                "s": sym,
                "d": [name, close_val, triggered],
            })

    exit_code = 0 if active_results else 2
    return {"totalCount": len(active_results), "data": active_results}, exit_code


def premarket(symbols: list[str], market: str = "america") -> tuple[dict, int]:
    """Get premarket data for symbols."""
    symbols = _validate_symbols(symbols)
    if not symbols:
        return {"totalCount": 0, "data": []}, 2

    url = get_url(market)
    expanded = [expand_symbol(s, market) for s in symbols]
    cols = PREMARKET_COLS
    payload = {
        "symbols": {"tickers": expanded},
        "columns": cols,
    }
    result = post(url, payload)

    from commands.query import EXIT_OK, EXIT_NO_DATA
    exit_code = EXIT_OK if result.get("totalCount", 0) > 0 else EXIT_NO_DATA
    return result, exit_code


def postmarket(symbols: list[str], market: str = "america") -> tuple[dict, int]:
    """Get postmarket/after-hours data for symbols."""
    symbols = _validate_symbols(symbols)
    if not symbols:
        return {"totalCount": 0, "data": []}, 2

    url = get_url(market)
    expanded = [expand_symbol(s, market) for s in symbols]
    cols = POSTMARKET_COLS
    payload = {
        "symbols": {"tickers": expanded},
        "columns": cols,
    }
    result = post(url, payload)

    from commands.query import EXIT_OK, EXIT_NO_DATA
    exit_code = EXIT_OK if result.get("totalCount", 0) > 0 else EXIT_NO_DATA
    return result, exit_code


def sectors(market: str = "america", limit: int = 20) -> tuple[dict, int]:
    """Get sector/industry classification for top stocks.
    
    Use --cols class with screen to get sector data for all screened stocks.
    """
    url = get_url(market)
    cols = CLASSIFICATION_COLS
    payload = {
        "symbols": {"query": {"types": []}},
        "columns": cols,
        "sort": {"sortBy": "volume", "sortOrder": "desc"},
        "range": [0, limit],
    }
    # Apply stock quality filters
    from core.endpoints import get_quality_filters
    qf = get_quality_filters(market)
    if qf:
        payload["filter"] = qf

    result = post(url, payload)

    # Group by sector for heatmap
    sector_groups = {}
    for row in result.get("data", []):
        d = row["d"]
        sector = d[2] if len(d) > 2 and d[2] else "Unknown"
        industry = d[3] if len(d) > 3 and d[3] else "Unknown"
        key = f"{sector} / {industry}"
        if key not in sector_groups:
            sector_groups[key] = []
        sector_groups[key].append({"s": row["s"], "name": d[0], "close": d[1]})

    data = [{"s": k, "d": [len(v), sum(x["close"] or 0 for x in v) / max(len(v), 1),
                            [x["s"] for x in v[:5]]]}
            for k, v in sorted(sector_groups.items(), key=lambda x: -len(x[1]))]

    from commands.query import EXIT_OK, EXIT_NO_DATA
    exit_code = EXIT_OK if data else EXIT_NO_DATA
    return {"totalCount": len(data), "data": data}, exit_code


def macro(indicators: list[str] = None) -> tuple[dict, int]:
    """Fetch US economic indicators from TradingView ECONOMICS: exchange.
    
    Common indicators: USINTR (interest rate), USIRYY (inflation YoY),
    USGDP, USUNR (unemployment), USM2, USCPI, USPPI, USBOP (balance of payments),
    USINTR (Fed funds rate), USIRYY (CPI YoY), USGDP (GDP), USUNR (unemployment).
    
    Uses the scanner to query ECONOMICS: prefixed symbols.
    """
    if not indicators:
        indicators = ["USINTR", "USIRYY", "USGDP", "USUNR", "USM2", "USCPI"]

    url = get_url("america")
    cols = ["name", "close", "change"]
    expanded = [f"ECONOMICS:{i.upper()}" for i in indicators]
    payload = {
        "symbols": {"tickers": expanded},
        "columns": cols,
    }
    result = post(url, payload)

    from commands.query import EXIT_OK, EXIT_NO_DATA
    exit_code = EXIT_OK if result.get("totalCount", 0) > 0 else EXIT_NO_DATA
    return result, exit_code


def cmd_find(query: str) -> tuple[dict, int]:
    """Search for available indicator/column names matching query."""
    matches = find_indicator(query)
    data = [{"s": "indicator", "d": [m]} for m in matches[:50]]
    from commands.query import EXIT_OK, EXIT_NO_DATA
    exit_code = EXIT_OK if matches else EXIT_NO_DATA
    return {"totalCount": len(data), "data": data}, exit_code
