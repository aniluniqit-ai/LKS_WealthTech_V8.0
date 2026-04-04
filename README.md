## Kotak Neo Algo Suite (Auto Login + Paper Dashboard)

Is project me ab 3 runnable modules hain:

1. **`kotak_neo_algo.py`** → Kotak login + live order API skeleton (dry-run default).
2. **`paper_dashboard_bot.py`** → Paper mode auto-trading engine (capital compounding, JSON+CSV logs, Telegram alerts).
3. **`telegram_signal_bridge.py`** → Telegram group messages read karke paper trades execute karta hai.

---

## Quick Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
set -a && source .env && set +a
```

Telegram group listener ke liye additionally:
```bash
pip install telethon
cp config.json.example config.json
```

---

## Mode A: Kotak API Starter (existing)

```bash
python3 kotak_neo_algo.py
```

Use-case:
- TOTP + MPIN login
- Session token + sid capture
- Order placement skeleton

---

## Mode B: Paper Dashboard Auto Start

```bash
python3 paper_dashboard_bot.py
```

### Behavior
- Default `PAPER_MODE=true`
- Default capital `PAPER_START_CAPITAL=1000`
- Trades **sirf paper** honge (Kotak me real order nahi jayega)
- Profit/loss automatically capital me add hota rahega
- Auto signal generation + auto buy/sell simulation
- `PAPER_STRATEGY_MODE=sma` (or `multi` for breakout+vwap+ema combo)
- Dynamic lot sizing: capital < 10000 => lot 1, above 10000 scales by capital (when momentum/trend strong)
- `PAPER_DYNAMIC_LOT`, `PAPER_MIN_TREND_FOR_SCALE`, `PAPER_STOPLOSS_POINTS` supported
- Learning memory enabled (`PAPER_LEARNING_ENABLED`) with SQLite + folder fallback
- Advanced indicator analysis (`PAPER_ADV_ANALYSIS_ENABLED`)
- Market session controls supported: `PAPER_TIMEZONE`, `PAPER_MARKET_OPEN`, `PAPER_MARKET_CLOSE`, `PAPER_AUTO_STOP_AT_CLOSE`

### Data outputs
- `data/trades.json`
- `data/signals.json`
- `data/positions.json`
- `data/analysis.json`
- `data/trades.csv` (Excel me open ho jayega)

### Telegram Alerts (optional)
`.env` me set karo:
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

Har trade par Telegram message jayega:
- BUY/SELL kab hua
- Qty/price
- Realized P&L
- Updated capital

---

## Mode C: Telegram Group Listener (message read + paper execute)

### 1) `config.json` me groups set karo
`config.json.example` ka copy banao aur fields bharo:
- `telegram_listener.api_id`, `api_hash`, `phone`
- `telegram_listener.listen_groups` (jin groups ke messages read karne hain)
- `trading_rules.mode` = `PAPER`
- `trading_rules.base_capital` = `1000`
- `trading_rules.max_trades_per_day` etc.

### 2) Listener run karo
```bash
python3 telegram_signal_bridge.py
```

### Signal format examples
- `BUY NIFTY`
- `SELL BANKNIFTY QTY 2`
- `BUY GOLD QTY=1`

Bridge in messages se BUY/SELL parse karta hai aur paper engine me execute karta hai.

---



## Visual Dashboard Layout (as requested)

Aapka dedicated themed dashboard `dashboard/index.html` me diya gaya hai:
- Top center: `ganesh.png`
- Left/Right: शुभ-लाभ + swastik
- Ganesh ji ke niche mantra section
- Background: धन वर्षा style effect ($, ₹, coins inspired glow)
- 8 market cards: NIFTY, BANKNIFTY, SENSEX, FINNIFTY, MIDCPNIFTY, BANKEX, CRUDEOIL, NATURALGAS
- AI Robot panel, candle intelligence table, option focus and activity log

Run:
```bash
python3 scripts/setup_dashboard_assets.py
python3 -m http.server 8080
# browser me open karo: http://localhost:8080/dashboard/index.html
```

## Spiritual Theme Content

Paper dashboard runtime mantras:
- ॥ ॐ श्री गणेशाय नमः ॥
- ॥ श्री शिवाय नमस्तुभ्यं ॥
- ॥ जय श्री सांवरीया सेठ जी ॥
- ॥ लक्ष्मी कुबेर की कृपा ॥
- ॥ शुभं करोति कल्याणं ॥
- ॥ शत्रुबुद्धि विनाशाय ॥

Images integration ready list (frontend step me use karna):
- `ganesh.png`, `bell.png`, `om.png`, `swastik.png`, `laxmi_kuber.png`, `shyam_baba.png`
- `golden_fish.png`, `hanging_deepak.png`, `kalash.png`, `mor_pankh.png`, `yantra.png`
- `market_bull.png`, `market_bear.png`

---

## Important Security Note
- Real credentials (`api_hash`, `mpin`, `totp_secret`, tokens) kabhi repo me commit mat karo.
- `config.json` aur `.env` ko private rakho.


## Intraday CE/PE Risk Rules Module

`options_risk_rules.py` me core constraints add hain:
- Entry only when expected move >= 10 points
- Capital < 5000 => lot size 1
- Capital >= 5000 => dynamic lot sizing by capital slabs
- Capital risk guard (% risk based)


---

## Mode D: Live Data Probe (Phase-2 Step-1)

Ye mode sirf **live quotes read** karta hai (trade execute nahi karta).

```bash
set -a && source .env && set +a
python3 live_data_probe.py
```

Required env:
- `KOTAK_BASE_URL`
- `KOTAK_ACCESS_TOKEN`
- optional `KOTAK_LIVE_QUERY` (default: `nse_cm|Nifty 50`)


## Strategy Modes

- `sma`: existing SMA signal logic
- `multi`: top-3 strategy combo (momentum breakout + VWAP reclaim + EMA pullback)


## Feature Reality Check

Implemented now:
- Real LTP adapter (read-only probe)
- Telegram alerts for trade events
- Strategy combo + dynamic lot scaling

Not yet fully implemented in codebase:
- 100+ indicators
- 55+ candlestick patterns
- Full option-chain analytics (PCR/MaxPain/OI S/R)
- Hero-Zero and BigFish/SmallFish advanced frameworks
- Daily Excel `.xlsx` (CSV export is present)


## Segment Mapping Support

Following labels are mapped in code for convenience:
- BSE EQUITY -> `bse_cm`
- NSE F&O -> `nse_fo`
- BSE F&O -> `bse_fo`
- NSE CURRENCY -> `cde_fo`
- NSE COMMODITY -> `nse_com`
- F&ONSE/BSE -> `nse_fo,bse_fo`
- COMMODITY MCX -> `mcx_fo`
- COMMODITY NSE -> `nse_com`


## Learning Memory (Human-Robot Brain)

Bot now records candle-pattern outcomes daily:
- Primary storage: SQLite (`data/learning.db`)
- Fallback storage: JSONL files (`data/fallback/learning_YYYY-MM-DD.jsonl`)

This ensures if SQL is unavailable, data is still saved in folder files for next-morning analysis.


## Advanced Analysis Engine

`advanced_indicator_engine.py` computes:
- RSI, MACD, Bollinger, ATR
- Stochastic, Williams %R, CCI
- OBV, MFI, ADX

These values are stored inside `analysis.json` under `indicators`.


## Full & Final Run (Single Entry)

Aaj ke liye full run sequence:

```bash
python3 orchestrator.py prepare
python3 orchestrator.py brief
python3 orchestrator.py report
python3 orchestrator.py paper
```

Commands:
- `prepare` -> assets setup
- `brief` -> morning brief from learning memory
- `report` -> daily report JSON + CSV
- `paper` -> paper bot start


## Real Rates + Paper Capital Mode (Requested)

- Capital remains paper: `PAPER_START_CAPITAL=1000`
- Mode remains paper execution only
- LTP/rates are fetched live from Kotak when below envs are set:
  - `PAPER_LIVE_LTP_ENABLED=true`
  - `KOTAK_BASE_URL`
  - `KOTAK_ACCESS_TOKEN`
  - `PAPER_LIVE_PRIMARY_QUERY`
  - `PAPER_LIVE_WATCHLIST`

Dashboard reads from:
- `data/live_quotes.json`
- `data/analysis.json`
- `data/positions.json`

So displayed rates and analysis use the same live feed used by paper logic.


## Option Chain + AI Scoring

Paper bot now computes:
- PCR
- Max Pain
- OI Walls
- AI score (0-100) and BUY/SELL/HOLD bias from indicators + trend + option metrics

Enabled by `PAPER_OPTION_CHAIN_ENABLED=true`.
