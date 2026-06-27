"""
TradingView Agent CLI — command implementations.

All commands return (data: dict, exit_code: int).
Exit codes: 0=ok, 1=network/error, 2=no data for any symbol, 3=bad symbol(s).
"""

import sys
import json
import time
from pathlib import Path
from core.network import post, get
from core.endpoints import (
    get_url, get_columns, get_search_url, expand_symbol,
    STOCK_QUALITY, CRYPTO_QUALITY, resolve_columns,
    NON_STOCK_MARKETS, is_stock_market,
)

# ── Exit codes ────────────────────────────────────────────────────────────
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NO_DATA = 2
EXIT_BAD_SYMBOL = 3

# ── Local symbol cache (populated from metainfo) ──────────────────────────
_SYMBOL_CACHE: dict[str, str] = {}  # name -> exchange:symbol
_CACHE_FILE = Path.home() / ".tv_cli" / "symbols.json"
_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)


def _load_symbol_cache():
    """Load cached symbols from disk."""
    global _SYMBOL_CACHE
    if _SYMBOL_CACHE:
        return
    if _CACHE_FILE.exists():
        try:
            _SYMBOL_CACHE = json.loads(_CACHE_FILE.read_text())
        except Exception:
            pass


def _save_symbol_cache():
    """Persist symbol cache to disk."""
    _CACHE_FILE.write_text(json.dumps(_SYMBOL_CACHE, separators=(",", ":")))


def _build_symbol_cache(market: str = "america"):
    """Fetch top-volume symbols from scanner and cache locally for search."""
    global _SYMBOL_CACHE
    _load_symbol_cache()
    if _SYMBOL_CACHE:
        return  # Already populated

    print("[tv-cli] Building local symbol cache (one-time, ~5s)...", file=sys.stderr)
    try:
        url = get_url(market)
        cols = ["name", "description", "exchange"]
        filters = STOCK_QUALITY if market == "america" else None
        payload = {
            "symbols": {"query": {"types": []}},
            "columns": cols,
            "sort": {"sortBy": "volume", "sortOrder": "desc"},
            "range": [0, 5000],
        }
        if filters:
            payload["filter"] = filters
        result = post(url, payload, retries=2)

        for row in result.get("data", []):
            name = row["d"][0] if len(row["d"]) > 0 else ""
            desc = row["d"][1] if len(row["d"]) > 1 else ""
            sym = row["s"]
            if name:
                _SYMBOL_CACHE[name.lower()] = sym
            if desc and desc.lower() != name.lower():
                _SYMBOL_CACHE[desc.lower()] = sym

        _save_symbol_cache()
        print(f"[tv-cli] Cached {len(_SYMBOL_CACHE)} symbols", file=sys.stderr)
    except Exception as e:
        print(f"[tv-cli] Symbol cache build failed: {e}", file=sys.stderr)


def _validate_symbols(symbols: list[str]) -> list[str]:
    """Filter out empty/whitespace symbols with warnings."""
    clean = []
    for s in symbols:
        s = s.strip()
        if not s:
            print("[tv-cli] Skipping empty symbol", file=sys.stderr)
            continue
        clean.append(s)
    return clean


def _warn_market_mismatch(market: str, op: str):
    """Warn if operation doesn't apply to market type."""
    if not is_stock_market(market):
        print(f"[tv-cli] '{op}' on {market} market — fundamentals may be unavailable",
              file=sys.stderr)


def quote(symbols: list[str], market: str = "america",
          columns: str = "quote") -> tuple[dict, int]:
    """Fetch quote data. Returns (data, exit_code)."""
    symbols = _validate_symbols(symbols)
    if not symbols:
        return {"totalCount": 0, "data": []}, EXIT_NO_DATA

    url = get_url(market)
    cols = resolve_columns(columns)
    expanded = [expand_symbol(s, market) for s in symbols]
    payload = {
        "symbols": {"tickers": expanded},
        "columns": cols,
    }
    result = post(url, payload)

    # Track symbol status for exit code
    found = {r["s"] for r in result.get("data", [])}
    missing = []
    for s, exp in zip(symbols, expanded):
        if exp not in found:
            missing.append(s)
            print(f"[tv-cli] No data for '{s}' (resolved to {exp})",
                  file=sys.stderr)

    exit_code = EXIT_OK
    if missing and len(missing) == len(symbols):
        exit_code = EXIT_BAD_SYMBOL  # All symbols bad
    elif missing:
        exit_code = EXIT_BAD_SYMBOL  # Some symbols bad

    return result, exit_code


def ta(symbols: list[str], market: str = "america") -> tuple[dict, int]:
    """Fetch technical indicators."""
    _warn_market_mismatch(market, "ta")
    return quote(symbols, market, columns="ta")


