# OptionScope

OptionScope is an educational options dashboard for NSE instruments. It combines a simplified European Black–Scholes model, Groww option-chain snapshots, and a local paper account.

## Features

- Model price and theoretical delta, gamma, theta, vega, and rho for European calls and puts.
- Groww option-chain snapshots for NIFTY, BANKNIFTY, FINNIFTY, and RELIANCE, including LTP, volume, open interest, IV, and Greeks.
- Expiration payoff diagrams for long calls, long puts, covered calls, and protective puts.
- Session-local paper trading with Groww contract lot sizes and simulated fills at the latest displayed LTP.

## Risk and execution

This project is for education and paper analysis. Black–Scholes is simplified and its output is not investment advice or a broker quote. Options can expire worthless and can create losses greater than the premium paid.

Live data is fetched from the Groww Trading API when you request it. The app labels returned values as snapshots; they can be stale or unavailable and are not guaranteed executable prices. Groww API access and an active API subscription are required for live market data.

Paper orders are simulated in the current Streamlit session only. They are not persisted, and the app does not send, modify, or cancel broker orders. The simulator supports long option positions only and assumes fills at the displayed LTP; it excludes fees, slippage, liquidity effects, and partial fills.

## Configure Groww API access

1. Create an access token in the Groww Trading APIs page. Groww documents that access tokens expire daily at 6:00 AM.
2. Copy .streamlit/secrets.toml.example to .streamlit/secrets.toml.
3. Replace the placeholder with your token:

       GROWW_API_TOKEN = "your_access_token"

   You can also set the GROWW_API_TOKEN environment variable. Never commit a real token or paste it into chat.

## Run locally

Python 3.10 or newer is recommended.

    python -m venv .venv
    # Windows PowerShell: .venv\Scripts\Activate.ps1
    # macOS/Linux: source .venv/bin/activate
    python -m pip install -r requirements.txt
    streamlit run app.py

## Model assumptions

The pricing module uses European Black–Scholes with continuous compounding and no dividends. Theta is per calendar day; vega and rho are for a one percentage-point change in volatility and rates. Inputs are decimals (for example, 0.25 for 25% volatility).

Covered-call and protective-put charts assume that the stock leg was purchased at the strike. The charts omit commissions, bid/ask spread, taxes, early assignment, dividends, margin, and exercise costs.

## Project layout

    app.py                     Streamlit dashboard
    optionscope/pricing.py     Black–Scholes pricing and payoff calculations
    optionscope/groww_client.py Groww live-data adapter
    optionscope/paper.py       Local paper account
    tradingview/OptionScope.pine TradingView Pine Script indicator
    requirements.txt           Runtime dependencies

## TradingView Pine Script

Open tradingview/OptionScope.pine in TradingView's Pine Editor, save it as an indicator, and add it to a chart. It calculates model price and Greeks from the chart's selected price source and plots the selected position's expiration P/L at each chart price.

Set the strike, time, volatility, rate, option type, position type, and position quantity in the indicator settings. Position quantity is the number of instrument units, so enter the current contract lot quantity yourself when modeling a lot. The normal CDF uses a standard polynomial approximation. The script does not call Groww, fetch an option chain, or place broker orders.

## License

MIT. See LICENSE.
