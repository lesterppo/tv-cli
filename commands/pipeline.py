"""
Pipeline: screen → history → backtest → rank.

Connects TradingView scanner (candidate discovery) with Yahoo Finance 
(historical data) and local backtesting engine.
"""

import json
import sys
import time
from pathlib import Path

from commands.query import screen as tv_screen
from commands.history import history as yf_history
from commands.backtest import backtest, STRATEGIES, STRATEGY_PARAMS


def pipeline(market: str = "america",
             strategy: str = "sma_cross",
             screen_sort: str = "volume",
             screen_limit: int = 10,
             history_range: str = "1y",
             params: dict = None,
             top_n: int = 5) -> dict:
    """Full pipeline: screen market → fetch history → backtest → rank results.

    Returns:
        {"pipeline": {config}, "candidates": [...], "results": [...]}
    """
    print(f"[pipeline] Step 1/3: Screening {market} (sort={screen_sort}, limit={screen_limit})...",
          file=sys.stderr)
    screen_data, _ = tv_screen(market=market, sort_by=screen_sort,
                               sort_order="desc", limit=screen_limit,
                               quality=True, columns="sc")
    candidates = []
    for row in screen_data.get("data", []):
        candidates.append({
            "symbol": row["s"],
            "name": row["d"][0],
            "close": row["d"][1],
            "volume": row["d"][2],
            "change": row["d"][3],
        })

    if not candidates:
        print("[pipeline] No candidates found", file=sys.stderr)
        return {"pipeline": {"strategy": strategy, "market": market},
                "candidates": [], "results": []}

    print(f"[pipeline] Found {len(candidates)} candidates", file=sys.stderr)

    # Step 2: Fetch history for each candidate
    print(f"[pipeline] Step 2/3: Fetching {history_range} history for each candidate...",
          file=sys.stderr)
    results = []
    for i, c in enumerate(candidates):
        sym = c["symbol"]
        print(f"[pipeline]   [{i+1}/{len(candidates)}] {sym}...",
              file=sys.stderr)
        try:
            hist_data = yf_history([sym], range_str=history_range,
                                   interval="1d", market=market)
            if hist_data["totalCount"] < 20:
                print(f"[pipeline]   {sym}: insufficient data ({hist_data['totalCount']} bars)",
                      file=sys.stderr)
                continue

            # Step 3: Backtest
            bt_result = backtest(hist_data, strategy, params)
            summary = bt_result.summary()
            summary["symbol"] = sym
            summary["name"] = c["name"]
            summary["bars"] = hist_data["totalCount"]
            results.append(summary)

        except Exception as e:
            print(f"[pipeline]   {sym}: FAILED — {e}", file=sys.stderr)

    # Rank by total return
    results.sort(key=lambda r: r["total_return"], reverse=True)

    print(f"[pipeline] Step 3/3: Ranked {len(results)} results",
          file=sys.stderr)

    # Print summary table
    print(f"\n{'Symbol':<18s} {'Name':<12s} {'Return':>8s} {'Sharpe':>7s} "
          f"{'DD%':>6s} {'Win%':>6s} {'Trades':>6s} {'PF':>5s}",
          file=sys.stderr)
    print("-" * 75, file=sys.stderr)
    for r in results[:top_n]:
        print(f"{r['symbol']:<18s} {r.get('name','')[:12]:<12s} "
              f"{r['total_return']:>+7.1f}% {r['sharpe']:>6.2f} "
              f"{r['max_drawdown']:>5.1f}% {r['win_rate']:>5.1f}% "
              f"{r['closed_trades']:>5d}  {r['profit_factor']:>4.1f}",
              file=sys.stderr)

    return {
        "pipeline": {
            "strategy": strategy,
            "market": market,
            "screen_sort": screen_sort,
            "screen_limit": screen_limit,
            "history_range": history_range,
        },
        "candidates": candidates,
        "results": results[:top_n],
    }


def single_backtest(symbol: str, strategy: str = "sma_cross",
                    history_range: str = "2y",
                    params: dict = None,
                    market: str = "america",
                    risk_config: dict = None) -> dict:
    """Backtest a single symbol. Fetch history + run strategy."""
    print(f"[backtest] Fetching {history_range} history for {symbol}...",
          file=sys.stderr)
    hist_data = yf_history([symbol], range_str=history_range,
                           interval="1d", market=market)
    if hist_data["totalCount"] < 20:
        return {"error": f"Insufficient data: {hist_data['totalCount']} bars"}

    print(f"[backtest] Running {strategy} strategy...", file=sys.stderr)
    from commands.backtest import backtest as run_bt
    result = run_bt(hist_data, strategy, params)
    summary = result.summary()
    summary["symbol"] = symbol
    summary["bars"] = hist_data["totalCount"]

    # Show trades
    print(f"\n{symbol} — {strategy} ({hist_data['totalCount']} bars)",
          file=sys.stderr)
    print(f"  Return: {summary['total_return']:+.1f}%  "
          f"Sharpe: {summary['sharpe']:.2f}  "
          f"MaxDD: {summary['max_drawdown']:.1f}%",
          file=sys.stderr)
    print(f"  Win rate: {summary['win_rate']:.0f}%  "
          f"Profit factor: {summary['profit_factor']:.1f}  "
          f"Trades: {summary['closed_trades']}",
          file=sys.stderr)
    if result.trades:
        print(f"  Recent trades:", file=sys.stderr)
        for t in result.trades[-5:]:
            entry = t.entry_date
            ex = t.exit_date or "open"
            pnl = f"{t.pnl_pct:+.1f}%" if t.pnl_pct else "open"
            print(f"    {entry} → {ex}  {pnl}", file=sys.stderr)

    return summary
