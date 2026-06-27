# AGENTS.md — tv-cli

Instructions for AI coding agents (Hermes, Claude Code, etc.) using this CLI.

## What this is

Zero-auth, token-efficient CLI for TradingView scanner data + Yahoo Finance
historical OHLCV + local backtesting engine. Stdlib-only, no pip required.

## Install

```bash
git clone https://github.com/lesterppo/tv-cli.git /tmp/tv-cli
cd /tmp/tv-cli && python3 tv-cli --install
```

Requires: Python 3.10+, network access.

## Agent Usage

### 1. File output (preferred) — ~12 tokens
```bash
tv-cli -o /tmp/quote.json quote AAPL MSFT
# → {"f": "/tmp/quote.json", "n": 3, "s": 450}
```

### 2. Daemon mode — amortize startup
```bash
tv-cli --serve &
printf '{"cmd":"quote","symbols":["AAPL"],"cols":"p"}\n{"cmd":"quit"}\n'
# → {"ok":true,"exit":0,"data":{...}}
```

### 3. Inline JSON — for small responses
```bash
tv-cli --json ta AAPL
```

### 4. Discovery
```bash
tv-cli --list-columns     # all column groups
tv-cli --list-templates   # all templates
tv-cli --list-indicators  # feature catalog
tv-cli --find bollinger   # search indicators
```

## Exit Codes
| Code | Meaning | Action |
|------|---------|--------|
| 0 | OK | Process normally |
| 1 | Error | Retry with backoff |
| 2 | No data | Try different params |
| 3 | Bad symbol | Verify via search |

## Backtesting Workflow
```bash
# 1. Screen candidates
tv-cli screen --sort change --order desc --limit 20

# 2. Backtest with risk management
tv-cli backtest AAPL --strategy sma_cross --range 2y --risk moderate --benchmark

# 3. Pipeline: screen + backtest + rank
tv-cli pipeline --strategy rsi_reversal --screen-limit 10 --top 5

# 4. Parameter sweep
tv-cli backtest NVDA --strategy sma_cross --sweep "fast=5,10,20;slow=30,50,100"
```

## Files
| File | Purpose |
|------|---------|
| `tv-cli` | Entrypoint + daemon |
| `core/network.py` | HTTP, rate limit, SQLite cache |
| `core/endpoints.py` | 3770 fields, columns, templates |
| `commands/query.py` | Market data + symbol cache |
| `commands/history.py` | Yahoo Finance OHLCV |
| `commands/backtest.py` | 11 indicators, 12 strategies, metrics |
| `commands/custom.py` | Expression language, param sweep |
| `commands/features.py` | Candles, premarket, sectors |
| `commands/pipeline.py` | Screen → history → backtest → rank |
| `utils/formatter.py` | Token-efficient output |

## Rate Limits
- 0.8s spacing, max 4 concurrent
- 60s TTL SQLite cache
- Symbol cache: `tv-cli --build-cache` (one-time, ~5s)

Built by Hermes Agent + Gemini Pro collaboration.
