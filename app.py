from __future__ import annotations

import os
from datetime import datetime
from zoneinfo import ZoneInfo

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from optionscope.groww_client import (
    GrowwDataError,
    create_client,
    get_expiries,
    get_option_chain,
    option_chain_rows,
)
from optionscope.paper import new_account, simulate_order
from optionscope.pricing import expiration_profit, price_and_greeks

st.set_page_config(page_title="OptionScope", page_icon="📈", layout="wide")
st.title("📈 OptionScope")
st.caption("Options research sandbox · Groww market snapshots · paper trading only")


def get_groww_token() -> str:
    token = os.environ.get("GROWW_API_TOKEN", "")
    if token:
        return token
    try:
        return str(st.secrets.get("GROWW_API_TOKEN", ""))
    except Exception:
        return ""


if "paper_account" not in st.session_state:
    st.session_state.paper_account = new_account(100_000.0)
if "paper_latest_prices" not in st.session_state:
    st.session_state.paper_latest_prices = {}

model_tab, live_tab, paper_tab = st.tabs(["Model & payoff", "Groww live data", "Paper trading"])

with model_tab:
    with st.sidebar:
        st.header("Model assumptions")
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
            ("Model price", greeks["price"], "₹{:.2f}"),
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
        st.caption("Payoff uses one 100-share equivalent. Stock legs assume purchase at the strike.")

    prices = np.linspace(max(0.01, spot * 0.5), spot * 1.5, 201)
    profits = [expiration_profit(float(price), strike, premium, strategy) for price in prices]
    with right:
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot(prices, profits, color="#2878b5", linewidth=2)
        ax.axhline(0, color="#777777", linewidth=1)
        ax.axvline(strike, color="#999999", linewidth=1, linestyle="--", label="Strike")
        ax.set_xlabel("Underlying price at expiry")
        ax.set_ylabel("Estimated P/L (₹)")
        ax.set_title(f"{strategy} · expiration only")
        ax.grid(alpha=0.2)
        ax.legend()
        st.pyplot(fig, clear_figure=True)
        plt.close(fig)

    st.warning("Educational model only. This estimate is not investment advice or a broker quote.")

with live_tab:
    st.subheader("Groww option chain")
    token = get_groww_token()
    if not token:
        st.info(
            "Configure GROWW_API_TOKEN in Streamlit secrets or the environment to use live data. "
            "See the README for setup. Do not paste credentials into chat or commit them to GitHub."
        )
    else:
        try:
            groww = create_client(token)
        except GrowwDataError as exc:
            st.error(str(exc))
            groww = None

        if groww is not None:
            current_date = datetime.now(ZoneInfo("Asia/Kolkata")).date()
            underlying = st.selectbox("NSE underlying", ["NIFTY", "BANKNIFTY", "FINNIFTY", "RELIANCE"])
            date_col, load_col = st.columns([1, 1])
            with date_col:
                expiry_year = st.number_input(
                    "Expiry year",
                    min_value=current_date.year,
                    max_value=current_date.year + 2,
                    value=current_date.year,
                    step=1,
                )
                expiry_month = st.selectbox("Expiry month", list(range(1, 13)), index=current_date.month - 1)
            with load_col:
                st.write("")
                if st.button("Load available expiries", type="secondary"):
                    try:
                        st.session_state.groww_expiries = get_expiries(
                            groww, underlying, int(expiry_year), int(expiry_month)
                        )
                        st.session_state.groww_expiry_key = (underlying, int(expiry_year), int(expiry_month))
                    except GrowwDataError as exc:
                        st.error(str(exc))

            expiry_key = (underlying, int(expiry_year), int(expiry_month))
            expiries = st.session_state.get("groww_expiries", [])
            if st.session_state.get("groww_expiry_key") != expiry_key:
                expiries = []
            if expiries:
                expiry = st.selectbox("Expiry date", expiries)
                if st.button("Refresh live option chain", type="primary"):
                    try:
                        chain = get_option_chain(groww, underlying, expiry)
                        rows = option_chain_rows(chain)
                        bundle = {
                            "underlying": underlying,
                            "expiry": expiry,
                            "underlying_ltp": chain.get("underlying_ltp"),
                            "rows": rows,
                            "retrieved_at": datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S IST"),
                        }
                        st.session_state.groww_chain = bundle
                        prices_by_symbol = st.session_state.paper_latest_prices
                        prices_by_symbol.update(
                            {
                                row["trading_symbol"]: float(row["ltp"])
                                for row in rows
                                if row["trading_symbol"] and row["ltp"] is not None
                            }
                        )
                        st.session_state.paper_latest_prices = prices_by_symbol
                    except GrowwDataError as exc:
                        st.error(str(exc))
            else:
                st.caption("Load expiries for the selected underlying and month to continue.")

            chain_bundle = st.session_state.get("groww_chain")
            if chain_bundle and chain_bundle["underlying"] == underlying:
                st.caption(
                    f"Groww snapshot · {chain_bundle['underlying']} · {chain_bundle['expiry']} · "
                    f"retrieved {chain_bundle['retrieved_at']}"
                )
                if chain_bundle["underlying_ltp"] is not None:
                    st.metric("Underlying LTP (₹)", f"₹{float(chain_bundle['underlying_ltp']):,.2f}")
                frame = pd.DataFrame(chain_bundle["rows"])
                if not frame.empty:
                    st.dataframe(frame, use_container_width=True, hide_index=True)
                else:
                    st.info("The provider returned no option contracts for this expiry.")

    st.caption("Groww data is fetched only when you press a refresh button. Values are provider snapshots, not guaranteed executable prices.")

