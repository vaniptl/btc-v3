"""
BTC/USDT Strategy Dashboard v8.5 — Streamlit Edition
Multi-Timeframe · BitcoinHyper Framework · 5-Signal Regime Voting · 1H+4H Structure Override
"""

import streamlit as st
import pandas as pd
import numpy as np
import requests
import time
import json
import os
from datetime import datetime, timedelta, timezone
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Page config ───────────────────────────────────────────────────
st.set_page_config(
    page_title="BTC Strategy v8.5 | BitcoinHyper",
    page_icon="₿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Inject CSS ────────────────────────────────────────────────────
st.markdown("""
<style>
  :root {
    --bull: #00e676;
    --bear: #ff1744;
    --neutral: #90a4ae;
    --gold: #ffd600;
    --bg-card: #0d1117;
    --bg-panel: #161b22;
    --border: #30363d;
  }
  .main { background: #010409; }
  .block-container { padding: 1rem 2rem; }

  .regime-badge {
    display: inline-block;
    padding: 6px 18px;
    border-radius: 8px;
    font-size: 1.3rem;
    font-weight: 800;
    letter-spacing: 1px;
    margin-bottom: 8px;
  }
  .STRONG_BULL { background: #00c853; color: #000; }
  .WEAK_BULL   { background: #64dd17; color: #000; }
  .BEAR        { background: #d50000; color: #fff; }
  .RANGING     { background: #ffd600; color: #000; }
  .UNKNOWN     { background: #546e7a; color: #fff; }

  .score-card {
    background: var(--bg-panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 16px;
    margin: 4px 0;
  }
  .cat-label { font-size: 0.75rem; color: #8b949e; text-transform: uppercase; letter-spacing: 1px; }
  .cat-value { font-size: 1.6rem; font-weight: 700; }
  .bull-color { color: var(--bull); }
  .bear-color { color: var(--bear); }
  .neutral-color { color: var(--neutral); }
  .gold-color { color: var(--gold); }

  .sig-row {
    display: flex;
    align-items: center;
    padding: 5px 0;
    border-bottom: 1px solid #21262d;
    font-size: 0.85rem;
  }
  .sig-name { flex: 1; color: #c9d1d9; }
  .sig-bull { color: var(--bull); font-weight: 700; margin-right: 6px; }
  .sig-bear { color: var(--bear); font-weight: 700; }
  .sig-neutral { color: #484f58; }
  .sig-stars { color: var(--gold); font-size: 0.7rem; margin-left: 6px; }

  .kpi-metric {
    background: var(--bg-panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 14px;
    text-align: center;
  }
  .kpi-label { font-size: 0.7rem; color: #8b949e; text-transform: uppercase; }
  .kpi-value { font-size: 1.4rem; font-weight: 700; }

  .entry-plan {
    background: linear-gradient(135deg, #0d2137 0%, #0d1117 100%);
    border: 1px solid #1565c0;
    border-radius: 10px;
    padding: 16px 20px;
    margin-top: 8px;
  }
  .entry-plan.short {
    background: linear-gradient(135deg, #1a0008 0%, #0d1117 100%);
    border-color: #b71c1c;
  }
  .trade-row-win { background: rgba(0,230,118,0.05); }
  .trade-row-loss { background: rgba(255,23,68,0.05); }

  div[data-testid="stMetricValue"] { font-size: 1.5rem; }
</style>
""", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════
# CONFIGURATION
# ════════════════════════════════════════════════════════
BINANCE_SPOT_URL  = 'https://api.binance.com/api/v3/klines'
BINANCE_FAPI_URL  = 'https://fapi.binance.com/fapi/v1'
BINANCE_FDATA_URL = 'https://fapi.binance.com/futures/data'
INTERVAL_MS = {
    '1h': 3600000, '4h': 14400000, '1d': 86400000,
}
MEMORY_FILE = 'btc_backtest_memory_v8.json'

PERIOD_DAYS = {'1M': 30, '3M': 90, '6M': 180, '1Y': 365, '3Y': 1095}

REGIME_CONFIGS = {
    'STRONG_BULL': {
        'enable_longs': True, 'enable_shorts': False,
        'min_score_long': 4.5, 'min_score_short': 99.0,
        'atr_sl_mult': 1.5, 'atr_tp_mult': 6.0,
        'weights_override': {
            '4h_bias': 4.0, 'ema200': 4.0, 'ema50': 3.5, 'vah_bias': 3.0, 'bos': 3.5,
            'rsi_hidden_div': 3.5, 'rsi_div': 1.5, 'bull_flag': 3.5, 'cvd_div': 2.0,
            'volume_profile': 3.5, 'avwap_anchor': 3.0, 'stochastic': 0.5, 'mfi': 2.5,
        },
        'description': 'Longs only | Pullbacks to EMA50/POC/VAL | Wide targets', 'emoji': '🚀',
    },
    'WEAK_BULL': {
        'enable_longs': True, 'enable_shorts': False,
        'min_score_long': 5.5, 'min_score_short': 99.0,
        'atr_sl_mult': 2.0, 'atr_tp_mult': 3.5,
        'weights_override': {
            '4h_bias': 3.0, 'ema200': 3.5, 'volume_profile': 3.5, 'support_resistance': 3.0,
            'rsi_div': 3.5, 'mfi': 3.0, 'cvd_div': 3.0, 'rsi_hidden_div': 2.0,
            'bull_flag': 2.0, 'stochastic': 2.0, 'vah_bias': 2.5, 'order_blocks': 3.0,
        },
        'description': 'Selective longs | Reversal setups at key levels', 'emoji': '📈',
    },
    'BEAR': {
        'enable_longs': True, 'enable_shorts': True,
        'min_score_long': 8.0, 'min_score_short': 4.0,
        'atr_sl_mult': 2.5, 'atr_tp_mult': 5.0,
        'weights_override': {
            '4h_bias': 3.5, 'ema200': 4.0, 'vah_bias': 3.5, 'bos': 3.0,
            'rsi_hidden_div': 3.0, 'rsi_div': 2.0, 'cvd_div': 3.5, 'real_buying': 1.0,
            'bull_flag': 0.5, 'mfi': 2.5, 'stochastic': 2.0, 'volume_profile': 3.5,
            'avwap_anchor': 3.0, 'liquidations': 2.5,
        },
        'description': 'Shorts primary | MR longs at extremes if 1H ranging', 'emoji': '🐻',
    },
    'RANGING': {
        'enable_longs': True, 'enable_shorts': True,
        'min_score_long': 6.0, 'min_score_short': 6.0,
        'atr_sl_mult': 1.5, 'atr_tp_mult': 2.5,
        'weights_override': {
            'support_resistance': 4.0, 'volume_profile': 4.0, 'rsi_div': 3.5,
            'mfi': 3.0, 'stochastic': 3.0, 'cvd_div': 3.0, 'avwap_anchor': 3.0,
            'bull_flag': 0.5, 'bos': 0.5, 'rsi_hidden_div': 1.0,
            '4h_bias': 1.5, 'ema_ribbon': 1.0, 'ema200': 2.0, 'vah_bias': 1.5,
        },
        'description': 'Fade edges | Mean reversion to POC | Small targets', 'emoji': '↔️',
    },
}

CAT_WEIGHTS = {
    '4h_bias': 3.0, 'ema200': 3.0, 'ema50': 2.5, 'ema_ribbon': 2.0, 'bos': 2.5,
    'vah_bias': 2.0, 'volume_profile': 3.0, 'support_resistance': 2.5,
    'avwap_anchor': 2.5, 'fib618': 2.0, 'fib50': 1.5, 'fib382': 1.5, 'fib_ext': 1.5,
    'order_blocks': 2.5, 'rsi': 2.0, 'rsi_div': 2.5, 'rsi_hidden_div': 2.0,
    'mfi': 2.0, 'stochastic': 1.5, 'cvd': 2.0, 'cvd_div': 2.5, 'real_buying': 2.0,
    'bull_flag': 2.0, 'choch': 1.0, 'vwap': 1.0, 'liquidations': 2.0,
    'funding': 1.5, 'oi': 1.5, 'volume': 0.5,
}

# ════════════════════════════════════════════════════════
# DATA FETCHERS
# ════════════════════════════════════════════════════════
@st.cache_data(ttl=300, show_spinner=False)
def fetch_ohlcv_binance(symbol='BTCUSDT', interval='1h', days_back=365):
    end_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    start_ms = end_ms - int(days_back * 86_400_000)
    ms_step = INTERVAL_MS.get(interval, 3_600_000)
    all_data, cur = [], start_ms
    while cur < end_ms:
        try:
            r = requests.get(BINANCE_SPOT_URL, params={
                'symbol': symbol, 'interval': interval,
                'startTime': cur, 'endTime': end_ms, 'limit': 1000
            }, timeout=20)
            r.raise_for_status()
            batch = r.json()
            if not batch: break
            all_data.extend(batch)
            cur = batch[-1][0] + ms_step
            if len(batch) < 1000: break
            time.sleep(0.1)
        except Exception:
            break
    if not all_data:
        return pd.DataFrame()
    df = pd.DataFrame(all_data, columns=[
        'open_time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'qv', 'nt', 'tbv', 'tbq', 'ig'
    ])
    df['datetime'] = pd.to_datetime(df['open_time'], unit='ms', utc=True).dt.tz_localize(None)
    df = df.set_index('datetime')
    for c in ['open', 'high', 'low', 'close', 'volume']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df = df[['open', 'high', 'low', 'close', 'volume']]
    df = df[df['volume'] > 0].sort_index()
    return df[~df.index.duplicated(keep='last')]

@st.cache_data(ttl=300, show_spinner=False)
def fetch_funding(symbol='BTCUSDT', limit=500):
    try:
        r = requests.get(f'{BINANCE_FAPI_URL}/fundingRate',
                         params={'symbol': symbol, 'limit': limit}, timeout=15)
        raw = r.json()
        if not isinstance(raw, list) or not raw:
            return pd.DataFrame()
        df = pd.DataFrame(raw)
        tc = next((c for c in ['fundingTime', 'calcTime', 'time'] if c in df.columns), None)
        if not tc:
            return pd.DataFrame()
        df['datetime'] = pd.to_datetime(pd.to_numeric(df[tc], errors='coerce'), unit='ms')
        df = df.dropna(subset=['datetime']).set_index('datetime').sort_index()
        df['funding_rate'] = pd.to_numeric(df['fundingRate'], errors='coerce')
        return df[['funding_rate']].dropna()
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300, show_spinner=False)
def fetch_oi(symbol='BTCUSDT', period='1h', limit=500):
    try:
        r = requests.get(f'{BINANCE_FDATA_URL}/openInterestHist',
                         params={'symbol': symbol, 'period': period, 'limit': limit}, timeout=15)
        raw = r.json()
        if not isinstance(raw, list) or not raw:
            return pd.DataFrame()
        df = pd.DataFrame(raw)
        tc = next((c for c in df.columns if 'time' in c.lower()), None)
        if not tc:
            return pd.DataFrame()
        df['datetime'] = pd.to_datetime(pd.to_numeric(df[tc], errors='coerce'), unit='ms')
        df = df.dropna(subset=['datetime']).set_index('datetime').sort_index()
        df['oi'] = pd.to_numeric(df['sumOpenInterest'], errors='coerce')
        return df[['oi']].dropna()
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=60, show_spinner=False)
def get_live_price():
    try:
        r = requests.get('https://min-api.cryptocompare.com/data/price',
                         params={'fsym': 'BTC', 'tsyms': 'USD'}, timeout=5)
        return float(r.json().get('USD', 0))
    except Exception:
        return 0.0

