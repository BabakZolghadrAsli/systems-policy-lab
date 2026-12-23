"""A conceptual atmospheric carbon bathtub model.

This teaching model follows the one-stock structure of the atmospheric
bathtub example in the PySD Cookbook. All default quantities are illustrative,
not calibrated estimates of global atmospheric carbon.

Time is measured in years. Carbon is measured in arbitrary carbon units,
and emissions and removals in carbon units per year.
"""

from math import isfinite


def simulate(
    start_year=2025,
    end_year=2100,
    initial_carbon=100.0,
    baseline_emissions=4.0,
    removal_constant=0.01,
    policy_start=2030,
    target_reduction=0.80,
    transition_years=20,
):
    """Return annual stock, flows and cumulative emissions as records.

    target_reduction is a fraction between 0 and 1.
    A transition of zero years applies the full reduction immediately.
    Each record describes the stock at the start of that year and the
    rates used over the following one-year integration step.
    """
    for name, value in (
        ("start_year", start_year),
        ("end_year", end_year),
        ("policy_start", policy_start),
        ("transition_years", transition_years),
    ):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"{name} must be an integer")

    if end_year <= start_year:
        raise ValueError("end_year must be greater than start_year")
    if transition_years < 0:
        raise ValueError("transition_years must be nonnegative")

    for name, value in (
        ("initial_carbon", initial_carbon),
        ("baseline_emissions", baseline_emissions),
        ("removal_constant", removal_constant),
        ("target_reduction", target_reduction),
    ):
        if not isfinite(value) or value < 0:
            raise ValueError(f"{name} must be finite and nonnegative")

    if removal_constant > 1:
        raise ValueError("Annual Euler integration requires removal_constant <= 1")
    if target_reduction > 1:
        raise ValueError("target_reduction must be between 0 and 1")

    carbon = float(initial_carbon)
    cumulative_emissions = 0.0
    cumulative_removals = 0.0
    records = []
    dt = 1.0

    for year in range(start_year, end_year + 1):
        if year < policy_start:
            progress = 0.0
        elif transition_years == 0:
            progress = 1.0
        else:
            progress = min((year - policy_start) / transition_years, 1.0)

        emissions = baseline_emissions * (1 - target_reduction * progress)
        removal = removal_constant * carbon
        net_accumulation = emissions - removal

        records.append({
            "year": year,
            "carbon": carbon,
            "emissions": emissions,
            "removal": removal,
            "net_accumulation": net_accumulation,
            "cumulative_emissions": cumulative_emissions,
            "cumulative_removals": cumulative_removals,
        })

        if year < end_year:
            carbon += net_accumulation * dt
            cumulative_emissions += emissions * dt
            cumulative_removals += removal * dt

    return records


if __name__ == "__main__":
    baseline = simulate(target_reduction=0)
    policy = simulate()
    print("Scenario               Carbon in 2100")
    print(f"Baseline               {baseline[-1]['carbon']:.2f}")
    print(f"Policy intervention    {policy[-1]['carbon']:.2f}")
