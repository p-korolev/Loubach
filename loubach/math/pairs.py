'''
Module to compare two price series, like two stocks from the same industry.
'''

import pandas as pd
import numpy as np

from typing import Optional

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