# ════════════════════════════════════════════════════════
# INDICATOR ENGINE
# ════════════════════════════════════════════════════════
def ema(s, p): return s.ewm(span=p, adjust=False).mean()

def rsi_calc(close, p=14):
    d = close.diff()
    ag = d.clip(lower=0).ewm(alpha=1/p, adjust=False).mean()
    al = (-d.clip(upper=0)).ewm(alpha=1/p, adjust=False).mean()
    return 100 - (100 / (1 + ag / al.replace(0, np.nan)))

def atr_calc(df, p=14):
    h, l, c = df['high'], df['low'], df['close']
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(span=p, adjust=False).mean()

def compute_volume_profile(df, bins=50, lookback=200):
    df_r = df.tail(lookback).copy()
    pmin, pmax = df_r['low'].min(), df_r['high'].max()
    if pmax <= pmin:
        mid = (pmax + pmin) / 2
        return float(mid), float(pmax), float(pmin)
    price_bins = np.linspace(pmin, pmax, bins + 1)
    vol_profile = np.zeros(bins)
    for i in range(len(df_r)):
        lo, hi, vol = df_r['low'].iloc[i], df_r['high'].iloc[i], df_r['volume'].iloc[i]
        cr = hi - lo
        if cr < 1e-9: continue
        for b in range(bins):
            ov = max(0.0, min(hi, price_bins[b + 1]) - max(lo, price_bins[b]))
            vol_profile[b] += vol * ov / cr
    poc_idx = int(np.argmax(vol_profile))
    poc_price = float((price_bins[poc_idx] + price_bins[poc_idx + 1]) / 2)
    total_vol = vol_profile.sum()
    sorted_idx = list(np.argsort(vol_profile)[::-1])
    va_bins, va_vol = [], 0.0
    for idx in sorted_idx:
        va_bins.append(idx)
        va_vol += vol_profile[idx]
        if va_vol >= total_vol * 0.70: break
    vah = float(price_bins[max(va_bins) + 1])
    val = float(price_bins[min(va_bins)])
    return poc_price, vah, val

def mfi_calc(df, period=14):
    tp = (df['high'] + df['low'] + df['close']) / 3
    raw_mf = tp * df['volume']
    pos_mf = raw_mf.where(tp > tp.shift(1), 0.0)
    neg_mf = raw_mf.where(tp < tp.shift(1), 0.0)
    mfr = pos_mf.rolling(period).sum() / neg_mf.rolling(period).sum().replace(0, np.nan)
    return 100 - (100 / (1 + mfr))

def anchored_vwap(df, anchor_pos):
    if anchor_pos >= len(df) or anchor_pos < 0:
        return pd.Series(np.nan, index=df.index)
    sl = df.iloc[anchor_pos:].copy()
    tp = (sl['high'] + sl['low'] + sl['close']) / 3
    av = (tp * sl['volume']).cumsum() / sl['volume'].cumsum()
    result = pd.Series(np.nan, index=df.index)
    result.iloc[anchor_pos:] = av.values
    return result

def detect_bull_flag(df, lookback=20, flag_bars=8):
    flags = pd.Series(False, index=df.index)
    for i in range(lookback + flag_bars, len(df)):
        imp_w = df.iloc[i - lookback - flag_bars: i - flag_bars]
        flag_w = df.iloc[i - flag_bars: i]
        imp_lo = imp_w['low'].min()
        imp_hi = imp_w['high'].max()
        move = (imp_hi - imp_lo) / max(imp_lo, 1e-9)
        if move < 0.05: continue
        fib382_level = imp_hi - (imp_hi - imp_lo) * 0.382
        if flag_w['low'].min() < fib382_level: continue
        if df['close'].iloc[i] > flag_w['high'].max() * 0.99:
            flags.iloc[i] = True
    return flags

def find_sr_levels(df_tf, swing=5, label='1H'):
    if df_tf is None or df_tf.empty:
        return {'levels': [], 'nearest_support': None, 'nearest_resistance': None, 'label': label}
    h_v, l_v, c_v = df_tf['high'].values, df_tf['low'].values, df_tf['close'].values
    cur = c_v[-1]
    ph, pl = [], []
    for i in range(swing, len(df_tf) - swing):
        if h_v[i] == max(h_v[i - swing:i + swing + 1]): ph.append(round(float(h_v[i]), 2))
        if l_v[i] == min(l_v[i - swing:i + swing + 1]): pl.append(round(float(l_v[i]), 2))
    def dedup(vals, tol=0.003):
        vals = sorted(set(vals))
        out = []
        for v in vals:
            if not out or abs(v - out[-1]) / out[-1] > tol: out.append(v)
        return out
    supports = [v for v in dedup(pl) if v < cur]
    resistances = [v for v in dedup(ph) if v > cur]
    levels = [{'price': v, 'type': 'support', 'timeframe': label} for v in supports[-5:]]
    levels += [{'price': v, 'type': 'resistance', 'timeframe': label} for v in resistances[:5]]
    return {
        'levels': levels,
        'nearest_support': supports[-1] if supports else None,
        'nearest_resistance': resistances[0] if resistances else None,
        'label': label,
    }

def compute_fibonacci(df, lookback=100, label='1H'):
    r = df.tail(lookback)
    sh = r['high'].max(); sl = r['low'].min(); diff = sh - sl
    down = r['high'].idxmax() < r['low'].idxmin()
    if down:
        fib382, fib50, fib618 = sl + diff * 0.382, sl + diff * 0.500, sl + diff * 0.618
        fib100, fib1618 = sl + diff * 1.000, sl + diff * 1.618
    else:
        fib382, fib50, fib618 = sh - diff * 0.382, sh - diff * 0.500, sh - diff * 0.618
        fib100, fib1618 = sh - diff * 1.000, sh - diff * 1.618
    return {
        'label': label, 'anchor_high': round(float(sh), 2), 'anchor_low': round(float(sl), 2),
        'fib382': round(float(fib382), 2), 'fib50': round(float(fib50), 2),
        'fib618': round(float(fib618), 2), 'fib100': round(float(fib100), 2),
        'fib1618': round(float(fib1618), 2), 'trend': 'down' if down else 'up',
    }

@st.cache_data(ttl=300, show_spinner=False)
def compute_indicators(df_hash, df_4h_hash, df_1d_hash):
    """Cached indicator computation (uses hash of dataframes)"""
    return True  # signals compute_indicators_real should be called

