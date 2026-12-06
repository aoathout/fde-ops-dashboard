class SpendCapExceeded(RuntimeError):
    """A call would take the recorded daily spend past the configured cap."""


def assert_within_daily_spend_cap(*, spent_usd: float, cap_usd: float) -> None:
    if spent_usd < 0:
        raise ValueError("spent_usd must be zero or positive")
    if cap_usd < 0:
        raise ValueError("cap_usd must be zero or positive")
    if spent_usd > cap_usd:
        raise SpendCapExceeded(f"Spend ${spent_usd:.4f} exceeds the daily cap of ${cap_usd:.4f}.")
