def fmt_bdt(amount: float) -> str:
    """5000000 -> '50 lakh', 21500000 -> '2.15 crore'"""
    amount = float(amount)
    if amount >= 10_000_000:
        return f"{amount / 10_000_000:.2f} crore".replace(".00", "")
    if amount >= 100_000:
        return f"{amount / 100_000:.1f} lakh".replace(".0", "")
    return f"{amount:,.0f}"