def compute_indicators_real(df, df_4h, df_1d, funding_df=None, oi_df=None):
    df = df.copy()
    df['ema8'] = ema(df['close'], 8)
    df['ema21'] = ema(df['close'], 21)
    df['ema55'] = ema(df['close'], 55)
    df['rsi'] = rsi_calc(df['close'])
    df['atr'] = atr_calc(df)

    if not df_1d.empty and len(df_1d) >= 50:
        d_ema50 = ema(df_1d['close'], 50)
        d_ema200 = ema(df_1d['close'], 200)
        df['ema50'] = d_ema50.reindex(df.index, method='ffill')
        df['ema200'] = d_ema200.reindex(df.index, method='ffill')
        df.attrs['d_ema50_price'] = round(float(d_ema50.iloc[-1]), 2)
        df.attrs['d_ema200_price'] = round(float(d_ema200.iloc[-1]), 2)
        if len(d_ema200) >= 21:
            df.attrs['d_ema200_slope'] = float((d_ema200.iloc[-1] - d_ema200.iloc[-21]) / d_ema200.iloc[-21])
            df.attrs['d_ema50_slope'] = float((d_ema50.iloc[-1] - d_ema50.iloc[-21]) / d_ema50.iloc[-21])
        else:
            df.attrs['d_ema200_slope'] = 0.0
            df.attrs['d_ema50_slope'] = 0.0
    else:
        df['ema50'] = ema(df['close'], 50)
        df['ema200'] = ema(df['close'], 200)
        df.attrs['d_ema50_price'] = float(df['ema50'].iloc[-1])
        df.attrs['d_ema200_price'] = float(df['ema200'].iloc[-1])
        df.attrs['d_ema200_slope'] = 0.0
        df.attrs['d_ema50_slope'] = 0.0

    # VWAP
    tp = (df['high'] + df['low'] + df['close']) / 3
    df['vwap'] = (tp * df['volume']).cumsum() / df['volume'].cumsum()

    # CVD
    hl = (df['high'] - df['low']).replace(0, np.nan)
    df['cvd'] = (df['volume'] * ((df['close'] - df['low']) / hl - (df['high'] - df['close']) / hl)).cumsum()
    cvd_v = df['cvd'].values; c_v = df['close'].values
    cbl = [False] * len(df); cbr = [False] * len(df)
    for i in range(20, len(df)):
        p = i - 10
        if np.isnan(cvd_v[i]) or np.isnan(cvd_v[p]): continue
        if c_v[i] < c_v[p] and cvd_v[i] > cvd_v[p]: cbl[i] = True
        if c_v[i] > c_v[p] and cvd_v[i] < cvd_v[p]: cbr[i] = True
    df['cvd_bull_div'] = cbl; df['cvd_bear_div'] = cbr

    # Real Buying/Selling
    vol_ma = df['volume'].rolling(20).mean(); vol_std = df['volume'].rolling(20).std()
    df['vol_confirm'] = df['volume'] > vol_ma
    df['vol_ratio'] = df['volume'] / vol_ma
    cr = df['cvd'].diff() > 0; cf = df['cvd'].diff() < 0
    pu = df['close'].pct_change() > 0; pd_ = df['close'].pct_change() < 0
    df['real_buying'] = cr & pu & df['vol_confirm']
    df['real_selling'] = cf & pd_ & df['vol_confirm']

    # MFI
    df['mfi'] = mfi_calc(df)
    lb = 10
    price_ll = df['close'] < df['close'].shift(lb); price_hh = df['close'] > df['close'].shift(lb)
    mfi_hl = df['mfi'] > df['mfi'].shift(lb); mfi_lh = df['mfi'] < df['mfi'].shift(lb)
    df['mfi_bull_div'] = price_ll & mfi_hl & (df['mfi'] < 40)
    df['mfi_bear_div'] = price_hh & mfi_lh & (df['mfi'] > 60)
    df['mfi_hidden_bull'] = (~price_ll) & (~mfi_hl) & (df['mfi'] < 50)
    df['mfi_hidden_bear'] = (~price_hh) & (~mfi_lh) & (df['mfi'] > 50)
    df['mfi_oversold'] = df['mfi'] < 20
    df['mfi_overbought'] = df['mfi'] > 80

    # Volume Profile
    poc, vah, val = compute_volume_profile(df)
    df['poc'] = poc; df['vah'] = vah; df['val'] = val
    safe_close = df['close'].replace(0, np.nan)
    df['near_poc'] = (df['close'] - poc).abs() / safe_close < 0.008
    df['near_vah'] = (df['close'] - vah).abs() / safe_close < 0.008
    df['near_val'] = (df['close'] - val).abs() / safe_close < 0.008
    df['above_vah'] = df['close'] > vah
    df['below_vah'] = df['close'] < vah
    df.attrs['vp_poc'] = round(poc, 2)
    df.attrs['vp_vah'] = round(vah, 2)
    df.attrs['vp_val'] = round(val, 2)

    # Anchored VWAP
    lb_av = min(30, len(df) - 1)
    sh_idx = df['high'].iloc[-lb_av:].idxmax()
    sl_idx = df['low'].iloc[-lb_av:].idxmin()
    sh_pos = df.index.get_loc(sh_idx)
    sl_pos = df.index.get_loc(sl_idx)
    df['avwap_high'] = anchored_vwap(df, sh_pos)
    df['avwap_low'] = anchored_vwap(df, sl_pos)
    df['avwap_bull_conf'] = (df['avwap_low'].notna() & ((df['close'] - df['avwap_low']).abs() / safe_close < 0.01))
    df['avwap_bear_conf'] = (df['avwap_high'].notna() & ((df['close'] - df['avwap_high']).abs() / safe_close < 0.01))

    # Stochastic
    ll_k = df['low'].rolling(14).min(); hh_k = df['high'].rolling(14).max()
    stoch_k = 100 * (df['close'] - ll_k) / (hh_k - ll_k + 1e-9)
    stoch_d = stoch_k.rolling(3).mean()
    df['stoch_k'] = stoch_k; df['stoch_d'] = stoch_d
    df['stoch_overbought'] = stoch_k > 80; df['stoch_oversold'] = stoch_k < 20
    df['stoch_bull_cross'] = (stoch_k > stoch_d) & (stoch_k.shift(1) <= stoch_d.shift(1))
    df['stoch_bear_cross'] = (stoch_k < stoch_d) & (stoch_k.shift(1) >= stoch_d.shift(1))

    # Bull Flag
    df['bull_flag'] = detect_bull_flag(df)

    # S/R
    h_v, l_v, c_v2 = df['high'].values, df['low'].values, df['close'].values
    sw, ph2, pl2 = 3, [], []
    for i in range(sw, len(df) - sw):
        if h_v[i] == max(h_v[i - sw:i + sw + 1]): ph2.append(h_v[i])
        if l_v[i] == min(l_v[i - sw:i + sw + 1]): pl2.append(l_v[i])
    cur2 = c_v2[-1]
    df['near_support'] = pd.Series(False, index=df.index)
    df['near_resistance'] = pd.Series(False, index=df.index)
    for lvl in [v for v in pl2 if v < cur2]:
        df['near_support'] |= (df['close'] - lvl).abs() / lvl < 0.005
    for lvl in [v for v in ph2 if v > cur2]:
        df['near_resistance'] |= (df['close'] - lvl).abs() / lvl < 0.005

    # Fibonacci
    r100 = df.tail(100); sh2 = r100['high'].max(); sl2 = r100['low'].min(); diff2 = sh2 - sl2
    down2 = r100['high'].idxmax() < r100['low'].idxmin()
    if down2:
        fib382, fib50, fib618 = sl2 + diff2 * 0.382, sl2 + diff2 * 0.500, sl2 + diff2 * 0.618
        fib100, fib1618 = sl2 + diff2 * 1.000, sl2 + diff2 * 1.618
    else:
        fib382, fib50, fib618 = sh2 - diff2 * 0.382, sh2 - diff2 * 0.500, sh2 - diff2 * 0.618
        fib100, fib1618 = sh2 - diff2 * 1.000, sh2 - diff2 * 1.618
    df['near_fib382'] = (df['close'] - fib382).abs() / safe_close < 0.008
    df['near_fib50'] = (df['close'] - fib50).abs() / safe_close < 0.008
    df['near_fib618'] = (df['close'] - fib618).abs() / safe_close < 0.008
    df['near_fib100'] = (df['close'] - fib100).abs() / safe_close < 0.008
    df['near_fib1618'] = (df['close'] - fib1618).abs() / safe_close < 0.008

    # Order Blocks
    opens2, closes2 = df['open'].values, df['close'].values
    atr_v2 = atr_calc(df).values
    df['in_bullish_ob'] = pd.Series(False, index=df.index)
    df['in_bearish_ob'] = pd.Series(False, index=df.index)
    for i in range(2, len(df) - 2):
        a = atr_v2[i]
        if np.isnan(a) or a == 0: continue
        if closes2[i] < opens2[i] and closes2[i + 2] - closes2[i] > 2.0 * a:
            df['in_bullish_ob'] |= (df['close'] >= min(opens2[i], closes2[i])) & (df['close'] <= max(opens2[i], closes2[i]))
        if closes2[i] > opens2[i] and closes2[i] - closes2[i + 2] > 2.0 * a:
            df['in_bearish_ob'] |= (df['close'] >= min(opens2[i], closes2[i])) & (df['close'] <= max(opens2[i], closes2[i]))

    # RSI divergence
    rsi_v2 = df['rsi'].values; cv2 = df['close'].values
    rb = [False] * len(df); rr = [False] * len(df); rhb = [False] * len(df); rhr = [False] * len(df)
    for i in range(55, len(df)):
        p = i - 5
        if np.isnan(rsi_v2[i]) or np.isnan(rsi_v2[p]): continue
        if cv2[i] < cv2[p] and rsi_v2[i] > rsi_v2[p] and rsi_v2[i] < 40: rb[i] = True
        if cv2[i] > cv2[p] and rsi_v2[i] < rsi_v2[p] and rsi_v2[i] > 60: rr[i] = True
        if cv2[i] > cv2[p] and rsi_v2[i] < rsi_v2[p] and 30 < rsi_v2[i] < 55: rhb[i] = True
        if cv2[i] < cv2[p] and rsi_v2[i] > rsi_v2[p] and 45 < rsi_v2[i] < 70: rhr[i] = True
    df['rsi_bull_div'] = rb; df['rsi_bear_div'] = rr
    df['rsi_hidden_bull_div'] = rhb; df['rsi_hidden_bear_div'] = rhr
    is_up = df['close'] > df['ema200']
    df['rsi_trend_bull_zone'] = is_up & (df['rsi'] >= 30) & (df['rsi'] <= 50)
    df['rsi_trend_bear_zone'] = (~is_up) & (df['rsi'] >= 50) & (df['rsi'] <= 70)

    # BOS/CHoCH
    bu = [False] * len(df); bd = [False] * len(df); ch = [False] * len(df)
    tr2 = 'neutral'; hv3, lv3 = df['high'].values, df['low'].values
    for i in range(5, len(df) - 5):
        if hv3[i] == max(hv3[i - 5:i + 6]):
            if tr2 == 'bullish': bu[i] = True
            elif tr2 == 'bearish': ch[i] = True
            tr2 = 'bullish'
        if lv3[i] == min(lv3[i - 5:i + 6]):
            if tr2 == 'bearish': bd[i] = True
            elif tr2 == 'bullish': ch[i] = True
            tr2 = 'bearish'
    df['bos_up'] = bu; df['bos_down'] = bd; df['choch'] = ch

    # 4H Bias
    if not df_4h.empty:
        e4_21 = ema(df_4h['close'], 21)
        e4_55 = ema(df_4h['close'], 55)
        e4_bull = (df_4h['close'] > e4_21) & (e4_21 > e4_55)
        e4_bear = (df_4h['close'] < e4_21) & (e4_21 < e4_55)
        e4_bull_1h = e4_bull.resample('1h').ffill().reindex(df.index, method='ffill').fillna(False)
        e4_bear_1h = e4_bear.resample('1h').ffill().reindex(df.index, method='ffill').fillna(False)
        above_d200 = df['close'] > df['ema200']
        df['bias_bullish_4h'] = e4_bull_1h & above_d200
        df['bias_bearish_4h'] = e4_bear_1h & (~above_d200)
        df['bias_bullish_4h_weak'] = e4_bull_1h
        df['bias_bearish_4h_weak'] = e4_bear_1h
    else:
        df['bias_bullish_4h'] = False; df['bias_bearish_4h'] = False
        df['bias_bullish_4h_weak'] = False; df['bias_bearish_4h_weak'] = False

    # Funding
    df['funding_extreme_long'] = False; df['funding_extreme_short'] = False
    if funding_df is not None and not funding_df.empty:
        fr = funding_df['funding_rate'].resample('1h').ffill().reindex(df.index, method='ffill')
        df['funding_extreme_long'] = fr > 0.0005
        df['funding_extreme_short'] = fr < -0.0001

    # OI
    df['oi_confirm_long'] = False; df['oi_confirm_short'] = False
    if oi_df is not None and not oi_df.empty:
        oi_s = oi_df['oi'].resample('1h').last().reindex(df.index, method='ffill')
        oi_ch = oi_s.pct_change()
        df['oi_confirm_long'] = (df['close'].pct_change() > 0) & (oi_ch > 0.005)
        df['oi_confirm_short'] = (df['close'].pct_change() < 0) & (oi_ch > 0.005)

    # Liquidations (empty for now)
    df['major_long_liq'] = False; df['major_short_liq'] = False

    return df.dropna(subset=['ema200', 'rsi', 'atr'])

# ════════════════════════════════════════════════════════
# REGIME ENGINE
# ════════════════════════════════════════════════════════
def price_structure(df_daily, lookback=20):
    if df_daily is None or len(df_daily) < lookback:
        return 'neutral'
    d = df_daily.tail(lookback)
    highs = d['high'].values; lows = d['low'].values
    n = len(highs)
    ph, pl = [], []
    for i in range(2, n - 2):
        if highs[i] == max(highs[i - 2:i + 3]): ph.append(highs[i])
        if lows[i] == min(lows[i - 2:i + 3]): pl.append(lows[i])
    if len(ph) >= 2 and len(pl) >= 2:
        hh = ph[-1] > ph[-2]; hl = pl[-1] > pl[-2]
        lh = ph[-1] < ph[-2]; ll = pl[-1] < pl[-2]
        if hh and hl: return 'bull'
        if lh and ll: return 'bear'
        if hh and ll: return 'neutral'
        if lh and hl: return 'ranging'
    return 'neutral'

def adx_trend_strength(df_daily, period=14):
    if df_daily is None or len(df_daily) < period * 2:
        return 25.0
    h = df_daily['high']; l = df_daily['low']; c = df_daily['close']
    up = h.diff(); dn = -l.diff()
    pdm = up.where((up > dn) & (up > 0), 0.0)
    ndm = dn.where((dn > up) & (dn > 0), 0.0)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr14 = tr.ewm(span=period, adjust=False).mean()
    pdi = 100 * pdm.ewm(span=period, adjust=False).mean() / atr14.replace(0, np.nan)
    ndi = 100 * ndm.ewm(span=period, adjust=False).mean() / atr14.replace(0, np.nan)
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)
    adx = dx.ewm(span=period, adjust=False).mean()
    return float(adx.iloc[-1]) if not np.isnan(adx.iloc[-1]) else 25.0

