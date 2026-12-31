"""Small statistics helpers: comparing two rates, planning an A/B test, spotting odd days."""
from math import ceil, sqrt
from statsmodels.stats.proportion import confint_proportions_2indep, proportions_ztest


def compare_rates(wins_a, total_a, wins_b, total_b):
    """Is rate A really different from rate B, or could it be luck?"""
    low, high = confint_proportions_2indep(wins_a, total_a, wins_b, total_b, method="wald")
    _, p_value = proportions_ztest([wins_a, wins_b], [total_a, total_b])
    return {"rate_a": wins_a / total_a, "rate_b": wins_b / total_b,
            "diff_low": float(low), "diff_high": float(high), "p_value": float(p_value)}


def sample_size(base_rate, relative_lift):
    """Visitors needed in EACH group of an A/B test (5% significance, 80% power)."""
    p1, p2 = base_rate, base_rate * (1 + relative_lift)
    mean = (p1 + p2) / 2
    top = 1.96 * sqrt(2 * mean * (1 - mean)) + 0.8416 * sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    return ceil((top / (p2 - p1)) ** 2)


def odd_days(daily, column, threshold=0.4):
    """Flag days more than 40% away from the average of the same weekday in the last 4 weeks."""
    usual = sum(daily[column].shift(7 * week) for week in (1, 2, 3, 4)) / 4
    change = daily[column] / usual - 1
    flagged = daily.assign(usual=usual, change=change)[change.abs() > threshold]
    return flagged[["day", column, "usual", "change"]]
