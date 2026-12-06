"""Compound interest calculator library with support for recurring contributions.

Supports daily, monthly, quarterly, and annual compounding, fractional years,
zero interest rates, and periodic contributions made either at the start
(annuity due) or end (ordinary annuity) of each contribution period.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Literal, Sequence

CompoundingFrequency = Literal["daily", "monthly", "quarterly", "annually"]
ContributionFrequency = Literal["matching", "daily", "monthly", "quarterly", "annually"]
ContributionTiming = Literal["end", "start"]

COMPOUNDING_PERIODS_PER_YEAR: dict[str, int] = {
    "daily": 365,
    "monthly": 12,
    "quarterly": 4,
    "annually": 1,
}

VALID_CONTRIBUTION_FREQUENCIES = frozenset({"matching", *COMPOUNDING_PERIODS_PER_YEAR.keys()})
VALID_CONTRIBUTION_TIMINGS = frozenset({"end", "start"})


@dataclass(frozen=True)
class YearlyBreakdown:
    """Financial summary for a single year (or final fractional year)."""

    year: int | float
    starting_balance: float
    contributions: float
    interest_earned: float
    ending_balance: float
    cumulative_contributions: float
    cumulative_interest: float


@dataclass(frozen=True)
class CompoundInterestResult:
    """Complete result returned by :func:`calculate_compound_interest`."""

    principal: float
    annual_rate: float
    compounding_frequency: CompoundingFrequency
    years: float
    contribution: float
    contribution_frequency: ContributionFrequency
    contribution_timing: ContributionTiming
    final_balance: float
    total_contributions: float
    total_interest: float
    breakdown: tuple[YearlyBreakdown, ...] | None = None


def _validate_non_negative_finite(name: str, value: float) -> float:
    """Validate that an input is a finite, non-negative real number (not a bool)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a real number, got {type(value).__name__}.")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"{name} must be a finite number, got {value}.")
    if numeric < 0:
        raise ValueError(f"{name} cannot be negative, got {value}.")
    return numeric


def _validate_inputs(
    principal: float,
    annual_rate: float,
    compounding_frequency: str,
    years: float,
    contribution: float,
    contribution_frequency: str,
    contribution_timing: str,
) -> tuple[float, float, int, float, float, int]:
    """Validate all inputs and return normalized numeric parameters."""
    p = _validate_non_negative_finite("principal", principal)
    r = _validate_non_negative_finite("annual_rate", annual_rate)
    t = _validate_non_negative_finite("years", years)
    c = _validate_non_negative_finite("contribution", contribution)

    if not isinstance(compounding_frequency, str):
        raise TypeError("compounding_frequency must be a string.")
    comp_key = compounding_frequency.strip().lower()
    if comp_key not in COMPOUNDING_PERIODS_PER_YEAR:
        valid = ", ".join(COMPOUNDING_PERIODS_PER_YEAR)
        raise ValueError(
            f"Invalid compounding_frequency '{compounding_frequency}'. Must be one of: {valid}."
        )
    n = COMPOUNDING_PERIODS_PER_YEAR[comp_key]

    if not isinstance(contribution_frequency, str):
        raise TypeError("contribution_frequency must be a string.")
    contrib_freq_key = contribution_frequency.strip().lower()
    if contrib_freq_key not in VALID_CONTRIBUTION_FREQUENCIES:
        valid = ", ".join(sorted(VALID_CONTRIBUTION_FREQUENCIES))
        raise ValueError(
            f"Invalid contribution_frequency '{contribution_frequency}'. Must be one of: {valid}."
        )
    m = n if contrib_freq_key == "matching" else COMPOUNDING_PERIODS_PER_YEAR[contrib_freq_key]

    if not isinstance(contribution_timing, str):
        raise TypeError("contribution_timing must be a string.")
    timing_key = contribution_timing.strip().lower()
    if timing_key not in VALID_CONTRIBUTION_TIMINGS:
        raise ValueError(
            f"Invalid contribution_timing '{contribution_timing}'. Must be 'end' or 'start'."
        )

    return p, r, n, t, c, m


