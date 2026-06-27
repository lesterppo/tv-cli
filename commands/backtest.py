"""
Backtesting engine — stdlib-only indicator computation, strategies, metrics.

All indicators computed from raw OHLCV arrays. No numpy/pandas needed.
"""

import math

# ═══════════════════════════════════════════════════════════════════════════
# INDICATOR LIBRARY
# ═══════════════════════════════════════════════════════════════════════════

def sma(data, period):
    out = [None] * (period - 1)
    for i in range(period - 1, len(data)):
        out.append(sum(data[i - period + 1:i + 1]) / period)
    return out

def ema(data, period):
    out = [None] * (period - 1)
    if len(data) < period: return out + [None] * (len(data)-period+1)
    m = 2/(period+1); seed = sum(data[:period])/period
    out.append(seed)
    for i in range(period, len(data)):
        out.append((data[i]-out[-1])*m + out[-1])
    return out

def rsi(data, period=14):
    if len(data) < period+1: return [None]*len(data)
    out = [None]*period
    gains, losses = [], []
    for i in range(1, len(data)):
        d = data[i]-data[i-1]
        gains.append(d if d>0 else 0); losses.append(-d if d<0 else 0)
    ag = sum(gains[:period])/period; al = sum(losses[:period])/period
    out.append(100-100/(1+ag/al) if al else 100)
    for i in range(period, len(gains)):
        ag = (ag*(period-1)+gains[i])/period
        al = (al*(period-1)+losses[i])/period
        out.append(100-100/(1+ag/al) if al else 100)
    return out

def macd(data, fast=12, slow=26, signal=9):
    ef = ema(data,fast); es = ema(data,slow)
    ml = [None]*len(data)
    for i in range(slow-1, len(data)):
        if ef[i] is not None and es[i] is not None:
            ml[i] = ef[i]-es[i]
    vm = [x for x in ml[slow-1:] if x is not None]
    sl = [None]*(len(data)-len(ema(vm,signal))) + ema(vm,signal) if vm else [None]*len(data)
    hist = [None]*len(data)
    for i in range(len(data)):
        if ml[i] is not None and i<len(sl) and sl[i] is not None:
            hist[i] = ml[i]-sl[i]
    return ml, sl, hist

def bollinger(data, period=20, stddev=2.0):
    mid = sma(data,period); up,lo = [None]*len(data),[None]*len(data)
    for i in range(period-1,len(data)):
        w = data[i-period+1:i+1]; m=mid[i]
        v = sum((x-m)**2 for x in w)/period; s=math.sqrt(v)
        up[i]=m+stddev*s; lo[i]=m-stddev*s
    return mid, up, lo

def atr(high, low, close, period=14):
    tr = [None]
    for i in range(1,len(close)):
        if high[i] is None or low[i] is None or close[i-1] is None:
            tr.append(None); continue
        tr.append(max(high[i]-low[i], abs(high[i]-close[i-1]), abs(low[i]-close[i-1])))
    return _wilder(tr, period)

def _wilder(data, period):
    out = [None]*period
    valid = [(i,x) for i,x in enumerate(data) if x is not None]
    if len(valid)<period+1: return [None]*len(data)
    si = valid[0][0]; smoothed = sum(data[si:si+period])/period
    out.append(smoothed)
    for i in range(si+period, len(data)):
        if data[i] is None: out.append(out[-1])
        else: out.append((out[-1]*(period-1)+data[i])/period)
    return out

def stoch(high, low, close, k_period=14, d_period=3):
    k = [None]*(k_period-1)
    for i in range(k_period-1,len(close)):
        h = max(high[i-k_period+1:i+1]); l = min(low[i-k_period+1:i+1])
        k.append(50 if h==l else 100*(close[i]-l)/(h-l))
    return k, sma(k, d_period)