def detect_regime(df, df_4h=None, df_1d=None):
    price = float(df['close'].iloc[-1])
    ema50_1d = float(df.attrs.get('d_ema50_price', df['ema50'].iloc[-1]))
    ema200_1d = float(df.attrs.get('d_ema200_price', df['ema200'].iloc[-1]))
    slope_1d = float(df.attrs.get('d_ema200_slope', 0.0))
    above_vah = bool(df['above_vah'].iloc[-1])
    vah = float(df['vah'].iloc[-1])
    val = float(df['val'].iloc[-1])
    inside_va = val <= price <= vah
    reasons = []
    bull_votes = 0; bear_votes = 0; ranging_votes = 0

    d_golden = ema50_1d > ema200_1d
    if d_golden:
        bull_votes += 2
        reasons.append(f"[S1] ✅ 1D GOLDEN CROSS: EMA50(${ema50_1d:,.0f}) > EMA200(${ema200_1d:,.0f}) → +2 bull")
    else:
        bear_votes += 2
        reasons.append(f"[S1] ❌ 1D DEATH CROSS: EMA50(${ema50_1d:,.0f}) < EMA200(${ema200_1d:,.0f}) → +2 bear")

    if slope_1d > 0.003:
        bull_votes += 1
        reasons.append(f"[S1+] EMA200 rising {slope_1d*100:+.2f}%/20d → +1 bull")
    elif slope_1d < -0.003:
        bear_votes += 1
        reasons.append(f"[S1+] EMA200 falling {slope_1d*100:+.2f}%/20d → +1 bear")
    else:
        ranging_votes += 1
        reasons.append(f"[S1+] EMA200 flat {slope_1d*100:+.2f}%/20d → +1 ranging")

    d_above_50 = price > ema50_1d; d_above_200 = price > ema200_1d
    if d_above_50 and d_above_200:
        bull_votes += 1; reasons.append("[S2] ✅ Price above both 1D EMAs → +1 bull")
    elif not d_above_50 and not d_above_200:
        bear_votes += 1; reasons.append("[S2] ❌ Price below both 1D EMAs → +1 bear")
    else:
        ranging_votes += 1; reasons.append("[S2] ↔️ Price between 1D EMAs → +1 ranging")

    if df_4h is not None and not df_4h.empty and len(df_4h) >= 55:
        h4_e21 = float(df_4h['close'].ewm(span=21, adjust=False).mean().iloc[-1])
        h4_e55 = float(df_4h['close'].ewm(span=55, adjust=False).mean().iloc[-1])
        if h4_e21 > h4_e55:
            bull_votes += 1; reasons.append(f"[S3] ✅ 4H EMA21(${h4_e21:,.0f}) > EMA55(${h4_e55:,.0f}) → +1 bull")
        else:
            bear_votes += 1; reasons.append(f"[S3] ❌ 4H EMA21(${h4_e21:,.0f}) < EMA55(${h4_e55:,.0f}) → +1 bear")
    else:
        h4_golden = bool(df['bias_bullish_4h_weak'].iloc[-1]) if 'bias_bullish_4h_weak' in df.columns else d_above_50
        if h4_golden:
            bull_votes += 1; reasons.append("[S3] ✅ 4H bias bullish (fallback) → +1 bull")
        else:
            bear_votes += 1; reasons.append("[S3] ❌ 4H bias bearish (fallback) → +1 bear")

    structure = price_structure(df_1d if df_1d is not None else df, lookback=30)
    if structure == 'bull':
        bull_votes += 1; reasons.append("[S4] ✅ 1D: Higher Highs + Higher Lows → +1 bull")
    elif structure == 'bear':
        bear_votes += 1; reasons.append("[S4] ❌ 1D: Lower Highs + Lower Lows → +1 bear")
    else:
        ranging_votes += 1; reasons.append(f"[S4] ↔️ 1D: {structure} structure → +1 ranging")

    adx = adx_trend_strength(df_1d if df_1d is not None else df, period=14)
    if adx > 25:
        if bull_votes > bear_votes:
            bull_votes += 1; reasons.append(f"[S5] ✅ ADX={adx:.1f} strong → confirms bull +1")
        elif bear_votes > bull_votes:
            bear_votes += 1; reasons.append(f"[S5] ✅ ADX={adx:.1f} strong → confirms bear +1")
        else:
            reasons.append(f"[S5] ADX={adx:.1f} strong, tied — no extra vote")
    elif adx < 20:
        ranging_votes += 2; reasons.append(f"[S5] ↔️ ADX={adx:.1f} weak → +2 ranging")
    else:
        ranging_votes += 1; reasons.append(f"[S5] ↔️ ADX={adx:.1f} moderate → +1 ranging")

    if above_vah:
        reasons.append(f"[VP] Above VAH(${vah:,.0f}) — bullish zone ✅")
    elif inside_va:
        reasons.append(f"[VP] Inside Value Area (${val:,.0f}–${vah:,.0f}) ↔️")
    else:
        reasons.append(f"[VP] Below VAL(${val:,.0f}) — bearish zone ❌")

    reasons.append(f"[SCORE] Bull={bull_votes} | Bear={bear_votes} | Ranging={ranging_votes}")

    if ranging_votes >= 4 or (ranging_votes >= 3 and adx < 22):
        regime = "RANGING"
    elif bull_votes >= 5 and above_vah:
        regime = "STRONG_BULL"
    elif bull_votes >= 4:
        regime = "STRONG_BULL"
    elif bull_votes >= 2 and bull_votes > bear_votes and ranging_votes < 3:
        if bull_votes >= 3 and d_above_50 and above_vah:
            regime = "STRONG_BULL"
        else:
            regime = "WEAK_BULL"
    elif bear_votes >= 4:
        regime = "BEAR"
    elif bear_votes >= 2 and bear_votes > bull_votes and ranging_votes < 3:
        regime = "BEAR"
    elif ranging_votes >= 2:
        regime = "RANGING"
    else:
        regime = "WEAK_BULL" if d_golden else "BEAR"

    return regime, reasons, adx

def detect_local_structure(df, lookback_bars=48, tf_label='1H'):
    if len(df) < lookback_bars + 10:
        return 'ranging'
    recent = df.tail(lookback_bars)
    e8 = float(recent['ema8'].iloc[-1])
    e21 = float(recent['ema21'].iloc[-1])
    e55 = float(recent['ema55'].iloc[-1])
    bull_aligned = e8 > e21 > e55
    bear_aligned = e8 < e21 < e55
    tangled = not bull_aligned and not bear_aligned
    atr_now = float(recent['atr'].iloc[-1])
    atr_mean = float(recent['atr'].mean())
    atr_expanding = atr_now > atr_mean * 1.2
    atr_contracting = atr_now < atr_mean * 0.85
    price_range_pct = (recent['high'].max() - recent['low'].min()) / recent['close'].mean()
    tight_threshold = 0.05 if tf_label == '4H' else 0.03
    tight_range = price_range_pct < tight_threshold
    rsi_max = float(recent['rsi'].max()); rsi_min = float(recent['rsi'].min())
    rsi_oscillating = (rsi_max - rsi_min) > 25 and 35 < float(recent['rsi'].mean()) < 65
    highs = recent['high'].values; lows = recent['low'].values
    n = len(highs); ph, pl = [], []
    for i in range(2, n - 2):
        if highs[i] == max(highs[i - 2:i + 3]): ph.append(highs[i])
        if lows[i] == min(lows[i - 2:i + 3]): pl.append(lows[i])
    hh_hl = len(ph) >= 2 and len(pl) >= 2 and ph[-1] > ph[-2] and pl[-1] > pl[-2]
    lh_ll = len(ph) >= 2 and len(pl) >= 2 and ph[-1] < ph[-2] and pl[-1] < pl[-2]
    e8_s = recent['ema8']; e21_s = recent['ema21']
    recent_cross_up = (len(e8_s) >= 4 and float(e8_s.iloc[-1]) > float(e21_s.iloc[-1]) and float(e8_s.iloc[-3]) < float(e21_s.iloc[-3]))

    if bull_aligned and atr_expanding and hh_hl: return 'trending_bull'
    elif bear_aligned and atr_expanding and lh_ll: return 'trending_bear'
    elif recent_cross_up and not bear_aligned: return 'recovering'
    elif bull_aligned and atr_expanding and not tight_range: return 'trending_bull'
    elif bear_aligned and atr_expanding and not tight_range: return 'trending_bear'
    elif tangled or tight_range or atr_contracting or rsi_oscillating: return 'ranging'
    elif bull_aligned: return 'trending_bull'
    elif bear_aligned: return 'trending_bear'
    else: return 'ranging'

def get_regime_config(regime, base_weights):
    cfg = REGIME_CONFIGS.get(regime, REGIME_CONFIGS["RANGING"])
    w = dict(base_weights)
    w.update(cfg.get("weights_override", {}))
    return {
        "weights": w,
        "enable_longs": cfg["enable_longs"],
        "enable_shorts": cfg["enable_shorts"],
        "min_score_long": cfg["min_score_long"],
        "min_score_short": cfg["min_score_short"],
        "atr_sl_mult": cfg["atr_sl_mult"],
        "atr_tp_mult": cfg["atr_tp_mult"],
        "description": cfg["description"],
        "emoji": cfg["emoji"],
    }

