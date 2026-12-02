"""Small adapter around Groww's official Python SDK for live market snapshots."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo


class GrowwDataError(RuntimeError):
    """Raised when Groww data cannot be loaded or has an unexpected shape."""


def create_client(access_token: str) -> Any:
    if not access_token.strip():
        raise GrowwDataError("Add a Groww API access token to Streamlit secrets.")
    try:
        from growwapi import GrowwAPI
    except ImportError as exc:
        raise GrowwDataError("Install the dependencies from requirements.txt first.") from exc
    return GrowwAPI(access_token.strip())


def get_expiries(client: Any, underlying: str, year: int, month: int) -> list[str]:
    try:
        response = client.get_expiries(
            exchange=client.EXCHANGE_NSE,
            underlying_symbol=underlying,
            year=year,
            month=month,
        )
    except Exception as exc:
        raise GrowwDataError("Groww could not return expiries. Check the token and API access.") from exc
    expiries = response.get("expiries", []) if isinstance(response, dict) else []
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    return [str(expiry) for expiry in expiries if isinstance(expiry, str) and expiry >= today]


def get_option_chain(client: Any, underlying: str, expiry: str) -> dict[str, Any]:
    try:
        response = client.get_option_chain(
            exchange=client.EXCHANGE_NSE,
            underlying=underlying,
            expiry_date=expiry,
        )
    except Exception as exc:
        raise GrowwDataError("Groww could not return the option chain. Check the token and API access.") from exc
    if not isinstance(response, dict) or not isinstance(response.get("strikes"), dict):
        raise GrowwDataError("Groww returned an unexpected option-chain response.")
    return response


def option_chain_rows(chain: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for strike_text, sides in chain["strikes"].items():
        try:
            strike = float(strike_text)
        except (TypeError, ValueError):
            continue
        if not isinstance(sides, dict):
            continue
        for option_type in ("CE", "PE"):
            contract = sides.get(option_type)
            if not isinstance(contract, dict):
                continue
            greeks = contract.get("greeks") or {}
            rows.append(
                {
                    "strike": strike,
                    "type": option_type,
                    "trading_symbol": contract.get("trading_symbol", ""),
                    "ltp": contract.get("ltp"),
                    "open_interest": contract.get("open_interest"),
                    "volume": contract.get("volume"),
                    "iv_pct": greeks.get("iv"),
                    "delta": greeks.get("delta"),
                    "gamma": greeks.get("gamma"),
                    "theta": greeks.get("theta"),
                    "vega": greeks.get("vega"),
                    "rho": greeks.get("rho"),
                }
            )
    return sorted(rows, key=lambda row: (row["strike"], row["type"]))

