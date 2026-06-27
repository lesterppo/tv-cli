"""
Custom strategy support: expression-based rules, Python file loading, param sweep.

Expression syntax for --rule/--exit:
  indicator(period) operator value
  indicator(period) operator indicator(period)

Available indicators:
  close, open, high, low, volume
  sma(N), ema(N), rsi(N), vwma(N)
  macd_hist(F,S,Sig), macd_line(F,S,Sig)
  bb_upper(P,SD), bb_lower(P,SD), bb_mid(P)
  atr(N), adx(N)
  donchian_upper(N), donchian_lower(N)
  keltner_upper(N,M), keltner_lower(N,M)
  stoch_k(N,D), stoch_d(N,D)
  sma_vol(N)

Operators: <, >, <=, >=, ==, !=
Connectives: AND, OR
"""

import re, operator, math, itertools
from pathlib import Path
from commands.backtest import (
    sma, ema, rsi, macd, bollinger, atr, stoch, adx,
    donchian, keltner, vwma, _run_strategy, BacktestResult, STRATEGIES,
)

OPS = {'>=':operator.ge,'<=':operator.le,'!=':operator.ne,'==':operator.eq,
       '>':operator.gt,'<':operator.lt}

def _eval_expr(expr, closes, opens, highs, lows, volumes, idx):
    expr = expr.strip()
    if not expr: return False
    if ' AND ' in expr:
        return all(_eval_simple(p,closes,opens,highs,lows,volumes,idx) for p in expr.split(' AND '))
    if ' OR ' in expr:
        return any(_eval_simple(p,closes,opens,highs,lows,volumes,idx) for p in expr.split(' OR '))
    return _eval_simple(expr,closes,opens,highs,lows,volumes,idx)

def _eval_simple(expr, closes, opens, highs, lows, volumes, idx):
    for os,of in OPS.items():
        if os in expr:
            l,r = expr.split(os,1)
            lv=_resolve(l.strip(),closes,opens,highs,lows,volumes,idx)
            rv=_resolve(r.strip(),closes,opens,highs,lows,volumes,idx)
            if lv is None or rv is None: return False
            return of(lv,rv)
    return False