def _simulate_interval(
    balance: float,
    duration_years: float,
    annual_rate: float,
    compounding_per_year: int,
    contribution: float,
    contributions_per_year: int,
    timing: str,
) -> tuple[float, float, float]:
    """Advance the balance across a slice of up to one year.

    Returns ``(ending_balance, interval_contributions, interval_interest)``.
    """
    if duration_years <= 0:
        return balance, 0.0, 0.0

    # Effective growth factor per contribution period:
    # (1 + r/n)^(n/m) matches r/n exactly when m == n and preserves (1 + r/n)^(n*t) over any span.
    periods_float = duration_years * contributions_per_year
    full_periods = int(math.floor(periods_float + 1e-9))
    remainder_years = max(0.0, duration_years - (full_periods / contributions_per_year))
    if remainder_years < 1e-9:
        remainder_years = 0.0

    if annual_rate == 0.0:
        period_factor = 1.0
    else:
        period_factor = (1.0 + annual_rate / compounding_per_year) ** (
            compounding_per_year / contributions_per_year
        )

    current = balance
    total_contrib = 0.0

    for _ in range(full_periods):
        if timing == "start" and contribution > 0.0:
            current += contribution
            total_contrib += contribution
        current *= period_factor
        if timing == "end" and contribution > 0.0:
            current += contribution
            total_contrib += contribution

    # Handle any partial period at the end of a fractional year (e.g., 2.5 years with annual steps).
    if remainder_years > 0.0:
        if timing == "start" and contribution > 0.0:
            current += contribution
            total_contrib += contribution
        if annual_rate > 0.0:
            current *= (1.0 + annual_rate / compounding_per_year) ** (
                compounding_per_year * remainder_years
            )

    interest_earned = current - balance - total_contrib
    return current, total_contrib, interest_earned


def calculate_compound_interest(
    principal: float,
    annual_rate: float,
    compounding_frequency: CompoundingFrequency = "monthly",
    years: float = 1.0,
    contribution: float = 0.0,
    contribution_frequency: ContributionFrequency = "matching",
    contribution_timing: ContributionTiming = "end",
    include_breakdown: bool = False,
) -> CompoundInterestResult:
    """Calculate compound interest with optional recurring contributions.

    Args:
        principal: Initial deposit amount (>= 0).
        annual_rate: Nominal annual interest rate as a decimal (e.g. ``0.05`` for 5%).
        compounding_frequency: One of ``"daily"``, ``"monthly"``, ``"quarterly"``, ``"annually"``.
        years: Investment duration in years (>= 0). Supports fractional values such as ``2.5``.
        contribution: Periodic contribution amount (>= 0).
        contribution_frequency: ``"matching"`` (same as compounding) or one of
            ``"daily"``, ``"monthly"``, ``"quarterly"``, ``"annually"``.
        contribution_timing: ``"end"`` for ordinary annuity (end of period) or
            ``"start"`` for annuity due (beginning of period).
        include_breakdown: When ``True``, populates ``result.breakdown`` with
            year-by-year figures.

    Returns:
        A :class:`CompoundInterestResult` containing final balance, total
        contributions, total interest earned, and optional yearly breakdown.
    """
    p, r, n, t, c, m = _validate_inputs(
        principal,
        annual_rate,
        compounding_frequency,
        years,
        contribution,
        contribution_frequency,
        contribution_timing,
    )
    comp_key: CompoundingFrequency = compounding_frequency.strip().lower()  # type: ignore[assignment]
    contrib_freq_key: ContributionFrequency = contribution_frequency.strip().lower()  # type: ignore[assignment]
    timing_key: ContributionTiming = contribution_timing.strip().lower()  # type: ignore[assignment]

    if t == 0.0:
        breakdown: tuple[YearlyBreakdown, ...] | None = () if include_breakdown else None
        return CompoundInterestResult(
            principal=p,
            annual_rate=r,
            compounding_frequency=comp_key,
            years=t,
            contribution=c,
            contribution_frequency=contrib_freq_key,
            contribution_timing=timing_key,
            final_balance=p,
            total_contributions=0.0,
            total_interest=0.0,
            breakdown=breakdown,
        )

    full_years = int(math.floor(t + 1e-9))
    partial_year = max(0.0, t - full_years)
    if partial_year < 1e-9:
        partial_year = 0.0

    balance = p
    cumulative_contributions = 0.0
    cumulative_interest = 0.0
    rows: list[YearlyBreakdown] = []

    # Build list of (year_label, slice_duration) chunks so full years and any final
    # fractional year share the exact same simulation path.
    year_slices: list[tuple[int | float, float]] = [(yr, 1.0) for yr in range(1, full_years + 1)]
    if partial_year > 0.0:
        year_slices.append((round(t, 6), partial_year))

    for year_label, duration in year_slices:
        starting_balance = balance
        balance, yr_contrib, yr_interest = _simulate_interval(
            balance=balance,
            duration_years=duration,
            annual_rate=r,
            compounding_per_year=n,
            contribution=c,
            contributions_per_year=m,
            timing=timing_key,
        )
        cumulative_contributions += yr_contrib
        cumulative_interest += yr_interest

        if include_breakdown:
            rows.append(
                YearlyBreakdown(
                    year=year_label,
                    starting_balance=starting_balance,
                    contributions=yr_contrib,
                    interest_earned=yr_interest,
                    ending_balance=balance,
                    cumulative_contributions=cumulative_contributions,
                    cumulative_interest=cumulative_interest,
                )
            )

    return CompoundInterestResult(
        principal=p,
        annual_rate=r,
        compounding_frequency=comp_key,
        years=t,
        contribution=c,
        contribution_frequency=contrib_freq_key,
        contribution_timing=timing_key,
        final_balance=balance,
        total_contributions=cumulative_contributions,
        total_interest=cumulative_interest,
        breakdown=tuple(rows) if include_breakdown else None,
    )


