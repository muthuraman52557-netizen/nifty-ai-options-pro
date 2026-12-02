"""In-memory paper account. This module never connects to a broker."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4


def new_account(starting_cash: float) -> dict:
    if starting_cash <= 0:
        raise ValueError("Starting cash must be greater than zero.")
    return {"starting_cash": float(starting_cash), "cash": float(starting_cash), "positions": {}, "orders": []}


def simulate_order(account: dict, side: str, symbol: str, quantity: int, price: float) -> dict:
    """Simulate long-only buys and sells at the user-visible snapshot price."""
    action = side.upper()
    if action not in {"BUY", "SELL"}:
        raise ValueError("Paper orders support BUY and SELL only.")
    if not symbol.strip() or quantity <= 0 or price <= 0:
        raise ValueError("Choose a contract and enter a positive quantity and price.")

    positions = account["positions"]
    position = positions.get(symbol, {"quantity": 0, "average_price": 0.0})
    notional = quantity * price
    if action == "BUY":
        if notional > account["cash"]:
            raise ValueError("The paper account does not have enough cash for this simulated buy.")
        total_quantity = position["quantity"] + quantity
        average_price = (
            (position["quantity"] * position["average_price"] + notional) / total_quantity
        )
        position = {"quantity": total_quantity, "average_price": average_price}
        account["cash"] -= notional
        positions[symbol] = position
    else:
        if quantity > position["quantity"]:
            raise ValueError("Paper sells can only close a quantity already held in this account.")
        account["cash"] += notional
        position["quantity"] -= quantity
        if position["quantity"] == 0:
            positions.pop(symbol)
        else:
            positions[symbol] = position

    order = {
        "id": uuid4().hex[:10],
        "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "side": action,
        "symbol": symbol,
        "quantity": quantity,
        "simulated_price": float(price),
        "notional": notional,
        "status": "SIMULATED",
    }
    account["orders"].insert(0, order)
    return order

