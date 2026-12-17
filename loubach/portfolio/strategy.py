'''
Module for simple trading strategies. Each function returns a series of 1 (hold the instrument) and 0 (hold cash).
'''

import pandas as pd

from numbers import Real

from loubach.math import technicals

def moving_average_cross(data: pd.Series, fast: int = 20, slow: int = 50) -> pd.Series:
    '''
    Hold while the fast moving average is above the slow moving average.

    :param data: Series of prices
    :param fast: Window for the shorter moving average
    :param slow: Window for the longer moving average

    **Examples**

    >>> closing = Equity(tick='AAPL').price(period='2y')
    >>> moving_average_cross(closing, fast=20, slow=50)
    '''
    short = technicals.simple_moving_average(data, window=fast)
    long = technicals.simple_moving_average(data, window=slow)
    return (short > long).astype(int)

def macd_cross(data: pd.Series, fast_period: int = 12, slow_period: int = 26, signal_span: int = 9) -> pd.Series:
    '''
    Hold while the MACD is above its signal line.

    :param data: Series of prices
    :param fast_period: period for short-span EMA.
    :param slow_period: period for long-span EMA.
    :param signal_span: period for signal line.
    '''
    return (technicals.macd_hist(data, fast_period, slow_period, signal_span) > 0).astype(int)

def rsi_reversal(data: pd.Series, period: int = 14, buy: Real = 30, sell: Real = 70) -> pd.Series:
    '''
    Buy when the RSI falls below the buy level, and hold until it rises above the sell level.

    :param data: Series of prices
    :param period: Lookback window for Relative Strength Index
    :param buy: RSI level to buy at
    :param sell: RSI level to sell at
    '''
    strength = technicals.rsi(data, period=period).iloc[period:]
    signal = pd.Series(float("nan"), index=data.index)
    signal[strength.index[strength < buy]] = 1
    signal[strength.index[strength > sell]] = 0
    return signal.ffill().fillna(0).astype(int)
