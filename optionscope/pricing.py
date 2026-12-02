"""European Black–Scholes pricing and Greeks for educational use."""

from __future__ import annotations

from math import erf, exp, log, pi, sqrt


def _validate(spot: float, strike: float, years: float, volatility: float) -> None:
    if spot <= 0 or strike <= 0:
        raise ValueError("Spot and strike must be greater than zero.")
    if years <= 0:
        raise ValueError("Time to expiry must be greater than zero.")
    if volatility <= 0:
        raise ValueError("Volatility must be greater than zero.")


def _cdf(value: float) -> float:
    return 0.5 * (1.0 + erf(value / sqrt(2.0)))


def _pdf(value: float) -> float:
    return exp(-0.5 * value * value) / sqrt(2.0 * pi)


def price_and_greeks(
    spot: float,
    strike: float,
    years: float,
    volatility: float,
    rate: float,
    option_type: str = "call",
) -> dict[str, float]:
    """Return price and Greeks; rates/volatility are decimals, theta is daily."""
    _validate(spot, strike, years, volatility)
    kind = option_type.lower()
    if kind not in {"call", "put"}:
        raise ValueError("option_type must be 'call' or 'put'.")

    root_t = sqrt(years)
    d1 = (log(spot / strike) + (rate + 0.5 * volatility**2) * years) / (volatility * root_t)
    d2 = d1 - volatility * root_t
    discount = exp(-rate * years)
    density = _pdf(d1)
    gamma = density / (spot * volatility * root_t)
    vega = spot * density * root_t / 100.0

    if kind == "call":
        price = spot * _cdf(d1) - strike * discount * _cdf(d2)
        delta = _cdf(d1)
        theta_year = -(spot * density * volatility) / (2.0 * root_t) - rate * strike * discount * _cdf(d2)
        rho = strike * years * discount * _cdf(d2) / 100.0
    else:
        price = strike * discount * _cdf(-d2) - spot * _cdf(-d1)
        delta = _cdf(d1) - 1.0
        theta_year = -(spot * density * volatility) / (2.0 * root_t) + rate * strike * discount * _cdf(-d2)
        rho = -strike * years * discount * _cdf(-d2) / 100.0

    return {
        "price": price,
        "delta": delta,
        "gamma": gamma,
        "theta_daily": theta_year / 365.0,
        "vega_per_point": vega,
        "rho_per_point": rho,
    }


def expiration_profit(
    spot_at_expiry: float,
    strike: float,
    premium: float,
    strategy: str,
    shares: int = 100,
) -> float:
    """Return simplified expiration P/L in currency units for a 100-share lot."""
    if spot_at_expiry < 0 or strike <= 0 or premium < 0 or shares <= 0:
        raise ValueError("Expiry spot must be non-negative; strike, premium, and shares must be valid.")
    payoff_call = max(spot_at_expiry - strike, 0.0)
    payoff_put = max(strike - spot_at_expiry, 0.0)
    normalized = strategy.lower()
    if normalized == "long call":
        return (payoff_call - premium) * shares
    if normalized == "long put":
        return (payoff_put - premium) * shares
    if normalized == "covered call":
        return (spot_at_expiry - strike + premium - payoff_call) * shares
    if normalized == "protective put":
        return (spot_at_expiry + payoff_put - strike - premium) * shares
    raise ValueError("Unsupported strategy.")