def adx(high, low, close, period=14):
    n = len(close); tr,pdm,mdm = [None],[None],[None]
    for i in range(1,n):
        h,l,cp = high[i],low[i],close[i-1]
        if h is None or l is None or cp is None:
            tr.append(None);pdm.append(None);mdm.append(None);continue
        tr.append(max(h-l,abs(h-cp),abs(l-cp)))
        u=h-high[i-1] if high[i-1] is not None else 0
        d=low[i-1]-l if low[i-1] is not None else 0
        pdm.append(u if u>d and u>0 else 0)
        mdm.append(d if d>u and d>0 else 0)
    ts=_wilder(tr,period);ps=_wilder(pdm,period);ms=_wilder(mdm,period)
    ax=[None]*(period*2-1)
    for i in range(period*2-1,n):
        if ts[i] is None or ts[i]==0 or ps[i] is None or ms[i] is None:
            ax.append(None);continue
        pdi=100*ps[i]/ts[i];mdi=100*ms[i]/ts[i]
        dx=100*abs(pdi-mdi)/(pdi+mdi) if(pdi+mdi)>0 else 0
        prev=ax[i-1] if ax[i-1] is not None else dx
        ax.append((prev*(period-1)+dx)/period)
    return ax

def donchian(high, low, period=20):
    up,lo,mid = [None]*len(high),[None]*len(high),[None]*len(high)
    for i in range(period-1,len(high)):
        wh=[h for h in high[i-period+1:i+1] if h is not None]
        wl=[l for l in low[i-period+1:i+1] if l is not None]
        if wh and wl: up[i]=max(wh);lo[i]=min(wl);mid[i]=(up[i]+lo[i])/2
    return up,lo,mid

def keltner(high, low, close, ema_period=20, atr_mult=2.0):
    mid=ema(close,ema_period);a=atr(high,low,close,10)
    up,lo=[None]*len(close),[None]*len(close)
    for i in range(len(close)):
        if mid[i] is not None and i<len(a) and a[i] is not None:
            up[i]=mid[i]+atr_mult*a[i];lo[i]=mid[i]-atr_mult*a[i]
    return up,mid,lo

def supertrend(high, low, close, period=10, multiplier=3.0):
    a=atr(high,low,close,period);ub,lb=[None]*len(close),[None]*len(close)
    trend=['']*len(close)
    for i in range(period,len(close)):
        if a[i] is None or high[i] is None or low[i] is None or close[i] is None: continue
        hl2=(high[i]+low[i])/2;ub[i]=hl2+multiplier*a[i];lb[i]=hl2-multiplier*a[i]
        if i==period: trend[i]='UP' if close[i]>ub[i] else 'DOWN'
        else:
            if trend[i-1]=='UP': ub[i]=min(ub[i],ub[i-1] if ub[i-1] else ub[i])
            else: lb[i]=max(lb[i],lb[i-1] if lb[i-1] else lb[i])
            if trend[i-1]=='UP' and close[i]<lb[i]: trend[i]='DOWN'
            elif trend[i-1]=='DOWN' and close[i]>ub[i]: trend[i]='UP'
            else: trend[i]=trend[i-1]
    return trend

def vwma(close, volume, period=20):
    out=[None]*(period-1)
    for i in range(period-1,len(close)):
        n=sum(close[j]*volume[j] for j in range(i-period+1,i+1) if close[j] and volume[j])
        d=sum(volume[j] for j in range(i-period+1,i+1) if volume[j])
        out.append(n/d if d else None)
    return out

# ═══════════════════════════════════════════════════════════════════════════
# STRATEGIES
# ═══════════════════════════════════════════════════════════════════════════

class Trade:
    def __init__(self, entry_date, entry_price, exit_date=None, exit_price=None, side="long"):
        self.entry_date=entry_date;self.entry_price=entry_price
        self.exit_date=exit_date;self.exit_price=exit_price;self.side=side

    @property
    def pnl_pct(self):
        if self.exit_price is None: return None
        return (self.exit_price-self.entry_price)/self.entry_price*100

    @property
    def closed(self): return self.exit_price is not None