def format_breakdown_table(breakdown: Sequence[YearlyBreakdown], currency: str = "$") -> str:
    """Format a sequence of :class:`YearlyBreakdown` rows as an aligned ASCII table."""
    if not breakdown:
        return "No yearly breakdown entries."

    headers = (
        "Year",
        "Start Balance",
        "Contributions",
        "Interest Earned",
        "End Balance",
    )
    formatted_rows = [
        (
            f"{row.year:g}" if isinstance(row.year, float) else str(row.year),
            f"{currency}{row.starting_balance:,.2f}",
            f"{currency}{row.contributions:,.2f}",
            f"{currency}{row.interest_earned:,.2f}",
            f"{currency}{row.ending_balance:,.2f}",
        )
        for row in breakdown
    ]

    widths = [
        max(len(headers[col]), *(len(r[col]) for r in formatted_rows))
        for col in range(len(headers))
    ]

    def _fmt_row(values: Sequence[str]) -> str:
        return " | ".join(val.rjust(widths[i]) for i, val in enumerate(values))

    separator = "-+-".join("-" * w for w in widths)
    lines = [_fmt_row(headers), separator, *(_fmt_row(r) for r in formatted_rows)]
    return "\n".join(lines)


def format_result(result: CompoundInterestResult, currency: str = "$") -> str:
    """Format a :class:`CompoundInterestResult` summary and optional breakdown table."""
    lines = [
        f"Final Balance:       {currency}{result.final_balance:,.2f}",
        f"Initial Principal:   {currency}{result.principal:,.2f}",
        f"Total Contributions: {currency}{result.total_contributions:,.2f}",
        f"Total Interest:      {currency}{result.total_interest:,.2f}",
    ]
    if result.breakdown is not None:
        lines.append("")
        lines.append(format_breakdown_table(result.breakdown, currency=currency))
    return "\n".join(lines)


def _prompt_float(prompt: str, default: float | None = None) -> float:
    """Prompt the user for a float, optionally accepting an empty line for default."""
    suffix = f" [{default}]" if default is not None else ""
    while True:
        raw = input(f"{prompt}{suffix}: ").strip()
        if not raw and default is not None:
            return default
        try:
            return float(raw)
        except ValueError:
            print("Please enter a valid number.")


def _prompt_choice(prompt: str, choices: Sequence[str], default: str) -> str:
    """Prompt the user for one of the allowed string choices."""
    options = "/".join(choices)
    while True:
        raw = input(f"{prompt} ({options}) [{default}]: ").strip().lower()
        if not raw:
            return default
        if raw in choices:
            return raw
        print(f"Please choose one of: {', '.join(choices)}.")


def main(argv: Sequence[str] | None = None) -> None:
    """Run an interactive local session or `--demo` showcase."""
    import sys

    args = list(sys.argv[1:] if argv is None else argv)
    if "--demo" in args:
        demo_result = calculate_compound_interest(
            principal=5000.0,
            annual_rate=0.04,
            compounding_frequency="quarterly",
            years=2.5,
            contribution=250.0,
            contribution_frequency="matching",
            contribution_timing="start",
            include_breakdown=True,
        )
        print("Sample run: $5,000 principal, 4% annual rate, quarterly, 2.5 years, +$250/qtr (start)")
        print()
        print(format_result(demo_result))
        return

    print("Compound Interest Calculator")
    print("-" * 28)
    while True:
        try:
            principal = _prompt_float("Initial principal ($)", 1000.0)
            rate_pct = _prompt_float("Annual interest rate (%)", 5.0)
            comp_freq = _prompt_choice(
                "Compounding frequency",
                ("daily", "monthly", "quarterly", "annually"),
                "monthly",
            )
            years = _prompt_float("Time period (years)", 5.0)
            contribution = _prompt_float("Periodic contribution ($)", 0.0)
            contrib_freq = "matching"
            timing = "end"
            if contribution > 0:
                contrib_freq = _prompt_choice(
                    "Contribution frequency",
                    ("matching", "daily", "monthly", "quarterly", "annually"),
                    "matching",
                )
                timing = _prompt_choice("Contribution timing", ("end", "start"), "end")
            show_table = _prompt_choice("Show yearly breakdown?", ("y", "n"), "y") == "y"

            result = calculate_compound_interest(
                principal=principal,
                annual_rate=rate_pct / 100.0,
                compounding_frequency=comp_freq,  # type: ignore[arg-type]
                years=years,
                contribution=contribution,
                contribution_frequency=contrib_freq,  # type: ignore[arg-type]
                contribution_timing=timing,  # type: ignore[arg-type]
                include_breakdown=show_table,
            )
            print()
            print(format_result(result))
            break
        except (ValueError, TypeError) as exc:
            print(f"Input error: {exc}\nPlease try again.\n")


if __name__ == "__main__":
    main()