with paper_tab:
    st.subheader("Local paper account")
    st.caption("Simulated fills only. Nothing is sent to Groww or any broker. Account data is held in this browser session and is not persistent.")
    account = st.session_state.paper_account
    current_chain = st.session_state.get("groww_chain")
    current_rows = current_chain["rows"] if current_chain else []
    tradeable_rows = [
        row for row in current_rows
        if row["trading_symbol"] and row["ltp"] is not None and float(row["ltp"]) > 0
    ]

    if not tradeable_rows:
        st.info("Load a Groww option chain first. Paper trading uses the selected contract's latest option-chain LTP.")
    else:
        labels = {
            f"{row['trading_symbol']} · {row['type']} · strike {row['strike']:g} · ₹{float(row['ltp']):.2f}": row
            for row in tradeable_rows
        }
        selected_label = st.selectbox("Paper contract", list(labels))
        selected = labels[selected_label]
        symbol = selected["trading_symbol"]
        token = get_groww_token()
        lot_sizes = st.session_state.get("paper_lot_size", {})
        lot_size = lot_sizes.get(symbol)
        if st.button("Load current lot size", key="load_lot_size") and token:
            try:
                groww = create_client(token)
                details = groww.get_instrument_by_exchange_and_trading_symbol(
                    exchange=groww.EXCHANGE_NSE,
                    trading_symbol=symbol,
                )
                lot_size = int(details["lot_size"])
                lot_sizes[symbol] = lot_size
                st.session_state.paper_lot_size = lot_sizes
            except Exception:
                st.error("Could not load this contract's lot size from Groww. Refresh the chain and try again.")
        if lot_size:
            st.write(f"Groww instrument lot size: **{lot_size} units**")
            paper_lots = st.number_input("Lots", min_value=1, max_value=20, value=1, step=1)
            quantity = int(paper_lots) * int(lot_size)
            side = st.radio("Paper action", ["BUY", "SELL"], horizontal=True)
            position_qty = account["positions"].get(symbol, {}).get("quantity", 0)
            if side == "SELL":
                st.caption(f"Sell closes an existing long paper position only ({position_qty} units held).")
            confirmed = st.checkbox("I understand this is a simulated paper fill only.")
            if st.button("Simulate order", type="primary", disabled=not confirmed):
                try:
                    order = simulate_order(account, side, symbol, quantity, float(selected["ltp"]))
                    st.session_state.paper_account = account
                    st.success(
                        f"Paper {order['side']} recorded: {order['quantity']} units of {symbol} "
                        f"at ₹{order['simulated_price']:.2f}. No broker order was sent."
                    )
                except ValueError as exc:
                    st.error(str(exc))
        else:
            st.caption("Load the current contract lot size before simulating a trade.")

    account = st.session_state.paper_account
    latest_prices = st.session_state.paper_latest_prices
    market_value = sum(
        position["quantity"] * latest_prices.get(symbol, position["average_price"])
        for symbol, position in account["positions"].items()
    )
    unrealized = sum(
        position["quantity"] * (latest_prices.get(symbol, position["average_price"]) - position["average_price"])
        for symbol, position in account["positions"].items()
    )
    summary = st.columns(4)
    summary[0].metric("Cash", f"₹{account['cash']:,.2f}")
    summary[1].metric("Position value", f"₹{market_value:,.2f}")
    summary[2].metric("Paper equity", f"₹{account['cash'] + market_value:,.2f}")
    summary[3].metric("Unrealized P/L", f"₹{unrealized:,.2f}")

    if account["positions"]:
        position_rows = []
        for held_symbol, position in account["positions"].items():
            mark = latest_prices.get(held_symbol)
            position_rows.append(
                {
                    "trading_symbol": held_symbol,
                    "quantity": position["quantity"],
                    "average_price": position["average_price"],
                    "latest_snapshot": mark,
                    "unrealized_pnl": (
                        position["quantity"] * (mark - position["average_price"]) if mark is not None else None
                    ),
                }
            )
        st.markdown("#### Open paper positions")
        st.dataframe(pd.DataFrame(position_rows), use_container_width=True, hide_index=True)
    if account["orders"]:
        st.markdown("#### Paper order history")
        st.dataframe(pd.DataFrame(account["orders"]), use_container_width=True, hide_index=True)

st.divider()
st.warning(
    "Options are risky. Groww snapshots can be stale or unavailable, and paper fills do not model slippage, fees, "
    "market impact, or execution. This app does not place live orders or provide investment advice."
)