def fund(symbols: list[str], market: str = "america") -> tuple[dict, int]:
    """Fetch fundamental data."""
    _warn_market_mismatch(market, "fund")
    return quote(symbols, market, columns="fund")


def screen(market: str = "america", sort_by: str = "volume",
           sort_order: str = "desc", limit: int = 10,
           quality: bool = True, columns: str = "sc") -> tuple[dict, int]:
    """Scan market with filters. Auto-selects quality filters per market."""
    url = get_url(market)
    cols = resolve_columns(columns)
    payload = {
        "symbols": {"query": {"types": []}},
        "columns": cols,
        "sort": {"sortBy": sort_by, "sortOrder": sort_order},
        "range": [0, limit],
    }

    if quality:
        from core.endpoints import get_quality_filters
        qf = get_quality_filters(market)
        if qf:
            payload["filter"] = qf

    result = post(url, payload)
    exit_code = EXIT_OK if result.get("totalCount", 0) > 0 else EXIT_NO_DATA
    return result, exit_code


def search(query: str, market: str = "america", limit: int = 10) -> tuple[dict, int]:
    """Search for symbols. Multi-strategy fallback chain."""
    query = query.strip()
    if not query:
        print("[tv-cli] Empty search query", file=sys.stderr)
        return {"totalCount": 0, "data": []}, EXIT_BAD_SYMBOL

    results = []

    # Strategy 1: Dedicated symbol-search endpoint
    try:
        url = get_search_url(query)
        raw = get(url, retries=1)
        if isinstance(raw, list):
            for r in raw[:limit]:
                sym = r.get("symbol", "")
                results.append({
                    "s": sym,
                    "d": [r.get("description", sym),
                          r.get("exchange", ""),
                          r.get("type", "")],
                })
    except Exception:
        pass

    # Strategy 2: Local symbol cache (fuzzy match)
    if not results:
        _load_symbol_cache()
        ql = query.lower()
        # Exact match
        for name, sym in _SYMBOL_CACHE.items():
            if name == ql:
                results.append({"s": sym,
                               "d": [name.upper(), sym.split(":")[0], "cached"]})
                break
        # Prefix/fuzzy match
        if not results:
            matches = [(name, sym) for name, sym in _SYMBOL_CACHE.items()
                       if ql in name]
            for name, sym in sorted(matches)[:limit]:
                results.append({"s": sym,
                               "d": [name.upper(), sym.split(":")[0], "cached"]})

    # Strategy 3: Scanner exact name filter
    if not results:
        try:
            url = get_url(market)
            cols = ["name", "exchange", "type"]
            payload = {
                "symbols": {"query": {"types": []}},
                "columns": cols,
                "filter": [{"left": "name", "operation": "equal",
                           "right": query.upper()}],
                "range": [0, limit],
            }
            raw = post(url, payload, retries=1)
            results = raw.get("data", [])
        except Exception:
            pass

    # Strategy 4: Ticker expansion (last resort)
    if not results:
        expanded = expand_symbol(query, market)
        print(f"[tv-cli] Search: trying ticker expansion '{query}' -> '{expanded}'",
              file=sys.stderr)
        results = [{"s": expanded,
                    "d": [query.upper(), expanded.split(":")[0], "expanded"]}]

    exit_code = EXIT_OK if results else EXIT_NO_DATA
    return {"totalCount": len(results), "data": results}, exit_code


def resolve(names: list[str]) -> tuple[dict, int]:
    """Map company/crypto names to TradingView tickers."""
    names = _validate_symbols(names)
    result = {}
    any_bad = False
    for name in names:
        data, code = search(name, limit=3)
        matches = [item["s"] if "s" in item else item.get("symbol", "")
                   for item in data.get("data", [])]
        if code != EXIT_OK:
            any_bad = True
        result[name] = matches
    data_out = [{"s": k, "d": v} for k, v in result.items()]
    exit_code = EXIT_BAD_SYMBOL if any_bad else EXIT_OK
    return {"totalCount": len(data_out), "data": data_out}, exit_code


def build_cache(market: str = "america") -> tuple[dict, int]:
    """Explicitly build the local symbol cache. Called by --build-cache."""
    global _SYMBOL_CACHE
    _SYMBOL_CACHE = {}
    if _CACHE_FILE.exists():
        _CACHE_FILE.unlink()
    _build_symbol_cache(market)
    count = len(_SYMBOL_CACHE)
    return {"totalCount": count, "data": [
        {"s": "cache", "d": [f"{count} symbols cached for {market}"]}
    ]}, EXIT_OK
