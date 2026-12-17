'''
Module to compare two price series, like two stocks from the same industry.
'''

import pandas as pd
import numpy as np

from typing import Optional

from loubach.error import LookbackError
from loubach.math.series import normalize_series, scale

# number of trading days in each lookback
LOOKBACKS = {"3d": 3, "1wk": 5, "1mo": 21, "3mo": 63, "6mo": 126, "1y": 252, "all": None}

def correlation(first: pd.Series, second: pd.Series, window: Optional[int] = None):
    '''
    Returns correlation between the returns of two price series, from -1 (move opposite) to 1 (move together).

    :param first: Series of prices
    :param second: Series of prices
    :param window: If given, return a series of correlations over a rolling window instead of a single number

    **Examples**

    >>> prices = load_prices('KO', 'PEP', period='2y')
    >>> correlation(prices['KO'], prices['PEP'])
    '''
    changes = _paired(first, second).pct_change().dropna()
    if window is None:
        return float(changes["first"].corr(changes["second"]))
    return changes["first"].rolling(window).corr(changes["second"])

def hedge_ratio(first: pd.Series, second: pd.Series) -> float:
    '''
    Returns the number of shares of second that best offsets one share of first.

    :param first: Series of prices
    :param second: Series of prices
    '''
    both = _paired(first, second)
    return float(np.polyfit(both["second"], both["first"], 1)[0])

def spread(first: pd.Series, second: pd.Series, ratio: Optional[float] = None) -> pd.Series:
    '''
    Returns first - ratio * second.

    :param first: Series of prices
    :param second: Series of prices
    :param ratio: Shares of second for each share of first. Uses hedge_ratio() if left None
    '''
    both = _paired(first, second)
    if ratio is None:
        ratio = hedge_ratio(first, second)
    return (both["first"] - ratio*both["second"]).rename("spread")

def spread_zscore(first: pd.Series, second: pd.Series, window: Optional[int] = None, ratio: Optional[float] = None) -> pd.Series:
    '''
    Returns how many standard deviations the spread is from its average.

    :param first: Series of prices
    :param second: Series of prices
    :param window: Number of observations used for the average. Uses the whole series if left None
    :param ratio: Shares of second for each share of first. Uses hedge_ratio() if left None

    **Usage**

    Finding when two stocks that usually move together have drifted apart (above 2 or below -2).
    '''
    gap = spread(first, second, ratio=ratio)
    if window is None:
        return ((gap - gap.mean())/gap.std()).rename("zscore")
    return ((gap - gap.rolling(window).mean())/gap.rolling(window).std()).rename("zscore")

def divergence(first: pd.Series, second: pd.Series, method: str = 'scale') -> pd.Series:
    '''
    Returns the absolute difference between two normalized price series.

    :param first: Series of prices
    :param second: Series of prices
    :param method: 'scale' to start both series at 100, 'm' for minmax, or 'z' for z-score (check loubach.math.series.normalize_series())

    **Usage**

    Seeing how far apart two stocks have moved since the first date.

    **Examples**

    >>> prices = load_prices('KO', 'PEP', period='1y')
    >>> divergence(prices['KO'], prices['PEP'])
    '''
    both = _paired(first, second)
    if method == 'scale':
        both = both.apply(scale)
    else:
        both = both.apply(normalize_series, normalization_method=method)
    return (both["first"] - both["second"]).abs().rename("divergence")

def divergence_summary(first: pd.Series, second: pd.Series, method: str = 'scale') -> pd.DataFrame:
    '''
    Returns the max, min, and average daily divergence over the last few days, week, month, and up to a year.
    Skips lookbacks that are longer than the given series.

    :param first: Series of prices
    :param second: Series of prices
    :param method: Normalization method used for divergence()

    **Examples**

    >>> divergence_summary(prices['KO'], prices['PEP'])
               max    min  average
    3d       60.90  59.52    60.35
    1wk      62.67  59.52    61.14
    1mo      69.28  59.52    64.60
    '''
    gap = divergence(first, second, method=method)
    days = gap.index.normalize().nunique() if isinstance(gap.index, pd.DatetimeIndex) else len(gap)
    rows = {}
    for name, length in LOOKBACKS.items():
        if length is None or length <= days:
            recent = last_days(gap, name)
            rows[name] = {"max": recent.max(), "min": recent.min(), "average": recent.mean()}
    return pd.DataFrame.from_dict(rows, orient="index", columns=["max", "min", "average"])

def last_days(data: pd.Series, lookback: str) -> pd.Series:
    '''
    Returns the part of a series that falls in the lookback.

    :param data: Pandas series
    :param lookback: Lookback, drawn from {'3d', '1wk', '1mo', '3mo', '6mo', '1y', 'all'}
    '''
    if lookback not in LOOKBACKS:
        raise LookbackError(lookback=lookback, supported=LOOKBACKS)
    length = LOOKBACKS[lookback]
    if length is None:
        return data
    if not isinstance(data.index, pd.DatetimeIndex):
        return data.iloc[-length:]
    # count days instead of quotes, since there can be many quotes per day
    days = data.index.normalize()
    return data[days >= days.unique()[-length:][0]]

def half_life(first: pd.Series, second: pd.Series) -> float:
    '''
    Returns the number of periods it usually takes the spread to close half of its distance to the average.
    Returns infinity if the spread does not tend to close.

    :param first: Series of prices
    :param second: Series of prices
    '''
    gap = spread(first, second)
    pull = np.polyfit(gap.shift(1).iloc[1:], gap.diff().iloc[1:], 1)[0]
    if pull >= 0:
        return float("inf")
    if pull <= -1:
        return 0.0
    return float(-np.log(2)/np.log(1 + pull))

def _paired(first: pd.Series, second: pd.Series) -> pd.DataFrame:
    return pd.concat([first.rename("first"), second.rename("second")], axis=1, join="inner").dropna()