def compute_scores_regime(df, regime, base_weights, min_cats=2, trend_req=True, h1_structure=None, h4_structure=None):
    rcfg = get_regime_config(regime, base_weights)
    w = rcfg["weights"]
    min_score_l = rcfg["min_score_long"]; min_score_s = rcfg["min_score_short"]
    enable_l = rcfg["enable_longs"]; enable_s = rcfg["enable_shorts"]

    tl = pd.Series(0.0, index=df.index); ts = pd.Series(0.0, index=df.index)
    zl = pd.Series(0.0, index=df.index); zs = pd.Series(0.0, index=df.index)
    ml = pd.Series(0.0, index=df.index); ms = pd.Series(0.0, index=df.index)
    pl = pd.Series(0.0, index=df.index); ps = pd.Series(0.0, index=df.index)

    tl += df["bias_bullish_4h"].astype(float) * w.get("4h_bias", 3.0)
    ts += df["bias_bearish_4h"].astype(float) * w.get("4h_bias", 3.0)
    bull_e = (df["ema8"] > df["ema21"]) & (df["ema21"] > df["ema55"])
    bear_e = (df["ema8"] < df["ema21"]) & (df["ema21"] < df["ema55"])
    tl += bull_e.astype(float) * w.get("ema_ribbon", 2.0)
    ts += bear_e.astype(float) * w.get("ema_ribbon", 2.0)
    tl += (df["close"] > df["ema50"]).astype(float) * w.get("ema50", 2.5)
    ts += (df["close"] < df["ema50"]).astype(float) * w.get("ema50", 2.5)
    tl += (df["close"] > df["ema200"]).astype(float) * w.get("ema200", 3.0)
    ts += (df["close"] < df["ema200"]).astype(float) * w.get("ema200", 3.0)
    tl += df["bos_up"].astype(float) * w.get("bos", 2.5)
    ts += df["bos_down"].astype(float) * w.get("bos", 2.5)
    tl += df["above_vah"].astype(float) * w.get("vah_bias", 2.0)
    ts += df["below_vah"].astype(float) * w.get("vah_bias", 2.0)

    zl += df["near_support"].astype(float) * w.get("support_resistance", 2.5)
    zs += df["near_resistance"].astype(float) * w.get("support_resistance", 2.5)
    zl += df["near_fib618"].astype(float) * w.get("fib618", 2.0)
    zs += df["near_fib618"].astype(float) * w.get("fib618", 2.0)
    zl += df["near_fib50"].astype(float) * w.get("fib50", 1.5)
    zs += df["near_fib50"].astype(float) * w.get("fib50", 1.5)
    zl += df["near_fib382"].astype(float) * w.get("fib382", 1.5)
    zs += df["near_fib382"].astype(float) * w.get("fib382", 1.5)
    zl += df["in_bullish_ob"].astype(float) * w.get("order_blocks", 2.5)
    zs += df["in_bearish_ob"].astype(float) * w.get("order_blocks", 2.5)
    zl += (df["close"] < df["vwap"]).astype(float) * w.get("vwap", 1.0)
    zs += (df["close"] > df["vwap"]).astype(float) * w.get("vwap", 1.0)
    zl += df["near_poc"].astype(float) * w.get("volume_profile", 3.0)
    zl += df["near_val"].astype(float) * w.get("volume_profile", 3.0)
    zs += df["near_vah"].astype(float) * w.get("volume_profile", 3.0)
    zl += df["avwap_bull_conf"].astype(float) * w.get("avwap_anchor", 2.5)
    zs += df["avwap_bear_conf"].astype(float) * w.get("avwap_anchor", 2.5)
    zs += df["near_fib100"].astype(float) * w.get("fib_ext", 1.5)
    zs += df["near_fib1618"].astype(float) * w.get("fib_ext", 1.5)

    ml += (df["rsi"] < 40).astype(float) * w.get("rsi", 2.0)
    ms += (df["rsi"] > 60).astype(float) * w.get("rsi", 2.0)
    ml += df["rsi_trend_bull_zone"].astype(float) * (w.get("rsi", 2.0) * 0.5)
    ms += df["rsi_trend_bear_zone"].astype(float) * (w.get("rsi", 2.0) * 0.5)
    ml += df["rsi_bull_div"].astype(float) * w.get("rsi_div", 2.5)
    ms += df["rsi_bear_div"].astype(float) * w.get("rsi_div", 2.5)
    ml += df["rsi_hidden_bull_div"].astype(float) * w.get("rsi_hidden_div", 2.0)
    ms += df["rsi_hidden_bear_div"].astype(float) * w.get("rsi_hidden_div", 2.0)
    cvd_up = df["cvd"].diff() > 0; cvd_dn = df["cvd"].diff() < 0
    ml += cvd_up.astype(float) * w.get("cvd", 2.0)
    ms += cvd_dn.astype(float) * w.get("cvd", 2.0)
    ml += df["cvd_bull_div"].astype(float) * w.get("cvd_div", 2.5)
    ms += df["cvd_bear_div"].astype(float) * w.get("cvd_div", 2.5)
    ml += df["real_buying"].astype(float) * w.get("real_buying", 2.0)
    ms += df["real_selling"].astype(float) * w.get("real_buying", 2.0)
    ml += df["vol_confirm"].astype(float) * w.get("volume", 0.5)
    ms += df["vol_confirm"].astype(float) * w.get("volume", 0.5)
    ml += df["mfi_bull_div"].astype(float) * w.get("mfi", 2.0)
    ms += df["mfi_bear_div"].astype(float) * w.get("mfi", 2.0)
    ml += df["mfi_hidden_bull"].astype(float) * w.get("mfi", 2.0)
    ms += df["mfi_hidden_bear"].astype(float) * w.get("mfi", 2.0)
    ml += df["mfi_oversold"].astype(float) * w.get("mfi", 2.0) * 0.5
    ms += df["mfi_overbought"].astype(float) * w.get("mfi", 2.0) * 0.5
    ml += df["stoch_oversold"].astype(float) * w.get("stochastic", 1.5)
    ms += df["stoch_overbought"].astype(float) * w.get("stochastic", 1.5)
    ml += df["stoch_bull_cross"].astype(float) * w.get("stochastic", 1.5)
    ms += df["stoch_bear_cross"].astype(float) * w.get("stochastic", 1.5)
    ml += df["bull_flag"].astype(float) * w.get("bull_flag", 2.0)

    pl += df["choch"].astype(float) * w.get("choch", 1.0)
    ps += df["choch"].astype(float) * w.get("choch", 1.0)
    pl += df["major_long_liq"].astype(float) * w.get("liquidations", 2.0)
    ps += df["major_short_liq"].astype(float) * w.get("liquidations", 2.0)
    pl += df["funding_extreme_short"].astype(float) * w.get("funding", 1.5)
    ps += df["funding_extreme_long"].astype(float) * w.get("funding", 1.5)
    pl += df["oi_confirm_long"].astype(float) * w.get("oi", 1.5)
    ps += df["oi_confirm_short"].astype(float) * w.get("oi", 1.5)

    df["long_score"] = tl + zl + ml + pl
    df["short_score"] = ts + zs + ms + ps

    def cat_gate(tl_, zl_, ml_, pl_, min_score, enable):
        if not enable: return pd.Series(False, index=tl_.index)
        cats = (tl_ > 0).astype(int) + (zl_ > 0).astype(int) + (ml_ > 0).astype(int) + (pl_ > 0).astype(int)
        s_ok = (tl_ + zl_ + ml_ + pl_) >= min_score
        c_ok = cats >= min_cats
        t_ok = (tl_ > 0) if trend_req else pd.Series(True, index=tl_.index)
        return s_ok & c_ok & t_ok

    long_sig = cat_gate(tl, zl, ml, pl, min_score_l, enable_l)
    short_sig = cat_gate(ts, zs, ms, ps, min_score_s, enable_s)

    df["long_signal"] = long_sig
    df["short_signal"] = short_sig
    df["trend_l"] = tl; df["trend_s"] = ts
    df["zone_l"] = zl; df["zone_s"] = zs
    df["mom_l"] = ml; df["mom_s"] = ms
    df["pos_l"] = pl; df["pos_s"] = ps
    return df

# ════════════════════════════════════════════════════════
# CHARTING
# ════════════════════════════════════════════════════════
def build_price_chart(df, show_signals=True, show_ema=True, show_vp=True):
    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        row_heights=[0.55, 0.15, 0.15, 0.15],
        vertical_spacing=0.02,
        subplot_titles=('Price + Indicators', 'RSI', 'MFI + Stoch', 'Volume + CVD'),
    )

    # Candlestick
    fig.add_trace(go.Candlestick(
        x=df.index, open=df['open'], high=df['high'],
        low=df['low'], close=df['close'],
        name='Price', increasing_line_color='#00e676',
        decreasing_line_color='#ff1744',
    ), row=1, col=1)

    # EMAs
    if show_ema:
        for col, color, name in [
            ('ema8', '#ff9800', 'EMA8'),
            ('ema21', '#2196f3', 'EMA21'),
            ('ema55', '#9c27b0', 'EMA55'),
            ('ema50', '#ffd600', '1D EMA50'),
            ('ema200', '#f44336', '1D EMA200'),
        ]:
            if col in df.columns:
                fig.add_trace(go.Scatter(
                    x=df.index, y=df[col], name=name,
                    line=dict(color=color, width=1.5 if col in ('ema50', 'ema200') else 1),
                    opacity=0.9,
                ), row=1, col=1)

    # VWAP
    if 'vwap' in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df['vwap'], name='VWAP',
            line=dict(color='#26c6da', width=1, dash='dot'),
        ), row=1, col=1)

    # Volume Profile lines
    if show_vp and 'poc' in df.columns:
        for col, color, name in [
            ('poc', '#ffd600', 'POC'), ('vah', '#4caf50', 'VAH'), ('val', '#f44336', 'VAL'),
        ]:
            fig.add_hline(y=float(df[col].iloc[-1]), line_color=color,
                          line_dash='dash', line_width=1, annotation_text=name,
                          annotation_position='right', row=1, col=1)

    # Buy/Sell signals
    if show_signals:
        long_idx = df[df['long_signal'] == True].index
        short_idx = df[df['short_signal'] == True].index
        if len(long_idx):
            fig.add_trace(go.Scatter(
                x=long_idx, y=df.loc[long_idx, 'low'] * 0.998,
                mode='markers', name='Long Signal',
                marker=dict(symbol='triangle-up', size=12, color='#00e676'),
            ), row=1, col=1)
        if len(short_idx):
            fig.add_trace(go.Scatter(
                x=short_idx, y=df.loc[short_idx, 'high'] * 1.002,
                mode='markers', name='Short Signal',
                marker=dict(symbol='triangle-down', size=12, color='#ff1744'),
            ), row=1, col=1)

    # RSI
    if 'rsi' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['rsi'], name='RSI',
                                  line=dict(color='#ab47bc', width=1.5)), row=2, col=1)
        fig.add_hline(y=70, line_color='#ff1744', line_dash='dot', line_width=1, row=2, col=1)
        fig.add_hline(y=30, line_color='#00e676', line_dash='dot', line_width=1, row=2, col=1)
        fig.add_hline(y=50, line_color='#546e7a', line_dash='dot', line_width=0.5, row=2, col=1)

    # MFI + Stoch
    if 'mfi' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['mfi'], name='MFI',
                                  line=dict(color='#26c6da', width=1.5)), row=3, col=1)
    if 'stoch_k' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['stoch_k'], name='Stoch %K',
                                  line=dict(color='#ffd600', width=1)), row=3, col=1)
        fig.add_hline(y=80, line_color='#ff1744', line_dash='dot', line_width=1, row=3, col=1)
        fig.add_hline(y=20, line_color='#00e676', line_dash='dot', line_width=1, row=3, col=1)

    # Volume bars
    vol_colors = ['#00e676' if c >= o else '#ff1744' for c, o in zip(df['close'], df['open'])]
    fig.add_trace(go.Bar(x=df.index, y=df['volume'], name='Volume',
                          marker_color=vol_colors, opacity=0.6), row=4, col=1)
    if 'cvd' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['cvd'], name='CVD',
                                  line=dict(color='#ff9800', width=1.5)), row=4, col=1)

    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='#010409', plot_bgcolor='#0d1117',
        xaxis_rangeslider_visible=False,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1, font=dict(size=10)),
        height=750,
        margin=dict(l=10, r=60, t=30, b=10),
        font=dict(family='monospace', size=11),
    )
    fig.update_yaxes(gridcolor='#21262d', zerolinecolor='#30363d')
    fig.update_xaxes(gridcolor='#21262d')
    return fig