class BacktestResult:
    def __init__(self, symbol, strategy, params):
        self.symbol=symbol;self.strategy=strategy;self.params=params
        self.trades=[];self.equity_curve=[];self.dates=[]

    def summary(self):
        ct=[t for t in self.trades if t.closed]
        w=[t for t in ct if t.pnl_pct>0];l=[t for t in ct if t.pnl_pct<=0]
        tr=(self.equity_curve[-1]-10000)/100 if self.equity_curve else 0
        # Sharpe
        if len(self.equity_curve)<2: sh=0
        else:
            rets=[(self.equity_curve[i]-self.equity_curve[i-1])/self.equity_curve[i-1]
                  for i in range(1,len(self.equity_curve)) if self.equity_curve[i-1]>0]
            if rets and len(rets)>1:
                mr=sum(rets)/len(rets)
                vr=sum((r-mr)**2 for r in rets)/(len(rets)-1)
                sh=mr/math.sqrt(vr)*math.sqrt(252) if vr>0 else 0
            else: sh=0
        # MaxDD
        if not self.equity_curve: dd=0
        else:
            peak=self.equity_curve[0];dd=0
            for eq in self.equity_curve:
                if eq>peak: peak=eq
                d=(peak-eq)/peak*100
                if d>dd: dd=d
        wr=len(w)/len(ct)*100 if ct else 0
        gp=sum(t.pnl_pct for t in w);gl=abs(sum(t.pnl_pct for t in l))
        pf=gp/gl if gl>0 else 999
        at=sum(t.pnl_pct for t in ct)/len(ct) if ct else 0
        return {"symbol":self.symbol,"strategy":self.strategy,"params":self.params,
                "total_return":round(tr,2),"sharpe":round(sh,2),
                "max_drawdown":round(dd,2),"win_rate":round(wr,1),
                "profit_factor":round(pf,2),"avg_trade":round(at,2),
                "trades":len(self.trades),"closed_trades":len(ct)}

def _run_strategy(closes, opens, highs, lows, volumes, dates, strategy_fn, params,
                   capital=10000, risk_config=None):
    """Run strategy with optional risk management."""
    signals = strategy_fn(closes, opens, highs, lows, volumes, **params)
    result = BacktestResult("", strategy_fn.__name__, params)
    result.dates = dates

    rk = risk_config or {}
    stop_loss = rk.get("stop_loss_pct")
    take_profit = rk.get("take_profit_pct")
    trailing_stop_atr = rk.get("trailing_stop_atr")
    max_hold_days = rk.get("max_hold_days")
    position_pct = rk.get("position_pct", 100)

    a = atr(highs, lows, closes, 14) if trailing_stop_atr else None

    cash = capital; position = 0.0; equity = []
    open_trade = None; entry_idx = 0; peak_price = 0

    for i in range(len(signals)):
        sig = signals[i]; price = closes[i]
        if price is None:
            equity.append(cash + (position*closes[i-1] if position>0 and i>0 else 0))
            continue

        # Risk exits
        if position > 0 and open_trade:
            exit_now = False
            if stop_loss and price <= open_trade.entry_price*(1-stop_loss/100):
                exit_now = True
            if take_profit and price >= open_trade.entry_price*(1+take_profit/100):
                exit_now = True
            if trailing_stop_atr and a and i < len(a) and a[i] is not None:
                if price > peak_price: peak_price = price
                if price < peak_price - trailing_stop_atr*a[i]:
                    exit_now = True
            if max_hold_days and (i - entry_idx) >= max_hold_days:
                exit_now = True
            if exit_now:
                cash = position * price; position = 0
                open_trade.exit_date = dates[i]
                open_trade.exit_price = price
                result.trades.append(open_trade)
                open_trade = None; peak_price = 0

        # Strategy signals
        if sig == "BUY" and position == 0:
            alloc = capital * (position_pct/100) if cash >= capital else cash
            position = alloc / price; cash -= alloc
            open_trade = Trade(dates[i], price)
            entry_idx = i; peak_price = price
        elif sig == "SELL" and position > 0:
            cash = position * price; position = 0
            if open_trade:
                open_trade.exit_date = dates[i]
                open_trade.exit_price = price
                result.trades.append(open_trade)
                open_trade = None; peak_price = 0

        equity.append(cash + (position*price if position>0 else 0))

    if position > 0:
        cash = position * closes[-1]
        if open_trade:
            open_trade.exit_date = dates[-1]
            open_trade.exit_price = closes[-1]
            result.trades.append(open_trade)

    result.equity_curve = equity
    return result

# ── Strategy definitions ──────────────────────────────────────────────────

def sma_cross(closes, opens, highs, lows, volumes, fast=20, slow=50):
    sf=sma(closes,fast);ss=sma(closes,slow)
    sig=['']*len(closes)
    for i in range(1,len(closes)):
        if sf[i] is None or ss[i] is None or sf[i-1] is None or ss[i-1] is None: continue
        if sf[i-1]<=ss[i-1] and sf[i]>ss[i]: sig[i]="BUY"
        elif sf[i-1]>=ss[i-1] and sf[i]<ss[i]: sig[i]="SELL"
    return sig

