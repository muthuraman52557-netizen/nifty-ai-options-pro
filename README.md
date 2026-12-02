# OptionScope

OptionScope is a small, educational options research dashboard. It lets you inspect a European option's theoretical value and Greeks, and compare expiration payoffs for a few common strategies.

> **Risk notice:** This project is for learning and paper analysis only. Black–Scholes is a simplified model and its outputs are not trading advice, broker quotes, or predictions. Options can expire worthless and can create losses greater than the premium paid. This app does not connect to a broker, fetch live market data, or place orders.

## Features

- Black–Scholes price and theoretical delta, gamma, theta, vega, and rho for European calls and puts.
- Expiration payoff diagrams for long call, long put, covered call, and protective put positions.
- Editable assumptions for spot, strike, time, volatility, and risk-free rate.
- Streamlit interface with a clear distinction between theoretical values and expiration payoff.

## Run locally

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

## Model assumptions

The pricing module uses the European Black–Scholes model with continuous compounding and no dividends. Theta is expressed per calendar day; vega and rho are expressed for a one percentage-point change in volatility and rates, respectively. Inputs are assumed to be decimals (for example, 0.25 for 25% volatility).

The strategy chart shows expiration profit/loss for one share or one option contract with a 100-share multiplier. It omits commissions, bid/ask spread, taxes, early assignment, dividends, liquidity, margin, and exercise costs. Covered call and protective put are presented as simplified one-share equivalents.

## Project layout

```text
app.py                 Streamlit dashboard
optionscope/pricing.py Black–Scholes calculations
requirements.txt       Runtime dependencies
```

## Next steps

- Add historical or delayed market data with a documented source and cache policy.
- Add strategy legs and position sizing with explicit contract multipliers.
- Add paper-trading integration behind a separate, opt-in adapter.
- Add tests and CI before using the project as a maintained application.

## License

MIT. See [LICENSE](LICENSE).
