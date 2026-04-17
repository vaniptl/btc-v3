# ₿ BTC/USDT Strategy Dashboard v8.5

**BitcoinHyper Framework · 5-Signal Regime Voting · Multi-Timeframe · 1H+4H Structure Override**

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://your-app.streamlit.app)

---

## 🧠 Strategy Overview

### Layer 1 — Macro Regime (1D + 4H)
5-signal voting system classifying into 4 regimes:

| Regime | Condition | Longs | Shorts | SL | TP |
|--------|-----------|-------|--------|----|----|
| 🚀 STRONG_BULL | 4–6 bull votes | Easy (4.5 pts) | Off | 1.5x | 6x |
| 📈 WEAK_BULL | 2–3 bull votes | Normal (5.5 pts) | Off | 2.0x | 3.5x |
| 🐻 BEAR | 2+ bear votes | Hard (8.0 pts) | Easy (4.0 pts) | 2.5x | 5x |
| ↔️ RANGING | ADX < 20 | 6.0 pts | 6.0 pts | 1.5x | 2.5x |

### Layer 2 — Local Structure Override (4H + 1H)
When 1D = BEAR, checks 4H and 1H independently for ranging:
- **Level 3** (both TFs ranging): MR longs moderate
- **Level 2** (4H ranging): MR longs strict
- **Level 1** (1H only): Very strict conditions

### Layer 3 — Execution Scoring (1H)
4-category system with 30+ indicators:
- 📈 **Trend**: EMA ribbon, 4H bias, BOS, VAH
- 📍 **Zone**: S/R, Fibonacci, Order Blocks, VWAP, Volume Profile
- ⚡ **Momentum**: RSI + divs, MFI + divs, Stochastic, CVD
- 🎯 **Positioning**: CHoCH, Funding, Open Interest

---

## 🚀 Deploy to Streamlit Cloud (Free, 24/7)

### Step 1: Push to GitHub
```bash
git init
git add .
git commit -m "Initial deploy: BTC Strategy Dashboard v8.5"
git remote add origin https://github.com/YOUR_USERNAME/btc-strategy-dashboard.git
git push -u origin main
```

### Step 2: Deploy on Streamlit Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Click **"New app"**
3. Connect your GitHub account
4. Select your repository and branch `main`
5. Main file: `app.py`
6. Click **"Deploy"** — it will be live in ~2 minutes

### Step 3: Keep Alive 24/7 (GitHub Actions)
Streamlit Cloud free tier sleeps after 30 minutes of inactivity.
The included GitHub Actions workflow pings your app every 25 minutes to keep it alive.

**Setup:**
1. Go to your repo: **Settings → Secrets and variables → Actions → New secret**
2. Name: `STREAMLIT_APP_URL`
3. Value: `https://your-app-name.streamlit.app`
4. Save — the workflow will auto-ping every 25 minutes

---

## 📱 Dashboard Pages

| Page | Description |
|------|-------------|
| 🔴 Live Signal | Real-time BTC signal with all 30+ indicators |
| 📊 Backtest | Run backtests with vectorbt |
| 🧠 Learning Report | Compare runs, find best config |
| 📅 Trade History | Per-trade P&L, daily/weekly/monthly breakdown |
| ⚙️ Configuration | View regime configs and signal weights |

---

## 📦 Local Development

```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## 🔑 Data Sources
- **OHLCV**: Binance Spot API (free, no key required)
- **Funding Rate**: Binance Futures API
- **Open Interest**: Binance Futures API
- **Live Price**: CryptoCompare
- **No API key required** for basic operation

---

## ⚠️ Disclaimer
This dashboard is for educational purposes only. Not financial advice. Cryptocurrency trading involves significant risk of loss.