def ema_cross(closes, opens, highs, lows, volumes, fast=12, slow=26):
    ef=ema(closes,fast);es=ema(closes,slow)
    sig=['']*len(closes)
    for i in range(1,len(closes)):
        if ef[i] is None or es[i] is None or ef[i-1] is None or es[i-1] is None: continue
        if ef[i-1]<=es[i-1] and ef[i]>es[i]: sig[i]="BUY"
        elif ef[i-1]>=es[i-1] and ef[i]<es[i]: sig[i]="SELL"
    return sig

def rsi_reversal(closes, opens, highs, lows, volumes, period=14, oversold=30, overbought=70):
    r=rsi(closes,period);sig=['']*len(closes);ip=False
    for i in range(len(closes)):
        if r[i] is None: continue
        if r[i]<oversold and not ip: sig[i]="BUY";ip=True
        elif r[i]>overbought and ip: sig[i]="SELL";ip=False
    return sig

def macd_cross(closes, opens, highs, lows, volumes, fast=12, slow=26, signal=9):
    ml,sl,hist=macd(closes,fast,slow,signal);sig=['']*len(closes)
    for i in range(1,len(closes)):
        if hist[i] is None or hist[i-1] is None: continue
        if hist[i-1]<=0 and hist[i]>0: sig[i]="BUY"
        elif hist[i-1]>=0 and hist[i]<0: sig[i]="SELL"
    return sig

def bb_squeeze(closes, opens, highs, lows, volumes, period=20, stddev=2.0):
    mid,up,lo=bollinger(closes,period,stddev);sig=['']*len(closes);ip=False
    for i in range(period,len(closes)):
        if lo[i] is None or up[i] is None: continue
        if closes[i]<lo[i] and not ip: sig[i]="BUY";ip=True
        elif closes[i]>up[i] and ip: sig[i]="SELL";ip=False
    return sig

def donchian_breakout(closes, opens, highs, lows, volumes, period=20):
    up,lo,mid=donchian(highs,lows,period);sig=['']*len(closes);ip=False
    for i in range(period,len(closes)):
        if up[i] is None: continue
        if closes[i]>up[i-1] and not ip: sig[i]="BUY";ip=True
        elif closes[i]<lo[i-1] and ip: sig[i]="SELL";ip=False
    return sig

def adx_trend(closes, opens, highs, lows, volumes, adx_period=14, adx_threshold=25, ma_fast=20, ma_slow=50):
    ax=adx(highs,lows,closes,adx_period);sf=sma(closes,ma_fast);ss=sma(closes,ma_slow)
    sig=['']*len(closes);ip=False
    for i in range(1,len(closes)):
        if ax[i] is None or sf[i] is None or ss[i] is None: continue
        if sf[i]>ss[i] and ax[i]>adx_threshold and not ip: sig[i]="BUY";ip=True
        elif (sf[i]<ss[i] or ax[i]<adx_threshold) and ip: sig[i]="SELL";ip=False
    return sig

def supertrend_strategy(closes, opens, highs, lows, volumes, period=10, multiplier=3.0):
    st=supertrend(highs,lows,closes,period,multiplier);sig=['']*len(closes)
    for i in range(1,len(closes)):
        if st[i]=='' or st[i-1]=='': continue
        if st[i-1]=='DOWN' and st[i]=='UP': sig[i]="BUY"
        elif st[i-1]=='UP' and st[i]=='DOWN': sig[i]="SELL"
    return sig

def keltner_reversal(closes, opens, highs, lows, volumes, ema_period=20, atr_mult=2.0):
    up,mid,lo=keltner(highs,lows,closes,ema_period,atr_mult)
    sig=['']*len(closes);ip=False
    for i in range(30,len(closes)):
        if lo[i] is None or up[i] is None: continue
        if closes[i]<lo[i] and not ip: sig[i]="BUY";ip=True
        elif closes[i]>up[i] and ip: sig[i]="SELL";ip=False
    return sig

