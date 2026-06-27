"""
TradingView endpoint definitions — URLs, columns, market paths, templates.
3,770 fields available. All verified working without authentication.
"""

import urllib.parse
import sys

# ── Market scanner URLs ───────────────────────────────────────────────────
MARKETS = {
    "america": "https://scanner.tradingview.com/america/scan",
    "crypto":  "https://scanner.tradingview.com/crypto/scan",
    "forex":   "https://scanner.tradingview.com/forex/scan",
    "europe":  "https://scanner.tradingview.com/europe/scan",
    "asia":    "https://scanner.tradingview.com/asia/scan",
}

NON_STOCK_MARKETS = {"crypto", "forex"}

# ── Core column groups ────────────────────────────────────────────────────
COLUMNS = {
    "quote": [
        "name", "close", "volume", "change",
        "high", "low", "open", "Recommend.All",
    ],
    "ta": [
        "name", "close",
        "RSI", "RSI[1]",
        "MACD.macd", "MACD.signal",
        "SMA20", "SMA50", "SMA200",
        "EMA20", "EMA50",
        "BB.lower", "BB.upper",
        "Stoch.K", "Stoch.D",
        "ATR",
    ],
    "fund": [
        "name", "close",
        "market_cap_basic",
        "price_earnings_ttm",
        "earnings_per_share_basic_ttm",
        "total_revenue_ttm",
        "debt_to_equity_fy",
        "dividend_yield_forward",
        "price_book_ratio",
        "return_on_equity",
    ],
    "full": [
        "name", "close", "volume", "change", "high", "low", "open",
        "RSI", "RSI[1]", "MACD.macd", "MACD.signal",
        "SMA20", "SMA50", "SMA200",
        "BB.lower", "BB.upper",
        "market_cap_basic", "price_earnings_ttm",
        "Recommend.All",
    ],
    # Shorthand groups
    "p":  ["name", "close", "change"],
    "tv": ["name", "close", "volume", "change"],
    "ti": ["name", "close", "RSI", "MACD.macd", "SMA20", "SMA50"],
    "fi": ["name", "market_cap_basic", "price_earnings_ttm", "debt_to_equity_fy"],
    "sc": ["name", "close", "volume", "change", "RSI", "Recommend.All"],
}

# ── New feature column groups ─────────────────────────────────────────────

# Premarket/postmarket
PREMARKET_COLS = [
    "name", "close",
    "premarket_open", "premarket_high", "premarket_low",
    "premarket_close", "premarket_volume",
    "premarket_change", "premarket_change_abs",
    "premarket_gap",
    "premarket_change_from_open", "premarket_change_from_open_abs",
]

POSTMARKET_COLS = [
    "name", "close",
    "postmarket_open", "postmarket_high", "postmarket_low",
    "postmarket_close", "postmarket_volume",
    "postmarket_change", "postmarket_change_abs",
]

# Sector/classification
CLASSIFICATION_COLS = [
    "name", "close", "sector", "industry", "market",
    "submarket", "type", "subtype", "niche", "category",
    "asset_class", "strategy", "focus", "brand",
]

# Performance (returns over various periods)
PERFORMANCE_COLS = [
    "name", "close",
    "Perf.W", "Perf.1M", "Perf.3M", "Perf.6M",
    "Perf.Y", "Perf.YTD", "Perf.3Y", "Perf.5Y", "Perf.All",
    "Perf.5D",
]

# Volatility & all-time stats
VOLATILITY_COLS = [
    "name", "close",
    "Volatility.D", "Volatility.W", "Volatility.M",
    "price_52_week_high", "price_52_week_low",
    "all_time_high", "all_time_low",
    "all_time_high_day", "all_time_low_day",
]

# Volume & liquidity
LIQUIDITY_COLS = [
    "name", "close", "volume",
    "average_volume", "relative_volume",
    "premarket_volume", "postmarket_volume",
]