def build_score_gauge(long_score, short_score, min_long, min_short):
    fig = go.Figure()
    fig.add_trace(go.Indicator(
        mode="gauge+number",
        value=long_score,
        title={'text': "Long Score", 'font': {'color': '#00e676', 'size': 13}},
        number={'font': {'color': '#00e676', 'size': 28}},
        gauge={
            'axis': {'range': [0, 20], 'tickcolor': '#8b949e'},
            'bar': {'color': '#00e676'},
            'bgcolor': '#161b22',
            'threshold': {'line': {'color': '#ffd600', 'width': 3}, 'value': min_long},
            'steps': [
                {'range': [0, min_long], 'color': '#1a2233'},
                {'range': [min_long, 20], 'color': '#0d2a1a'},
            ],
        },
        domain={'x': [0, 0.45], 'y': [0, 1]},
    ))
    fig.add_trace(go.Indicator(
        mode="gauge+number",
        value=short_score,
        title={'text': "Short Score", 'font': {'color': '#ff1744', 'size': 13}},
        number={'font': {'color': '#ff1744', 'size': 28}},
        gauge={
            'axis': {'range': [0, 20], 'tickcolor': '#8b949e'},
            'bar': {'color': '#ff1744'},
            'bgcolor': '#161b22',
            'threshold': {'line': {'color': '#ffd600', 'width': 3}, 'value': min_short},
            'steps': [
                {'range': [0, min_short], 'color': '#1a2233'},
                {'range': [min_short, 20], 'color': '#2a0d0d'},
            ],
        },
        domain={'x': [0.55, 1], 'y': [0, 1]},
    ))
    fig.update_layout(
        template='plotly_dark', paper_bgcolor='#0d1117', height=200,
        margin=dict(l=10, r=10, t=30, b=10),
    )
    return fig

