# Global Swing Scanner — Tablet Web MVP

Android tablet-friendly, browser-based global multi-asset swing-trading research dashboard.

## What is included
- Responsive Streamlit interface designed for tablet landscape and portrait layouts
- US equities and ETFs, Korean equities and ETFs, FX, crypto, selected commodity futures
- Daily historical OHLC data through `yfinance`
- EMA 20/50/200, RSI 14, MACD, ATR 14 and volume average
- Rule-based signal labels: 매수 관찰 / 관심 / 중립 / 청산 관찰
- Candlestick chart, RSI chart, illustrative ATR reference levels
- CSV export and asset-class filters

## Important: no tablet-side Python installation required
The recommended way to use this on an Android tablet is to deploy it to Streamlit Community Cloud, then open the web URL in Chrome or Samsung Internet.

## Step A — Create a GitHub repository
1. Download and extract this project ZIP on a PC, or use GitHub's web upload interface.
2. Sign in at https://github.com/
3. Create a new public repository, for example `global-swing-scanner`.
4. Upload `app.py` and `requirements.txt` to the repository root.
5. Do not upload passwords, API keys, account information or private files.

## Step B — Deploy free prototype
1. Visit https://share.streamlit.io/
2. Sign in using GitHub.
3. Choose **Create app** and select the repository.
4. Set the main file path to `app.py`.
5. Deploy.
6. Open the generated Streamlit URL on your Android tablet.

Free service quotas, sleeping behaviour, availability and usage limits can change. Public apps may be accessible to others, so do not put private information in the app.

## Step C — Add to Android home screen
1. Open the deployed app URL in Chrome or Samsung Internet.
2. Open the browser menu.
3. Choose **Add to Home screen** or **Install app** if offered.
4. Launch it from the home screen.

This is a browser-based web app, not a native Android APK. An internet connection is required.

## Optional: run on a PC in the same Wi-Fi
Install Python 3.10+, then from this folder run:

### Windows
```bash
py -m venv .venv
.venv\Scripts\activate
py -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py --server.address 0.0.0.0
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py --server.address 0.0.0.0
```

Find the computer's local IP and visit `http://COMPUTER-IP:8501` on the tablet. Both devices must be on the same Wi-Fi, the PC must stay on, and the firewall may need to allow access.

## Data and trading limitations
- `yfinance` is an unofficial interface to Yahoo Finance; it is not a guaranteed real-time or production market-data feed.
- Coverage, history, delays, availability and permitted uses vary by instrument and exchange.
- FX volume is not centralized exchange volume.
- Futures continuous symbols have contract-roll and adjustment limitations.
- The most recent daily bar may be incomplete during market hours.
- Signals are research labels only, not validated trading recommendations.
- No broker integration, order placement, backtesting or push notification is included yet.
- Validate data quality, exchange calendars, corporate actions, transaction costs and out-of-sample performance before relying on any signal.

## Next recommended development milestones
1. Add provider-specific data adapters and data-quality checks.
2. Add market calendars and confirmed-bar signal handling.
3. Build realistic backtesting and portfolio risk controls.
4. Add Telegram notifications.
5. Only after extensive testing, consider broker integration.