# ── Candle patterns (440 available!) ─────────────────────────────────────
# All unique candle pattern base names (without |timeframe suffix)
CANDLE_PATTERNS = [
    "Candle.3BlackCrows", "Candle.3WhiteSoldiers",
    "Candle.AbandonedBaby.Bearish", "Candle.AbandonedBaby.Bullish",
    "Candle.DarkCloudCover.Bearish",
    "Candle.Doji", "Candle.Doji.Dragonfly", "Candle.Doji.Gravestone",
    "Candle.DojiStar.Bearish", "Candle.DojiStar.Bullish",
    "Candle.DownsideTasukiGap.Bearish",
    "Candle.Engulfing.Bearish", "Candle.Engulfing.Bullish",
    "Candle.EveningDojiStar.Bearish", "Candle.EveningStar",
    "Candle.FallingThreeMethods.Bearish", "Candle.FallingWindow.Bearish",
    "Candle.Hammer", "Candle.HangingMan",
    "Candle.Harami.Bearish", "Candle.Harami.Bullish",
    "Candle.HaramiCross.Bearish", "Candle.HaramiCross.Bullish",
    "Candle.InvertedHammer",
    "Candle.Kicking.Bearish", "Candle.Kicking.Bullish",
    "Candle.LongShadow.Lower", "Candle.LongShadow.Upper",
    "Candle.Marubozu.Black", "Candle.Marubozu.White",
    "Candle.MorningDojiStar.Bullish", "Candle.MorningStar",
    "Candle.OnNeck.Bearish", "Candle.Piercing.Bullish",
    "Candle.RisingThreeMethods.Bullish", "Candle.RisingWindow.Bullish",
    "Candle.ShootingStar",
    "Candle.SpinningTop.Black", "Candle.SpinningTop.White",
    "Candle.TriStar.Bearish", "Candle.TriStar.Bullish",
    "Candle.TweezerTop.Bearish", "Candle.TweezerTop.Bullish",
    "Candle.UpsideGapTwoCrows.Bearish",
]

# ── Multi-timeframe indicator maps ───────────────────────────────────────
TIMEFRAMES = {
    "1": "1 min",
    "5": "5 min",
    "15": "15 min",
    "30": "30 min",
    "60": "1 hour",
    "120": "2 hour",
    "240": "4 hour",
    "1W": "1 week",
    "1M": "1 month",
}

# Build multi-TF column names: INDICATOR|TIMEFRAME
def mtf_columns(base_indicators: list[str], timeframes: list[str]) -> list[str]:
    """Generate multi-timeframe column names."""
    cols = ["name", "close"]
    for ind in base_indicators:
        for tf in timeframes:
            cols.append(f"{ind}|{tf}")
    return cols


# ── Quality filters ──────────────────────────────────────────────────────
STOCK_QUALITY = [
    {"left": "is_primary", "operation": "equal", "right": True},
    {"left": "type", "operation": "in_range", "right": ["stock", "dr"]},
    {"left": "exchange", "operation": "in_range", "right": ["AMEX", "NASDAQ", "NYSE"]},
    {"left": "volume", "operation": "greater", "right": 1000000},
    {"left": "close", "operation": "greater", "right": 5.00},
]

CRYPTO_QUALITY = [
    {"left": "exchange", "operation": "in_range",
     "right": ["BINANCE", "COINBASE", "KRAKEN", "BITSTAMP", "GEMINI", "OKX", "BYBIT"]},
    {"left": "volume", "operation": "greater", "right": 100000},
    {"left": "close", "operation": "greater", "right": 0.000001},
]

QUALITY_FILTERS = STOCK_QUALITY

# ── Templates ─────────────────────────────────────────────────────────────
TEMPLATES = {
    "momentum": ["RSI", "RSI[1]", "MACD.macd", "MACD.signal", "Stoch.K", "Stoch.D"],
    "trend": ["SMA20", "SMA50", "SMA200", "EMA20", "EMA50"],
    "volatility": ["BB.lower", "BB.upper", "ATR"],
    "value": ["market_cap_basic", "price_earnings_ttm", "price_book_ratio",
              "dividend_yield_forward", "earnings_per_share_basic_ttm"],
    "income": ["total_revenue_ttm", "debt_to_equity_fy", "return_on_equity"],
    "all_ta": ["RSI", "RSI[1]", "MACD.macd", "MACD.signal",
               "SMA20", "SMA50", "SMA200", "EMA20", "EMA50",
               "BB.lower", "BB.upper", "Stoch.K", "Stoch.D", "ATR"],
    "perf": ["Perf.W", "Perf.1M", "Perf.3M", "Perf.6M", "Perf.Y", "Perf.YTD",
             "Perf.3Y", "Perf.5Y", "Perf.All"],
    "vol": ["Volatility.D", "Volatility.W", "Volatility.M",
            "price_52_week_high", "price_52_week_low"],
    "liq": ["average_volume", "relative_volume"],
    "premarket": ["premarket_open", "premarket_high", "premarket_low",
                  "premarket_close", "premarket_volume", "premarket_change",
                  "premarket_gap"],
    "postmarket": ["postmarket_open", "postmarket_high", "postmarket_low",
                   "postmarket_close", "postmarket_volume", "postmarket_change"],
}