def vwma_cross(closes, opens, highs, lows, volumes, fast=20, slow=50):
    vf=vwma(closes,volumes,fast);vs=vwma(closes,volumes,slow)
    sig=['']*len(closes)
    for i in range(1,len(closes)):
        if vf[i] is None or vs[i] is None or vf[i-1] is None or vs[i-1] is None: continue
        if vf[i-1]<=vs[i-1] and vf[i]>vs[i]: sig[i]="BUY"
        elif vf[i-1]>=vs[i-1] and vf[i]<vs[i]: sig[i]="SELL"
    return sig

def triple_ema(closes, opens, highs, lows, volumes, fast=10, mid=30, slow=50):
    ef=ema(closes,fast);em=ema(closes,mid);es=ema(closes,slow)
    sig=['']*len(closes);ip=False
    for i in range(1,len(closes)):
        if ef[i] is None or em[i] is None or es[i] is None: continue
        ribbon_up = ef[i]>em[i]>es[i]; ribbon_dn = ef[i]<em[i]<es[i]
        prev_up = ef[i-1] is not None and em[i-1] is not None and es[i-1] is not None and ef[i-1]>em[i-1]>es[i-1]
        if ribbon_up and not prev_up and not ip: sig[i]="BUY";ip=True
        elif ribbon_dn and ip: sig[i]="SELL";ip=False
    return sig

STRATEGIES = {
    "sma_cross": sma_cross,
    "ema_cross": ema_cross,
    "rsi_reversal": rsi_reversal,
    "macd_cross": macd_cross,
    "bb_squeeze": bb_squeeze,
    "donchian_breakout": donchian_breakout,
    "adx_trend": adx_trend,
    "supertrend": supertrend_strategy,
    "keltner_reversal": keltner_reversal,
    "vwma_cross": vwma_cross,
    "triple_ema": triple_ema,
}

STRATEGY_PARAMS = {
    "sma_cross": {"fast":20,"slow":50},
    "ema_cross": {"fast":12,"slow":26},
    "rsi_reversal": {"period":14,"oversold":30,"overbought":70},
    "macd_cross": {"fast":12,"slow":26,"signal":9},
    "bb_squeeze": {"period":20,"stddev":2.0},
    "donchian_breakout": {"period":20},
    "adx_trend": {"adx_period":14,"adx_threshold":25,"ma_fast":20,"ma_slow":50},
    "supertrend": {"period":10,"multiplier":3.0},
    "keltner_reversal": {"ema_period":20,"atr_mult":2.0},
    "vwma_cross": {"fast":20,"slow":50},
    "triple_ema": {"fast":10,"mid":30,"slow":50},
}

RISK_DEFAULTS = {
    "stop_loss_pct": None,
    "take_profit_pct": None,
    "trailing_stop_atr": None,
    "max_hold_days": None,
    "position_pct": 100,
}

def backtest(ohlcv_data, strategy_name, params=None, risk_config=None):
    bars = ohlcv_data["data"]
    closes = [b["d"][4] for b in bars]
    opens  = [b["d"][1] for b in bars]
    highs  = [b["d"][2] for b in bars]
    lows   = [b["d"][3] for b in bars]
    volumes = [b["d"][5] for b in bars]
    dates  = [b["d"][0] for b in bars]

    strategy_fn = STRATEGIES.get(strategy_name)
    if strategy_fn is None:
        raise ValueError(f"Unknown strategy: {strategy_name}. Available: {list(STRATEGIES.keys())}")

    if params is None: params = STRATEGY_PARAMS.get(strategy_name, {})
    if risk_config is None: risk_config = {}

    result = _run_strategy(closes, opens, highs, lows, volumes, dates, strategy_fn, params, risk_config=risk_config)
    result.symbol = ohlcv_data.get("symbol","")
    return result


def compare_benchmark(bt_result, ohlcv_data):
    """Compare strategy returns against buy-and-hold on same data + SPY."""
    bars = ohlcv_data["data"]
    if not bars: return {}
    bh_return = (bars[-1]["d"][4] - bars[0]["d"][4]) / bars[0]["d"][4] * 100
    s = bt_result.summary()
    return {
        "strategy_return": s["total_return"],
        "buy_hold_return": round(bh_return, 2),
        "alpha": round(s["total_return"] - bh_return, 2),
    }