def _resolve(token, closes, opens, highs, lows, volumes, idx):
    token = token.strip()
    try: return float(token)
    except ValueError: pass

    if token=='close': return closes[idx] if idx<len(closes) else None
    if token=='open': return opens[idx] if idx<len(opens) else None
    if token=='high': return highs[idx] if idx<len(highs) else None
    if token=='low': return lows[idx] if idx<len(lows) else None
    if token=='volume': return volumes[idx] if idx<len(volumes) else None

    m=re.match(r'sma\((\d+)\)',token)
    if m: v=sma(closes,int(m.group(1)));return v[idx] if idx<len(v) else None
    m=re.match(r'ema\((\d+)\)',token)
    if m: v=ema(closes,int(m.group(1)));return v[idx] if idx<len(v) else None
    m=re.match(r'rsi\((\d+)\)',token)
    if m: v=rsi(closes,int(m.group(1)));return v[idx] if idx<len(v) else None
    m=re.match(r'vwma\((\d+)\)',token)
    if m: v=vwma(closes,volumes,int(m.group(1)));return v[idx] if idx<len(v) else None

    m=re.match(r'macd_hist\((\d+),(\d+),(\d+)\)',token)
    if m: _,_,h=macd(closes,int(m.group(1)),int(m.group(2)),int(m.group(3)));return h[idx] if idx<len(h) else None
    m=re.match(r'macd_line\((\d+),(\d+),(\d+)\)',token)
    if m: l,_,_=macd(closes,int(m.group(1)),int(m.group(2)),int(m.group(3)));return l[idx] if idx<len(l) else None

    m=re.match(r'bb_upper\((\d+),?(\d*\.?\d*)\)',token)
    if m: _,u,_=bollinger(closes,int(m.group(1)),float(m.group(2) or 2));return u[idx] if idx<len(u) else None
    m=re.match(r'bb_lower\((\d+),?(\d*\.?\d*)\)',token)
    if m: _,_,l=bollinger(closes,int(m.group(1)),float(m.group(2) or 2));return l[idx] if idx<len(l) else None
    m=re.match(r'bb_mid\((\d+)\)',token)
    if m: m_,_,_=bollinger(closes,int(m.group(1)),2.0);return m_[idx] if idx<len(m_) else None

    m=re.match(r'atr\((\d+)\)',token)
    if m: v=atr(highs,lows,closes,int(m.group(1)));return v[idx] if idx<len(v) else None
    m=re.match(r'adx\((\d+)\)',token)
    if m: v=adx(highs,lows,closes,int(m.group(1)));return v[idx] if idx<len(v) else None

    m=re.match(r'donchian_upper\((\d+)\)',token)
    if m: u,_,_=donchian(highs,lows,int(m.group(1)));return u[idx] if idx<len(u) else None
    m=re.match(r'donchian_lower\((\d+)\)',token)
    if m: _,l,_=donchian(highs,lows,int(m.group(1)));return l[idx] if idx<len(l) else None

    m=re.match(r'keltner_upper\((\d+),?(\d*\.?\d*)\)',token)
    if m: u,_,_=keltner(highs,lows,closes,int(m.group(1)),float(m.group(2) or 2));return u[idx] if idx<len(u) else None
    m=re.match(r'keltner_lower\((\d+),?(\d*\.?\d*)\)',token)
    if m: _,_,lo=keltner(highs,lows,closes,int(m.group(1)),float(m.group(2) or 2));return lo[idx] if idx<len(lo) else None

    m=re.match(r'stoch_k\((\d+),?(\d+)?\)',token)
    if m: k,_=stoch(highs,lows,closes,int(m.group(1)),int(m.group(2) or 3));return k[idx] if idx<len(k) else None
    m=re.match(r'stoch_d\((\d+),?(\d+)?\)',token)
    if m: _,d=stoch(highs,lows,closes,int(m.group(1)),int(m.group(2) or 3));return d[idx] if idx<len(d) else None

    m=re.match(r'sma_vol\((\d+)\)',token)
    if m: v=sma(volumes,int(m.group(1)));return v[idx] if idx<len(v) else None

    return None

def rule_strategy(entry_rule, exit_rule):
    def strategy_fn(closes, opens, highs, lows, volumes, **params):
        sig=['']*len(closes);ip=False
        for i in range(len(closes)):
            if closes[i] is None: continue
            if ip:
                if _eval_expr(exit_rule,closes,opens,highs,lows,volumes,i): sig[i]='SELL';ip=False
            else:
                if _eval_expr(entry_rule,closes,opens,highs,lows,volumes,i): sig[i]='BUY';ip=True
        return sig
    return strategy_fn

def param_sweep(ohlcv_data, strategy_name, sweep_params, risk_config=None):
    keys=list(sweep_params.keys());values=list(sweep_params.values());results=[]
    for combo in itertools.product(*values):
        params=dict(zip(keys,combo))
        bt=_run_strategy(
            [b['d'][4] for b in ohlcv_data['data']],
            [b['d'][1] for b in ohlcv_data['data']],
            [b['d'][2] for b in ohlcv_data['data']],
            [b['d'][3] for b in ohlcv_data['data']],
            [b['d'][5] for b in ohlcv_data['data']],
            [b['d'][0] for b in ohlcv_data['data']],
            STRATEGIES[strategy_name], params, risk_config=risk_config)
        s=bt.summary();s['params']=params;results.append(s)
    results.sort(key=lambda r: r['sharpe'], reverse=True)
    return results

def load_custom_strategy(filepath):
    path=Path(filepath).resolve()
    if not path.exists(): raise FileNotFoundError(f"Not found: {filepath}")
    ns={}; exec(path.read_text(), ns)
    if 'strategy' not in ns:
        raise ValueError(f"No 'strategy' function in {filepath}")
    return ns['strategy']
