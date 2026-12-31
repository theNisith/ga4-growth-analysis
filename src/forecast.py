"""14-day forecast, compared with two simple guesses on past data it has not seen."""
import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

DAYS = 14


def last_week(history):
    return np.resize(history.values[-7:], DAYS)


def four_week_average(history):
    return np.resize(history.values[-28:].reshape(4, 7).mean(axis=0), DAYS)


def holt_winters(history):
    """Recent level x day-of-week pattern. Recent days count more than old ones."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = ExponentialSmoothing(history, seasonal="mul", seasonal_periods=7).fit()
    return model.forecast(DAYS).values


METHODS = {"Repeat last week": last_week, "4-week average": four_week_average, "Holt-Winters": holt_winters}


def backtest(series, rounds=5):
    """Hide 14 days, forecast them, measure the error, move back a week, repeat."""
    rows = []
    for r in range(rounds):
        end = len(series) - DAYS - 7 * r
        history, actual = series.iloc[:end], series.iloc[end:end + DAYS].values
        for name, method in METHODS.items():
            error = np.abs(method(history) - actual).sum() / actual.sum()
            rows.append({"method": name, "round": r + 1, "error": error})
    return pd.DataFrame(rows)


def forecast(series, method, error):
    """Forecast the next 14 days, with a range as wide as the average past error."""
    values = METHODS[method](series)
    days = pd.date_range(series.index[-1] + pd.Timedelta(days=1), periods=DAYS)
    return pd.DataFrame({"day": days, "forecast": values, "low": values * (1 - error), "high": values * (1 + error)})
