# tv-cli — AI-Native TradingView + Backtesting CLI

Token-efficient, zero-auth CLI for market data, screening, and strategy backtesting.
Built for AI coding agents. Stdlib-only Python — zero pip dependencies.

## Quick Start

```bash
git clone https://github.com/lesterppo/tv-cli.git
cd tv-cli && python3 tv-cli --install   # symlinks to ~/.local/bin/
```

## Commands

### Market Data (TradingView scanner — free, no auth)
```
tv-cli quote AAPL MSFT NVDA          # Price, volume, change
tv-cli ta AAPL --cols momentum       # Technical indicators
tv-cli fund AAPL MSFT                # Fundamentals (P/E, MCap, revenue)
tv-cli screen --limit 10             # Top volume stocks
tv-cli screen --sort change          # Top gainers
tv-cli candles NVDA                  # 440 candle patterns
tv-cli premarket AAPL                # Pre-market data
tv-cli sectors --limit 20            # Sector heatmap
tv-cli search tesla                  # Symbol lookup
tv-cli resolve Apple Microsoft       # Names → tickers
```

### Historical Data (Yahoo Finance — free, no auth)
```
tv-cli history AAPL --range 2y                         # Daily OHLCV
tv-cli history AAPL --range 5y --interval 1wk           # Weekly
tv-cli history AAPL --range 1mo --compact-close         # Close-only
```

### Backtesting (12 strategies)
```
tv-cli backtest AAPL --strategy sma_cross --range 2y
tv-cli backtest NVDA --strategy supertrend --benchmark
tv-cli backtest AAPL --strategy rsi_reversal --risk conservative
tv-cli backtest AAPL --rule "rsi(14) < 30 AND adx(14) > 25" --exit "rsi(14) > 70"
```

### Pipeline (screen → backtest → rank)
```
tv-cli pipeline --strategy sma_cross --screen-limit 10 --top 5
```

### Custom Strategies
```bash
# Expression language (16 indicators)
tv-cli backtest AAPL \
  --rule "close > donchian_upper(20) AND adx(14) > 25" \
  --exit "close < keltner_lower(20,2) OR atr(14) > close*0.03" \
  --stop-loss 5 --take-profit 20

# Python file
tv-cli backtest AAPL --custom ./my_strategy.py

# Parameter sweep
tv-cli backtest NVDA --strategy sma_cross --sweep "fast=5,10,20;slow=30,50,100"
```

## 12 Strategies

| Strategy | Type | Best Market |
|----------|------|-------------|
| `sma_cross` | MA crossover | Trending |
| `ema_cross` | EMA crossover | Faster reacting |
| `rsi_reversal` | Oversold/overbought | Mean reversion |
| `macd_cross` | MACD histogram | Momentum |
| `bb_squeeze` | Bollinger Band | Range breakouts |
| `donchian_breakout` | Price channel breakout | Trend following |
| `adx_trend` | ADX + MA filter | Strong trends |
| `supertrend` | ATR-based trend | Volatile markets |
| `keltner_reversal` | Keltner Channel | Mean reversion |
| `vwma_cross` | Volume-weighted MA | Volume confirmed |
| `triple_ema` | 3-EMA ribbon | Trend strength |
| Custom | Expression/Python | Anything |

## Risk Management

```bash
--stop-loss 5          # Fixed 5% stop loss
--take-profit 15       # Fixed 15% take profit
--trailing-stop 3      # 3x ATR trailing stop
--max-hold 20          # Max 20 bars hold time
--position-pct 50      # 50% position sizing
--risk conservative    # Preset: 3% stop, 25% position
--risk aggressive      # Preset: 2x ATR trail, 100% position
```

## Markets

`--market america` (default), `crypto`, `forex`, `europe`, `asia`

## Token Efficiency (AI agent optimized)

| Mode | Tokens |
|------|--------|
| `-o data.json` (pointer) | ~12 |
| Compact default | ~25 |
| `--json` inline | ~50 |
| Daemon mode (`--serve`) | 0ms startup |

## Architecture

```
tv-cli/
├── tv-cli                  # Main entrypoint + daemon
├── core/
│   ├── network.py          # HTTP, SQLite cache, rate limiting
│   └── endpoints.py        # 3,770 fields, columns, templates
├── commands/
│   ├── query.py            # quote, ta, fund, screen, search, resolve
│   ├── history.py          # Yahoo Finance OHLCV
│   ├── backtest.py         # 11 indicators, 12 strategies, metrics
│   ├── custom.py           # Expression engine, param sweep
│   ├── features.py         # candles, premarket, sectors, macro
│   └── pipeline.py         # screen → history → backtest → rank
└── utils/
    └── formatter.py        # Token-efficient output
```

Zero dependencies beyond Python 3.10+ stdlib.
