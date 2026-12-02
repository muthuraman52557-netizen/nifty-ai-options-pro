from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from optionscope.pricing import expiration_profit, price_and_greeks

st.set_page_config(page_title="OptionScope", page_icon="📈", layout="wide")
st.title("📈 OptionScope")
st.caption("Options research sandbox · model-based estimates · no live trading")

with st.sidebar:
    st.header("Option assumptions")
    spot = st.number_input("Underlying price", min_value=0.01, value=100.0, step=1.0)
    strike = st.number_input("Strike", min_value=0.01, value=100.0, step=1.0)
    days = st.number_input("Days to expiry", min_value=1, value=45, step=1)
    volatility_pct = st.slider("Implied volatility (%)", min_value=1, max_value=200, value=30)
    rate_pct = st.slider("Risk-free rate (%)", min_value=-5, max_value=20, value=4)
    option_type = st.radio("Option type", ["Call", "Put"], horizontal=True)

greeks = price_and_greeks(
    spot=spot,
    strike=strike,
    years=days / 365.0,
    volatility=volatility_pct / 100.0,
    rate=rate_pct / 100.0,
    option_type=option_type.lower(),
)

st.subheader(f"European {option_type.lower()} · theoretical model output")
metrics = st.columns(6)
for column, (label, value, fmt) in zip(
    metrics,
    [
        ("Model price", greeks["price"], "${:.2f}"),
        ("Delta", greeks["delta"], "{:.3f}"),
        ("Gamma", greeks["gamma"], "{:.4f}"),
        ("Theta / day", greeks["theta_daily"], "{:.4f}"),
        ("Vega / 1 vol pt", greeks["vega_per_point"], "{:.3f}"),
        ("Rho / 1 rate pt", greeks["rho_per_point"], "{:.3f}"),
    ],
):
    column.metric(label, fmt.format(value))

st.divider()
st.subheader("Expiration payoff explorer")
left, right = st.columns([1, 2])
with left:
    strategy = st.selectbox("Simplified position", ["Long call", "Long put", "Covered call", "Protective put"])
    premium = st.number_input("Option premium per share", min_value=0.0, value=float(greeks["price"]), step=0.1)
    st.caption("Payoff uses one 100-share equivalent. Covered call and protective put include the stock leg.")

prices = np.linspace(max(0.01, spot * 0.5), spot * 1.5, 201)
profits = [expiration_profit(float(p), strike, premium, strategy) for p in prices]
with right:
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(prices, profits, color="#2878b5", linewidth=2)
    ax.axhline(0, color="#777777", linewidth=1)
    ax.axvline(strike, color="#999999", linewidth=1, linestyle="--", label="Strike")
    ax.set_xlabel("Underlying price at expiry")
    ax.set_ylabel("Estimated P/L (currency units)")
    ax.set_title(f"{strategy} · expiration only")
    ax.grid(alpha=0.2)
    ax.legend()
    st.pyplot(fig, clear_figure=True)
    plt.close(fig)

st.warning(
    "Educational use only. This page uses simplified European-option assumptions and illustrative inputs. "
    "It does not provide investment advice or execute trades. Verify every assumption independently."
)