# ── Symbol helpers ────────────────────────────────────────────────────────
_CRYPTO_BASES = {"BTC", "ETH", "SOL", "XRP", "ADA", "DOGE", "DOT", "LTC",
                 "LINK", "BNB", "AVAX", "MATIC", "UNI", "ATOM", "ETC"}


def get_url(market: str = "america") -> str:
    m = market.lower()
    if m not in MARKETS:
        print(f"[tv-cli] Unknown market '{market}', falling back to 'america'",
              file=sys.stderr)
        m = "america"
    return MARKETS[m]


def get_columns(group: str = "quote") -> list:
    return COLUMNS.get(group.lower(), COLUMNS["quote"])


def get_quality_filters(market: str) -> list | None:
    m = market.lower()
    if m in NON_STOCK_MARKETS:
        if m == "crypto":
            return CRYPTO_QUALITY
        return None
    return STOCK_QUALITY


def get_search_url(query: str) -> str:
    encoded = urllib.parse.quote(query)
    return (f"https://symbol-search.tradingview.com/symbol_search/v3/?"
            f"text={encoded}&hl=1&lang=en&domain=production")


def expand_symbol(raw: str, market: str = "america") -> str:
    raw = raw.strip().upper()
    if not raw or ":" in raw:
        return raw
    if market == "crypto":
        if raw.endswith("USDT") or raw.endswith("USD"):
            return f"BINANCE:{raw}"
        if raw in _CRYPTO_BASES:
            return f"BINANCE:{raw}USDT"
        return f"BINANCE:{raw}"
    if market == "forex":
        return f"FX:{raw}"
    return f"NASDAQ:{raw}"


def resolve_columns(spec: str) -> list:
    """Resolve column spec: group, template, comma-separated, or feature group."""
    spec = spec.strip()
    if not spec:
        return COLUMNS["quote"]
    if "," in spec:
        return [f.strip() for f in spec.split(",") if f.strip()]

    spec_lower = spec.lower()

    # Feature group shortcuts
    if spec_lower == "candles":
        return ["name", "close"] + [f"{p}" for p in CANDLE_PATTERNS]
    if spec_lower == "premarket":
        return PREMARKET_COLS
    if spec_lower == "postmarket":
        return POSTMARKET_COLS
    if spec_lower == "class" or spec_lower == "sectors":
        return CLASSIFICATION_COLS
    if spec_lower == "perf":
        return PERFORMANCE_COLS
    if spec_lower == "volatility":
        return VOLATILITY_COLS
    if spec_lower == "liquidity":
        return LIQUIDITY_COLS

    # Templates
    if spec_lower in TEMPLATES:
        return ["name", "close"] + TEMPLATES[spec_lower]

    # Column groups
    if spec_lower in COLUMNS:
        return COLUMNS[spec_lower]

    # Unknown
    print(f"[tv-cli] Unknown column spec '{spec}', using 'quote'", file=sys.stderr)
    return COLUMNS["quote"]


def is_stock_market(market: str) -> bool:
    return market.lower() not in NON_STOCK_MARKETS


def find_indicator(query: str) -> list[str]:
    """Search for indicator/column names matching query. Useful for discovery."""
    all_cols = set()
    for v in COLUMNS.values():
        all_cols.update(v)
    for v in TEMPLATES.values():
        all_cols.update(v)
    all_cols.update(CANDLE_PATTERNS)
    all_cols.update(PREMARKET_COLS)
    all_cols.update(POSTMARKET_COLS)
    all_cols.update(CLASSIFICATION_COLS)
    all_cols.update(PERFORMANCE_COLS)
    all_cols.update(VOLATILITY_COLS)
    all_cols.update(LIQUIDITY_COLS)

    q = query.lower()
    matches = sorted(c for c in all_cols if q in c.lower())
    return matches