# ════════════════════════════════════════════════════════
# SIDEBAR
# ════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ₿ BTC Strategy v8.5")
    st.markdown("*BitcoinHyper Framework*")
    st.divider()

    page = st.radio("📋 Navigation", [
        "🔴 Live Signal",
        "📊 Backtest",
        "🧠 Learning Report",
        "📅 Trade History",
        "⚙️ Configuration",
    ], label_visibility='collapsed')

    st.divider()
    st.markdown("**⚙️ Quick Settings**")
    period = st.selectbox("Backtest Period", ['1M', '3M', '6M', '1Y', '3Y'], index=3)
    tf = st.selectbox("Timeframe", ['1H', '4H', '1D'], index=0)
    init_cash = st.number_input("Initial Capital ($)", value=10000, step=1000)
    min_score = st.slider("Min Score Threshold", 3.0, 10.0, 5.0, 0.5)
    enable_shorts = st.toggle("Enable Shorts", value=True)

    st.divider()
    auto_refresh = st.toggle("🔄 Auto Refresh (60s)", value=False)
    if st.button("🔃 Refresh Now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ════════════════════════════════════════════════════════
# MAIN DATA LOADING
# ════════════════════════════════════════════════════════
@st.cache_data(ttl=300, show_spinner=False)
def load_all_data(days_back=395):
    df_1h = fetch_ohlcv_binance('BTCUSDT', '1h', days_back + 30)
    df_4h = fetch_ohlcv_binance('BTCUSDT', '4h', days_back + 60)
    df_1d = fetch_ohlcv_binance('BTCUSDT', '1d', days_back + 250)
    funding_df = fetch_funding()
    oi_df = fetch_oi()
    return df_1h, df_4h, df_1d, funding_df, oi_df

days_back = PERIOD_DAYS[period]

with st.spinner("📡 Loading market data..."):
    df_1h, df_4h, df_1d, funding_df, oi_df = load_all_data(days_back)

if df_1h.empty:
    st.error("❌ Failed to load data from Binance. Check connectivity.")
    st.stop()

with st.spinner("⚙️ Computing indicators..."):
    df = compute_indicators_real(df_1h, df_4h, df_1d, funding_df, oi_df)
    regime, regime_reasons, adx_val = detect_regime(df, df_4h, df_1d)
    rcfg = get_regime_config(regime, CAT_WEIGHTS)
    h4_struct = detect_local_structure(df_4h, 30, '4H') if not df_4h.empty else 'unknown'
    h1_struct = detect_local_structure(df, 48, '1H')
    df = compute_scores_regime(df, regime, CAT_WEIGHTS, h1_structure=h1_struct, h4_structure=h4_struct)

# Trim to period
cutoff = pd.Timestamp.now() - pd.Timedelta(days=days_back)
df_bt = df[df.index >= cutoff].copy()

# Latest row
latest = df.iloc[-1]
live_price = get_live_price() or float(df['close'].iloc[-1])

# ════════════════════════════════════════════════════════
# PAGE: LIVE SIGNAL
# ════════════════════════════════════════════════════════
if page == "🔴 Live Signal":
    st.markdown(f"## 🔴 Live Signal — BTC/USDT")
    col_price, col_sig, col_regime = st.columns([2, 2, 3])

    with col_price:
        price_chg = (live_price - float(df['close'].iloc[-24])) / float(df['close'].iloc[-24]) * 100 if len(df) > 24 else 0
        st.metric("💰 BTC Price", f"${live_price:,.2f}", f"{price_chg:+.2f}%")
        st.metric("📊 ATR", f"${float(latest.get('atr', 0)):,.0f}")
        st.metric("📈 Volume Ratio", f"{float(latest.get('vol_ratio', 1)):.2f}x")

    lsig = bool(latest.get('long_signal', False))
    ssig = bool(latest.get('short_signal', False))
    with col_sig:
        if lsig:
            st.markdown('<div class="regime-badge STRONG_BULL">🟢 LONG SIGNAL</div>', unsafe_allow_html=True)
        elif ssig:
            st.markdown('<div class="regime-badge BEAR">🔴 SHORT SIGNAL</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="regime-badge UNKNOWN">⚪ NO SIGNAL</div>', unsafe_allow_html=True)

        ls = float(latest.get('long_score', 0)); ss_ = float(latest.get('short_score', 0))
        st.metric("Long Score", f"{ls:.2f}", f"Threshold: {rcfg['min_score_long']}")
        st.metric("Short Score", f"{ss_:.2f}", f"Threshold: {rcfg['min_score_short']}")

    with col_regime:
        st.markdown(f'<div class="regime-badge {regime}">{rcfg["emoji"]} {regime}</div>', unsafe_allow_html=True)
        st.caption(rcfg['description'])
        st.markdown(f"**ADX:** {adx_val:.1f} | **4H:** {h4_struct.replace('_', ' ').title()} | **1H:** {h1_struct.replace('_', ' ').title()}")
        sl_mult = rcfg['atr_sl_mult']; tp_mult = rcfg['atr_tp_mult']
        st.markdown(f"**SL:** {sl_mult}x ATR | **TP:** {tp_mult}x ATR | **R:R** = 1:{tp_mult/sl_mult:.1f}")

    st.divider()

    # Score gauges
    gauge_col, details_col = st.columns([2, 3])
    with gauge_col:
        st.plotly_chart(
            build_score_gauge(ls, ss_, rcfg['min_score_long'], rcfg['min_score_short']),
            use_container_width=True
        )

        # Category breakdown
        st.markdown("#### 📊 Category Breakdown")
        tl_ = float(latest.get('trend_l', 0)); ts_ = float(latest.get('trend_s', 0))
        zl_ = float(latest.get('zone_l', 0)); zs_ = float(latest.get('zone_s', 0))
        ml_ = float(latest.get('mom_l', 0)); ms_ = float(latest.get('mom_s', 0))
        pl_ = float(latest.get('pos_l', 0)); ps_ = float(latest.get('pos_s', 0))

        cats = pd.DataFrame({
            'Category': ['📈 Trend', '📍 Zone', '⚡ Momentum', '🎯 Positioning'],
            'Long': [tl_, zl_, ml_, pl_],
            'Short': [ts_, zs_, ms_, ps_],
        })
        st.dataframe(cats.set_index('Category').style.format("{:.2f}")
                     .background_gradient(cmap='RdYlGn', subset=['Long'])
                     .background_gradient(cmap='RdYlGn_r', subset=['Short']),
                     use_container_width=True)

    with details_col:
        # Entry plan
        atr_v = float(latest.get('atr', 0))
        if lsig:
            sl_p = live_price - atr_v * sl_mult
            tp_p = live_price + atr_v * tp_mult
            st.markdown(f"""<div class="entry-plan">
            <b>🟢 LONG ENTRY PLAN</b><br>
            Entry: <b>${live_price:,.2f}</b> &nbsp;|&nbsp;
            SL: <b style="color:#ff1744">${sl_p:,.2f}</b> ({(live_price-sl_p)/live_price*100:.1f}%) &nbsp;|&nbsp;
            TP: <b style="color:#00e676">${tp_p:,.2f}</b> (+{(tp_p-live_price)/live_price*100:.1f}%)<br>
            R:R = 1:{tp_mult/sl_mult:.1f}
            </div>""", unsafe_allow_html=True)
        elif ssig:
            sl_p = live_price + atr_v * sl_mult
            tp_p = live_price - atr_v * tp_mult
            st.markdown(f"""<div class="entry-plan short">
            <b>🔴 SHORT ENTRY PLAN</b><br>
            Entry: <b>${live_price:,.2f}</b> &nbsp;|&nbsp;
            SL: <b style="color:#ff1744">${sl_p:,.2f}</b> &nbsp;|&nbsp;
            TP: <b style="color:#00e676">${tp_p:,.2f}</b><br>
            R:R = 1:{tp_mult/sl_mult:.1f}
            </div>""", unsafe_allow_html=True)

        # Volume Profile
        poc_v = float(latest.get('poc', 0)); vah_v = float(latest.get('vah', 0)); val_v = float(latest.get('val', 0))
        above_vah = bool(latest.get('above_vah', False))
        st.markdown(f"""**📦 Volume Profile** &nbsp; {'🟢 Above VAH (Bullish)' if above_vah else '🔴 Below VAH (Bearish)'}  
        POC: **${poc_v:,.0f}** | VAH: **${vah_v:,.0f}** | VAL: **${val_v:,.0f}**""")

        # 1D EMA
        e50 = float(df.attrs.get('d_ema50_price', 0)); e200 = float(df.attrs.get('d_ema200_price', 0))
        cross = '🟢 GOLDEN CROSS' if e50 > e200 else '🔴 DEATH CROSS'
        st.markdown(f"**{cross}** | 1D EMA50: ${e50:,.0f} | 1D EMA200: ${e200:,.0f}")

    st.divider()

    # Regime reasoning
    with st.expander("🔍 Regime Detection Reasoning", expanded=False):
        for r in regime_reasons:
            color = "🟢" if "bull" in r.lower() else ("🔴" if "bear" in r.lower() else "⚪")
            st.markdown(f"{color} `{r}`")

    # Indicator status table
    st.markdown("### 📋 Indicator Status")
    indicators = [
        ('4H Bias',            bool(latest.get('bias_bullish_4h')),      bool(latest.get('bias_bearish_4h')),     5),
        ('EMA Ribbon',         bool(latest.get('ema8', 0) > latest.get('ema21', 0) and latest.get('ema21', 0) > latest.get('ema55', 0)),
                               bool(latest.get('ema8', 0) < latest.get('ema21', 0) and latest.get('ema21', 0) < latest.get('ema55', 0)), 5),
        ('Above EMA50 (1D)',   bool(live_price > e50),                    bool(live_price < e50),                  5),
        ('Above EMA200 (1D)',  bool(live_price > e200),                   bool(live_price < e200),                 5),
        ('BOS Up/Down',        bool(latest.get('bos_up')),                bool(latest.get('bos_down')),            5),
        ('Above VAH',          bool(latest.get('above_vah')),             bool(latest.get('below_vah')),           5),
        ('Near POC',           bool(latest.get('near_poc')),              bool(latest.get('near_poc')),            4),
        ('Near VAL',           bool(latest.get('near_val')),              False,                                   4),
        ('Near VAH',           False,                                      bool(latest.get('near_vah')),            4),
        ('AVWAP Confluence',   bool(latest.get('avwap_bull_conf')),       bool(latest.get('avwap_bear_conf')),     4),
        ('Near Support',       bool(latest.get('near_support')),          False,                                   4),
        ('Near Resistance',    False,                                      bool(latest.get('near_resistance')),     4),
        ('Fib 0.618',          bool(latest.get('near_fib618')),           bool(latest.get('near_fib618')),         4),
        ('Fib 0.500',          bool(latest.get('near_fib50')),            bool(latest.get('near_fib50')),          3),
        ('Fib 1.618 Extension',False,                                      bool(latest.get('near_fib1618')),        3),
        ('Order Block Bull',   bool(latest.get('in_bullish_ob')),         False,                                   4),
        ('Order Block Bear',   False,                                      bool(latest.get('in_bearish_ob')),       4),
        ('RSI < 40',           bool(float(latest.get('rsi', 50)) < 40),   bool(float(latest.get('rsi', 50)) > 60), 4),
        ('RSI Bull Zone',      bool(latest.get('rsi_trend_bull_zone')),   False,                                   3),
        ('RSI Bear Zone',      False,                                      bool(latest.get('rsi_trend_bear_zone')), 3),
        ('RSI Reg. Divergence',bool(latest.get('rsi_bull_div')),          bool(latest.get('rsi_bear_div')),        4),
        ('RSI Hidden Div.',    bool(latest.get('rsi_hidden_bull_div')),   bool(latest.get('rsi_hidden_bear_div')), 4),
        ('MFI Divergence',     bool(latest.get('mfi_bull_div')),          bool(latest.get('mfi_bear_div')),        4),
        ('MFI Hidden',         bool(latest.get('mfi_hidden_bull')),       bool(latest.get('mfi_hidden_bear')),     4),
        ('MFI Oversold/OB',    bool(latest.get('mfi_oversold')),          bool(latest.get('mfi_overbought')),      3),
        ('Stochastic',         bool(latest.get('stoch_oversold')),        bool(latest.get('stoch_overbought')),    3),
        ('Bull Flag',          bool(latest.get('bull_flag')),             False,                                   4),
        ('CVD Direction',      bool(float(latest.get('cvd', 0)) > 0),     bool(float(latest.get('cvd', 0)) < 0),   3),
        ('CVD Divergence',     bool(latest.get('cvd_bull_div')),          bool(latest.get('cvd_bear_div')),        4),
        ('Real Buying/Selling',bool(latest.get('real_buying')),           bool(latest.get('real_selling')),        4),
        ('Volume Confirm',     bool(latest.get('vol_confirm')),           bool(latest.get('vol_confirm')),         2),
        ('Funding Rate',       bool(latest.get('funding_extreme_short')), bool(latest.get('funding_extreme_long')), 3),
        ('OI Confirm',         bool(latest.get('oi_confirm_long')),       bool(latest.get('oi_confirm_short')),    3),
    ]

    ind_df = pd.DataFrame(indicators, columns=['Indicator', 'Bull', 'Bear', 'Rating'])
    ind_df['🟢 Bull'] = ind_df['Bull'].map({True: '🟢 YES', False: '⚫ No'})
    ind_df['🔴 Bear'] = ind_df['Bear'].map({True: '🔴 YES', False: '⚫ No'})
    ind_df['⭐ Rating'] = ind_df['Rating'].apply(lambda r: '★' * r + '☆' * (5 - r))
    st.dataframe(
        ind_df[['Indicator', '🟢 Bull', '🔴 Bear', '⭐ Rating']].set_index('Indicator'),
        use_container_width=True, height=600,
    )

    # Chart
    st.divider()
    st.markdown("### 📈 Price Chart (1H)")
    tail_bars = st.slider("Bars to show", 100, 1000, 300, 50)
    fig = build_price_chart(df.tail(tail_bars))
    st.plotly_chart(fig, use_container_width=True)

    if auto_refresh:
        time.sleep(60)
        st.cache_data.clear()
        st.rerun()

# ════════════════════════════════════════════════════════
# PAGE: BACKTEST
# ════════════════════════════════════════════════════════
elif page == "📊 Backtest":
    st.markdown(f"## 📊 Backtest — {period} | {tf}")

    try:
        import vectorbt as vbt
        HAS_VBT = True
    except ImportError:
        HAS_VBT = False

    n_longs = int(df_bt['long_signal'].sum())
    n_shorts = int(df_bt['short_signal'].sum())

    st.info(f"📊 Backtest window: **{df_bt.index[0].date()}** → **{df_bt.index[-1].date()}** ({len(df_bt):,} bars) | "
            f"Long signals: **{n_longs}** | Short signals: **{n_shorts}**")

    if n_longs + n_shorts == 0:
        st.warning("⚠️ No signals in this period. Try lowering Min Score in settings.")
    elif not HAS_VBT:
        st.warning("⚠️ vectorbt not installed. Showing signal analysis only.")

        # Signal chart
        fig = build_price_chart(df_bt.tail(500))
        st.plotly_chart(fig, use_container_width=True)

        # Monthly signal distribution
        st.markdown("### 📅 Monthly Signal Distribution")
        monthly_sigs = df_bt.resample('ME').agg({'long_signal': 'sum', 'short_signal': 'sum'})
        monthly_sigs.columns = ['Long Signals', 'Short Signals']
        monthly_sigs.index = monthly_sigs.index.strftime('%Y-%m')
        fig_bar = go.Figure()
        fig_bar.add_bar(name='Long Signals', x=monthly_sigs.index, y=monthly_sigs['Long Signals'],
                        marker_color='#00e676')
        fig_bar.add_bar(name='Short Signals', x=monthly_sigs.index, y=monthly_sigs['Short Signals'],
                        marker_color='#ff1744')
        fig_bar.update_layout(template='plotly_dark', barmode='group',
                               paper_bgcolor='#0d1117', plot_bgcolor='#161b22', height=300)
        st.plotly_chart(fig_bar, use_container_width=True)

    else:
        if st.button("🚀 Run Backtest", type="primary", use_container_width=True):
            with st.spinner("Running backtest..."):
                fees = 0.001; slippage = 0.0005
                sl_mult = rcfg['atr_sl_mult']; tp_mult = rcfg['atr_tp_mult']

                if 'atr' in df_bt.columns:
                    sl_stop = df_bt['atr'] * sl_mult / df_bt['close']
                    tp_stop = df_bt['atr'] * tp_mult / df_bt['close']
                else:
                    sl_stop = 0.03; tp_stop = 0.06

                vbt_freq = '1D' if tf == '1D' else '1h'
                pf = vbt.Portfolio.from_signals(
                    close=df_bt['close'], high=df_bt['high'], low=df_bt['low'],
                    entries=df_bt['long_signal'],
                    short_entries=df_bt['short_signal'] if enable_shorts else pd.Series(False, index=df_bt.index),
                    sl_stop=sl_stop, tp_stop=tp_stop,
                    init_cash=init_cash, fees=fees, slippage=slippage, freq=vbt_freq,
                )

                total_ret = float(pf.total_return())
                bh = float(df_bt['close'].iloc[-1] / df_bt['close'].iloc[0]) - 1
                sharpe = float(pf.sharpe_ratio() or 0)
                sortino = float(pf.sortino_ratio() or 0)
                max_dd = float(pf.max_drawdown())
                final_val = float(pf.final_value())
                n_trades = int(pf.trades.count())

                try:
                    trades_df = pf.trades.records_readable
                    wins = len(trades_df[trades_df['PnL'] > 0])
                    wr = wins / len(trades_df) if len(trades_df) > 0 else 0
                    aw = float(trades_df[trades_df['PnL'] > 0]['PnL'].mean()) if wins > 0 else 0
                    al = float(trades_df[trades_df['PnL'] < 0]['PnL'].mean()) if (n_trades - wins) > 0 else 0
                    pfr = abs(aw / al) if al != 0 else 0
                except Exception:
                    wins = 0; wr = 0; aw = 0; al = 0; pfr = 0; trades_df = pd.DataFrame()

                # Save to memory
                result = {
                    'run_id': f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{period}_{tf}",
                    'run_ts': datetime.utcnow().isoformat(),
                    'period': period, 'timeframe': tf,
                    'start': str(df_bt.index[0].date()), 'end': str(df_bt.index[-1].date()),
                    'regime': regime,
                    'total_return': round(total_ret, 4),
                    'buy_and_hold': round(bh, 4),
                    'beat_bh': bool(total_ret > bh),
                    'sharpe_ratio': round(sharpe, 3),
                    'sortino_ratio': round(sortino, 3),
                    'max_drawdown': round(max_dd, 4),
                    'total_trades': n_trades, 'win_rate': round(wr, 4),
                    'avg_win': round(aw, 2), 'avg_loss': round(al, 2),
                    'profit_factor': round(pfr, 3), 'final_value': round(final_val, 2),
                    'init_cash': init_cash,
                    'config': {'min_score': min_score, 'atr_sl_mult': sl_mult, 'atr_tp_mult': tp_mult},
                    'trades': [],
                }
                memory = []
                if os.path.exists(MEMORY_FILE):
                    try:
                        with open(MEMORY_FILE, 'r') as f:
                            memory = json.load(f)
                    except Exception:
                        pass
                memory.append(result)
                with open(MEMORY_FILE, 'w') as f:
                    json.dump(memory, f, indent=2, default=str)

                st.session_state['bt_result'] = result
                st.session_state['bt_pf'] = pf
                st.session_state['bt_trades'] = trades_df

        if 'bt_result' in st.session_state:
            r = st.session_state['bt_result']
            pf = st.session_state['bt_pf']

            # KPIs
            k1, k2, k3, k4, k5, k6 = st.columns(6)
            ret_delta = r['total_return'] - r['buy_and_hold']
            k1.metric("Total Return", f"{r['total_return']:.2%}", f"{ret_delta:+.2%} vs B&H")
            k2.metric("Sharpe Ratio", f"{r['sharpe_ratio']:.3f}")
            k3.metric("Sortino Ratio", f"{r['sortino_ratio']:.3f}")
            k4.metric("Max Drawdown", f"{r['max_drawdown']:.2%}")
            k5.metric("Win Rate", f"{r['win_rate']:.1%}", f"{r['total_trades']} trades")
            k6.metric("Profit Factor", f"{r['profit_factor']:.3f}")

            st.metric("Final Value", f"${r['final_value']:,.2f}", f"${r['final_value']-init_cash:+,.2f}")

            # Equity curve
            st.markdown("### 📈 Equity Curve vs Buy & Hold")
            equity = pf.value()
            bh_equity = init_cash * (df_bt['close'] / df_bt['close'].iloc[0])
            fig_eq = go.Figure()
            fig_eq.add_scatter(x=equity.index, y=equity, name='Strategy', line=dict(color='#00e676', width=2))
            fig_eq.add_scatter(x=bh_equity.index, y=bh_equity, name='Buy & Hold', line=dict(color='#546e7a', width=1.5, dash='dot'))
            fig_eq.update_layout(template='plotly_dark', paper_bgcolor='#0d1117',
                                  plot_bgcolor='#161b22', height=350,
                                  yaxis_title='Portfolio Value ($)')
            st.plotly_chart(fig_eq, use_container_width=True)

            # Drawdown
            dd = pf.drawdown()
            fig_dd = go.Figure()
            fig_dd.add_scatter(x=dd.index, y=dd * 100, fill='tozeroy',
                               line=dict(color='#ff1744', width=1), fillcolor='rgba(255,23,68,0.15)', name='Drawdown')
            fig_dd.update_layout(template='plotly_dark', paper_bgcolor='#0d1117',
                                  plot_bgcolor='#161b22', height=200, yaxis_title='Drawdown %')
            st.plotly_chart(fig_dd, use_container_width=True)

# ════════════════════════════════════════════════════════
# PAGE: LEARNING REPORT
# ════════════════════════════════════════════════════════
elif page == "🧠 Learning Report":
    st.markdown("## 🧠 Learning Report")

    if not os.path.exists(MEMORY_FILE):
        st.info("No backtest history yet. Run a backtest in the 📊 Backtest tab first.")
    else:
        with open(MEMORY_FILE, 'r') as f:
            memory = json.load(f)

        st.success(f"✅ {len(memory)} backtest runs in memory")

        ranked = sorted(memory, key=lambda x: x.get('sharpe_ratio', 0), reverse=True)
        mem_df = pd.DataFrame([{
            'Run ID': r['run_id'][:20],
            'Period': r['period'],
            'TF': r.get('timeframe', '1H'),
            'Regime': r.get('regime', '?'),
            'Start': r.get('start', '?'),
            'Return': f"{r['total_return']:.2%}",
            'Sharpe': f"{r['sharpe_ratio']:.3f}",
            'Max DD': f"{r['max_drawdown']:.2%}",
            'Trades': r['total_trades'],
            'Win Rate': f"{r['win_rate']:.1%}",
            'Beat B&H': '✅' if r.get('beat_bh') else '❌',
        } for r in ranked])
        st.dataframe(mem_df, use_container_width=True, height=400)

        st.divider()
        col1, col2 = st.columns(2)

        with col1:
            # Sharpe by period
            by_period = {}
            for r in memory:
                p = r['period']
                if p not in by_period: by_period[p] = []
                by_period[p].append(r['sharpe_ratio'])
            periods = list(by_period.keys())
            avgs = [sum(v) / len(v) for v in by_period.values()]
            fig_p = go.Figure(go.Bar(x=periods, y=avgs, marker_color=['#00e676' if a > 0 else '#ff1744' for a in avgs]))
            fig_p.update_layout(title='Avg Sharpe by Period', template='plotly_dark',
                                  paper_bgcolor='#0d1117', plot_bgcolor='#161b22', height=250)
            st.plotly_chart(fig_p, use_container_width=True)

        with col2:
            # By regime
            by_regime = {}
            for r in memory:
                reg = r.get('regime', 'UNKNOWN')
                if reg not in by_regime: by_regime[reg] = []
                by_regime[reg].append(r['total_return'])
            regs = list(by_regime.keys())
            ret_avgs = [sum(v) / len(v) for v in by_regime.values()]
            fig_r = go.Figure(go.Bar(x=regs, y=[v * 100 for v in ret_avgs],
                                      marker_color=['#00e676' if v > 0 else '#ff1744' for v in ret_avgs]))
            fig_r.update_layout(title='Avg Return (%) by Regime', template='plotly_dark',
                                  paper_bgcolor='#0d1117', plot_bgcolor='#161b22', height=250)
            st.plotly_chart(fig_r, use_container_width=True)

        # Best config recommendation
        if ranked and ranked[0]['sharpe_ratio'] > 0.5:
            best = ranked[0]
            st.markdown("### ✅ Recommended Config (based on best Sharpe)")
            st.code(f"""MIN_SCORE      = {best['config'].get('min_score', 5.0)}
ATR_SL_MULT    = {best['config'].get('atr_sl_mult', 2.0)}
ATR_TP_MULT    = {best['config'].get('atr_tp_mult', 4.0)}
TIMEFRAME      = {best.get('timeframe', '1H')}
PERIOD (best)  = {best['period']}
REGIME         = {best.get('regime', 'UNKNOWN')}""")

        if st.button("🗑️ Clear Memory", type="secondary"):
            os.remove(MEMORY_FILE)
            st.success("Memory cleared.")
            st.rerun()

# ════════════════════════════════════════════════════════
# PAGE: TRADE HISTORY
# ════════════════════════════════════════════════════════
elif page == "📅 Trade History":
    st.markdown("## 📅 Trade History")

    if 'bt_trades' not in st.session_state or st.session_state['bt_trades'].empty:
        st.info("No trade history yet. Run a backtest in the 📊 Backtest tab first.")
    else:
        trades_df = st.session_state['bt_trades'].copy()
        r = st.session_state['bt_result']

        # Summary
        try:
            col_map = {c: c.lower().replace(' ', '_') for c in trades_df.columns}
            trades_df.columns = [col_map[c] for c in trades_df.columns]
            def find_col(df, *cands):
                for c in cands:
                    if c in df.columns: return c
                return None
            pnl_col = find_col(trades_df, 'pnl', 'p&l', 'realized_pnl')
            entry_col = find_col(trades_df, 'entry_price', 'avg_entry_price')
            exit_col = find_col(trades_df, 'exit_price', 'avg_exit_price')
            dir_col = find_col(trades_df, 'direction', 'side', 'type')
            exit_time_col = find_col(trades_df, 'exit_time', 'close_time')
            entry_time_col = find_col(trades_df, 'entry_time', 'open_time')

            if pnl_col:
                trades_df['win'] = trades_df[pnl_col] > 0
                trades_df['balance'] = init_cash + trades_df[pnl_col].cumsum()

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Trades", r['total_trades'])
            m2.metric("Win Rate", f"{r['win_rate']:.1%}")
            m3.metric("Total P&L", f"${trades_df[pnl_col].sum():+,.2f}" if pnl_col else "N/A")
            m4.metric("Profit Factor", f"{r['profit_factor']:.3f}")

            # Equity per trade
            if pnl_col:
                fig_t = go.Figure()
                fig_t.add_scatter(x=list(range(len(trades_df))), y=trades_df['balance'],
                                   mode='lines+markers',
                                   line=dict(color='#00e676', width=2),
                                   marker=dict(color=['#00e676' if w else '#ff1744' for w in trades_df['win']], size=6),
                                   name='Balance per Trade')
                fig_t.update_layout(template='plotly_dark', paper_bgcolor='#0d1117',
                                     plot_bgcolor='#161b22', height=300,
                                     xaxis_title='Trade #', yaxis_title='Balance ($)')
                st.plotly_chart(fig_t, use_container_width=True)

                # PnL distribution
                fig_dist = go.Figure()
                fig_dist.add_histogram(x=trades_df[pnl_col], nbinsx=50,
                                        marker_color=['#00e676' if v >= 0 else '#ff1744' for v in trades_df[pnl_col]],
                                        name='PnL Distribution')
                fig_dist.update_layout(template='plotly_dark', paper_bgcolor='#0d1117',
                                        plot_bgcolor='#161b22', height=250, title='P&L Distribution')
                st.plotly_chart(fig_dist, use_container_width=True)

            # Trade table
            display_cols = [c for c in [entry_time_col, exit_time_col, dir_col, entry_col, exit_col, pnl_col] if c]
            if display_cols:
                disp = trades_df[display_cols].copy()
                if pnl_col:
                    disp['Win'] = trades_df[pnl_col].apply(lambda x: '✅' if x > 0 else '❌')
                st.dataframe(disp, use_container_width=True, height=400)

                csv = trades_df.to_csv(index=False)
                st.download_button("📥 Download Trades CSV", csv, "btc_trades.csv", "text/csv")
        except Exception as e:
            st.error(f"Error displaying trades: {e}")
            st.dataframe(st.session_state['bt_trades'], use_container_width=True)

# ════════════════════════════════════════════════════════
# PAGE: CONFIGURATION
# ════════════════════════════════════════════════════════
elif page == "⚙️ Configuration":
    st.markdown("## ⚙️ System Configuration")
    st.markdown("### 🎛️ Regime Configurations")

    for r_name, cfg in REGIME_CONFIGS.items():
        with st.expander(f"{cfg['emoji']} {r_name} — {cfg['description']}"):
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Min Score Long", cfg['min_score_long'])
            c2.metric("Min Score Short", cfg['min_score_short'])
            c3.metric("SL Multiplier", f"{cfg['atr_sl_mult']}x")
            c4.metric("TP Multiplier", f"{cfg['atr_tp_mult']}x")
            c1.metric("Longs", "✅" if cfg['enable_longs'] else "❌")
            c2.metric("Shorts", "✅" if cfg['enable_shorts'] else "❌")

            st.markdown("**Weight Overrides:**")
            wo = cfg.get('weights_override', {})
            wo_df = pd.DataFrame(list(wo.items()), columns=['Signal', 'Weight']).set_index('Signal')
            st.dataframe(wo_df.sort_values('Weight', ascending=False), use_container_width=True)

    st.divider()
    st.markdown("### 📊 Base Category Weights")
    w_df = pd.DataFrame(list(CAT_WEIGHTS.items()), columns=['Signal', 'Weight']).set_index('Signal')
    w_sorted = w_df.sort_values('Weight', ascending=False)
    fig_w = go.Figure(go.Bar(
        x=w_sorted['Weight'], y=w_sorted.index,
        orientation='h', marker_color='#2196f3',
    ))
    fig_w.update_layout(template='plotly_dark', paper_bgcolor='#0d1117',
                         plot_bgcolor='#161b22', height=600,
                         xaxis_title='Weight', title='Base Signal Weights')
    st.plotly_chart(fig_w, use_container_width=True)

    st.divider()
    st.markdown("### 📐 Local Structure Override Logic (BEAR Regime)")
    st.markdown("""
| Level | Condition | Shorts | MR Longs | Score Gate |
|-------|-----------|--------|----------|------------|
| **Level 3** | 4H + 1H both ranging | RSI>65 at resistance + div only | RSI<40 + support + any reversal | zone+mom ≥ 4.0 |
| **Level 2** | 4H ranging | RSI>65 at resistance + div only | RSI<38 + support + divergence | zone+mom ≥ 4.5 |
| **Level 1** | 1H ranging only | 1H bear-aligned OR RSI>68 at res | RSI<35 + support + 2 reversals | zone+mom ≥ 5.0 |
| **None** | Both 4H+1H bear | Full BEAR mode | Hard 8.0 pts | standard |
""")

    st.divider()
    st.markdown("### 🗂️ Data Architecture")
    st.code("""
1D fetch: days + 250 extra days  → EMA200 needs 200+ candles to warm up
4H fetch: days + 60 extra days   → EMA55 warmup
1H fetch: days + 30 extra days   → RSI/CVD/ATR warmup
df_bt trimmed to EXACTLY selected period AFTER all indicators computed
→ 3M backtest = exactly 90 days of trades, EMA200 fully accurate
    """)

# ════════════════════════════════════════════════════════
# FOOTER
# ════════════════════════════════════════════════════════
st.divider()
st.markdown(
    f"<small>BTC Strategy v8.5 · BitcoinHyper Framework · 5-Signal Regime Voting · "
    f"Last updated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}</small>",
    unsafe_allow_html=True,
)
