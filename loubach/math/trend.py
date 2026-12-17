'''
Module for series operations assuming price context series as inputs.

Includes miscellaneous price series operations and indexing.
'''

import pandas as pd
import numpy as np

from numbers import Real 
from typing import Optional

def bullish(series: pd.Series, n_observable: int, differential: Real, increasing_pct: Optional[Real] = 0.7) -> pd.Series:
    '''
    Returns filtered version of given series that defines bullish periods.

    :param series: series of reals
    :param n_observable: number of series values to consider in period
    :param differential: Total % change as float to observe during period
    :param increasing_pct: % of series[i+1]-series[i] > 0
    '''
    return _trending(series, n_observable, differential, increasing_pct)

def bearish(series: pd.Series, n_observable: int, differential: Real, decreasing_pct: Optional[Real] = 0.7) -> pd.Series:
    '''
    Returns filtered version of given series that defines bearish periods.

    :param series: series of reals
    :param n_observable: number of series values to consider in period
    :param differential: Total % drop as positive float to observe during period
    :param decreasing_pct: % of series[i+1]-series[i] < 0
    '''
    return _trending(series, n_observable, differential, decreasing_pct, direction=-1)

def _trending(series: pd.Series, n_observable: int, differential: Real, step_pct: Real, direction: int = 1) -> pd.Series:
    in_trend = np.zeros(len(series), dtype=bool)

    for i in range(len(series) - n_observable + 1):
        window = series.iloc[i:i + n_observable]

        # Condition 1: Total move >= differential
        total_move = direction*(window.iloc[-1] - window.iloc[0])/window.iloc[0]
        if total_move < differential:
            continue

        # Condition 2: Enough single steps go the same way
        steps = direction*window.diff().dropna() > 0
        if steps.mean() < step_pct:
            continue

        in_trend[i:i + n_observable] = True

    return series[in_trend]

def crossover(first: pd.Series, second: pd.Series) -> pd.Series:
    '''
    Returns 1 where the first series crosses above the second, -1 where it crosses below, and 0 everywhere else.

    :param first: Series of reals
    :param second: Series of reals with the same index

    **Usage**

    Finding the days a short moving average crosses a long moving average.

    **Examples**

    >>> fast = simple_moving_average(data=closing, window=20)
    >>> slow = simple_moving_average(data=closing, window=50)
    >>> crosses = crossover(fast, slow)
    >>> crosses[crosses != 0]
    '''
    gap = (first - second).dropna()
    side = np.sign(gap).replace(0, np.nan).ffill()
    crosses = np.sign(side.diff()).fillna(0)
    return crosses.reindex(first.index, fill_value=0).astype(int)

def price_to_volume(prices: pd.Series, vol: pd.Series) -> pd.Series:
    '''
    Returns series of price/volume **assuming prices.index == vol.index**
    '''
    return prices/vol
