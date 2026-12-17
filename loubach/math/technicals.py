'''
Module for market technicals. Functions take a series of prices, or a data frame of quotes when highs, lows, or volume are needed.
'''

import pandas as pd
import numpy as np

from typing import Optional
from numbers import Real

from loubach.math import series

def simple_moving_average(data: pd.Series, window: Optional[int] = 7) -> pd.Series:
    '''
    Returns simple moving average based on specified window period as type pd.Series.

    Will front fill if series contains NA values.

    :param data: Series of reals
    :param window: Period cycle for moving average. Defines how many observations to aggregate (average) at each step

    **Usage**
    
    Getting a moving average for a stock prices series for plotting.

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> from loubach.types import Period
    >>> closing = Equity(tick='AAPL').price(period=Period.MONTH)
    >>> simple_moving_average(data=closing, window=3)
    Date
    2025-05-28 00:00:00-04:00           NaN
    2025-05-29 00:00:00-04:00           NaN
    2025-05-30 00:00:00-04:00    200.406667
    2025-06-02 00:00:00-04:00    200.833333
    2025-06-03 00:00:00-04:00    201.940002
    2025-06-04 00:00:00-04:00    202.596670
    2025-06-05 00:00:00-04:00    202.240005
    ...
    2025-06-26 00:00:00-04:00    200.953334
    2025-06-27 00:00:00-04:00    201.213333
    Name: Close, dtype: float64
    '''
    return series.fill(series=data, filling_type='ffill').rolling(window).mean()

def ema(data: pd.Series, lookback: int = 12, adjust: bool = False) -> pd.Series:
    '''
    Returns exponential moving average of a series of reals.

    :param data: Series of reals
    :param lookback: Lookback period span
    :param adjust: Adjustable pass through for Pandas

    **Usage**

    Plotting exponential moving average against a stock's open prices for time series.

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> from loubach.types import Period
    >>> closing = Equity(tick='AAPL').price(period=Period.MONTH)
    >>> ema(data=closing, lookback=12)
    Date
    2025-05-28 00:00:00-04:00    200.419998
    2025-05-29 00:00:00-04:00    200.347690
    2025-05-30 00:00:00-04:00    200.424970
    2025-06-02 00:00:00-04:00    200.621128
    2025-06-03 00:00:00-04:00    201.028647
    2025-06-04 00:00:00-04:00    201.304241
    2025-06-05 00:00:00-04:00    201.200512
    ...
    2025-06-25 00:00:00-04:00    199.974783
    2025-06-26 00:00:00-04:00    200.132509
    2025-06-27 00:00:00-04:00    200.278277
    Name: Close, dtype: float64
    '''
    return data.ewm(span=lookback, adjust=adjust).mean()

def rolling_volatility(data: pd.Series, window: Optional[int] = 21) -> pd.Series:
    '''
    Calculates annualized rolling volatility from a series of closing prices.

    :param data: A pandas Series of asset closing prices indexed by date.
    :param window: The rolling window size in days used to compute standard deviation. Default is 21 (approx. one trading month).
    '''
    return data.pct_change().rolling(window=window).std()*np.sqrt(252)

def rolling_var(data: pd.Series, window: Optional[int] = 21) -> pd.Series:
    '''
    Calculates rolling variance of daily returns over a specified window.

    :param data: A pandas Series of asset closing prices indexed by date.
    :param window: The number of periods used to compute rolling variance. Default is 21 (approx. one trading month).
    '''
    return data.pct_change().rolling(window=window).var()

def rsi(data: pd.Series, period: int = 14) -> pd.Series:
    '''
    Returns relative strength index over a given period as series.

    :param data: Series of reals
    :param period: Lookback window for Relative Strength Index

    **Usage**

    Plotting an RSI against a stock's price for time series. 

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> from loubach.types import Period
    >>> closing = Equity(tick='AAPL').price(period=Period.MONTH)
    >>> rsi(data=closing, period=7)
    Date
    2025-05-28 00:00:00-04:00          NaN
    2025-05-29 00:00:00-04:00     0.000000
    2025-05-30 00:00:00-04:00    24.193687
    2025-06-02 00:00:00-04:00    40.148486
    2025-06-03 00:00:00-04:00    58.823756
    2025-06-04 00:00:00-04:00    53.266034
    2025-06-05 00:00:00-04:00    34.668345
    ...
    2025-06-25 00:00:00-04:00    56.876480
    2025-06-26 00:00:00-04:00    53.967379
    2025-06-27 00:00:00-04:00    54.356483
    Name: Close, dtype: float64
    '''
    gain = data.diff().clip(lower=0)
    loss = -(data.diff().clip(upper=0))

    # use Wilder's smoothed moving averages
    alpha = 1/period 
    avg_gain = gain.ewm(alpha=alpha, adjust=False).mean()
    avg_loss = loss.ewm(alpha=alpha, adjust=False).mean()
    return 100 - (100/(1+(avg_gain/avg_loss)))

def macd_frame(data: pd.Series, fast_period: int = 12, slow_period: int = 26, signal_span: int = 9) -> pd.DataFrame:
    '''
    General moving average convergence divergence information scope. Returns dataframe containing columns for:
        "macd": fast EMA - slow EMA
        "signal": EMA(MACD)
        "hist": macd - signal

    :param data: quantitative series data.
    :param fast_period: period span for shorter EMA.
    :param slow_period: period span for longer EMA.
    :param signal_span: period span for the signal line.

    **Usage** 

    Pulling all required moving average con/div data, or returning individual columns as a series for time series plotting.

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> from loubach.types import Period
    >>> closing = Equity(tick='AAPL').price(period=Period.MONTH)
    >>> macd_frame(data=closing)
                                macd    signal      hist
    Date
    2025-05-28 00:00:00-04:00  0.000000  0.000000  0.000000
    2025-05-29 00:00:00-04:00 -0.037493 -0.007499 -0.029994
    2025-05-30 00:00:00-04:00  0.005355 -0.004928  0.010283
    2025-06-02 00:00:00-04:00  0.106670  0.017392  0.089278
    2025-06-03 00:00:00-04:00  0.310075  0.075928  0.234147
    2025-06-04 00:00:00-04:00  0.430007  0.146744  0.283263
    2025-06-05 00:00:00-04:00  0.344369  0.186269  0.158100
    ...
    2025-06-25 00:00:00-04:00 -0.172773 -0.325501  0.152728
    2025-06-26 00:00:00-04:00 -0.078191 -0.276039  0.197848
    2025-06-27 00:00:00-04:00  0.003184 -0.220194  0.223379
    '''
    macd_line = (data.ewm(span=fast_period, adjust=False).mean()) - (data.ewm(span=slow_period, adjust=False).mean())
    signal_line = macd_line.ewm(span=signal_span, adjust=False).mean()
    hist = macd_line - signal_line

    return pd.DataFrame(
        {"macd": macd_line, 
         "signal": signal_line, 
         "hist": hist},
        index=data.index
    )

def macd(data: pd.Series, fast_period: int = 12, slow_period: int = 26) -> pd.Series:
    '''
    Returns the moving average convergence divergence as a series.

    :param data: series of prices or returns.
    :param fast_period: period for short-span EMA.
    :param slow_period: period for long-span EMA.
    
    **Usage**

    Pulling moving average con/div values to plot macd line against stock prices or returns.

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> from loubach.types import Period
    >>> closing = Equity(tick='AAPL').price(period=Period.MONTH)
    >>> macd(data=closing) 
    Date
    2025-05-28 00:00:00-04:00  0.000000
    2025-05-29 00:00:00-04:00 -0.037493
    2025-05-30 00:00:00-04:00  0.005355
    2025-06-02 00:00:00-04:00  0.106670
    2025-06-03 00:00:00-04:00  0.310075
    2025-06-04 00:00:00-04:00  0.430007
    2025-06-05 00:00:00-04:00  0.344369
    ...
    2025-06-25 00:00:00-04:00 -0.172773
    2025-06-26 00:00:00-04:00 -0.078191
    2025-06-27 00:00:00-04:00  0.003184
    Name: macd, dtype: float64
    '''
    return (data.ewm(span=fast_period, adjust=False).mean()) - (data.ewm(span=slow_period, adjust=False).mean())

def macd_signal(data: pd.Series, fast_period: int = 12, slow_period: int = 26, signal_span: int = 9) -> pd.Series:
    '''
    Returns the moving average convergence divergence signal as a series.

    :param data: series of prices or returns.
    :param fast_period: period for short-span EMA.
    :param slow_period: period for long-span EMA.
    :param signal_span: period for signal line.
    
    **Usage**

    Pulling moving average con/div signal to plot against stock prices or returns.

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> from loubach.types import Period
    >>> closing = Equity(tick='AAPL').price(period=Period.MONTH)
    >>> macd_signal(data=closing)
    Date
    2025-05-28 00:00:00-04:00  0.000000
    2025-05-29 00:00:00-04:00 -0.007499
    2025-05-30 00:00:00-04:00 -0.004928
    2025-06-02 00:00:00-04:00  0.017392
    2025-06-03 00:00:00-04:00  0.075928
    2025-06-04 00:00:00-04:00  0.146744
    2025-06-05 00:00:00-04:00  0.186269
    ...
    2025-06-25 00:00:00-04:00 -0.325501
    2025-06-26 00:00:00-04:00 -0.276039
    2025-06-27 00:00:00-04:00 -0.220194
    Name: signal, dtype: float64
    '''
    m = macd(data=data, fast_period=fast_period, slow_period=slow_period)
    return m.ewm(span=signal_span, adjust=False).mean()

def macd_hist(data: pd.Series, fast_period: int = 12, slow_period: int = 26, signal_span: int = 9) -> pd.Series:
    '''
    Returns macd minus signal as a series.

    :param data: series of prices or returns.
    :param fast_period: period for short-span EMA.
    :param slow_period: period for long-span EMA.
    :param signal_span: period for signal line.
    
    **Usage**

    Pulling macd, signal difference series to plot against stock prices or returns.

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> from loubach.types import Period
    >>> closing = Equity(tick='AAPL').price(period=Period.MONTH)
    >>> macd_hist(data=closing)
    Date
    2025-05-28 00:00:00-04:00    0.000000
    2025-05-29 00:00:00-04:00   -0.029994
    2025-05-30 00:00:00-04:00    0.010283
    2025-06-02 00:00:00-04:00    0.089278
    2025-06-03 00:00:00-04:00    0.234147
    2025-06-04 00:00:00-04:00    0.283263
    2025-06-05 00:00:00-04:00    0.158100
    ...
    2025-06-25 00:00:00-04:00    0.152728
    2025-06-26 00:00:00-04:00    0.197848
    2025-06-27 00:00:00-04:00    0.223379
    Name: hist, dtype: float64
    '''
    return macd(data=data, fast_period=fast_period, slow_period=slow_period) - macd_signal(data=data, fast_period=fast_period, slow_period=slow_period, signal_span=signal_span)

def weighted_moving_average(data: pd.Series, window: int = 20) -> pd.Series:
    '''
    Returns weighted moving average, where the newest values count the most.

    :param data: Series of reals
    :param window: Number of observations to average at each step
    '''
    weights = np.arange(1, window + 1)
    return data.rolling(window).apply(lambda values: np.dot(values, weights)/weights.sum(), raw=True)

def bollinger_bands(data: pd.Series, window: int = 20, width: Real = 2) -> pd.DataFrame:
    '''
    Returns dataframe containing columns for:
        "middle": simple moving average
        "upper": middle + width * standard deviation
        "lower": middle - width * standard deviation

    :param data: Series of reals
    :param window: Number of observations to use at each step
    :param width: Number of standard deviations between the middle and each band

    **Usage**

    Plotting a range around a stock's price to see when the price is unusually high or low.

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> closing = Equity(tick='AAPL').price(period='6mo')
    >>> bollinger_bands(data=closing)
    '''
    middle = data.rolling(window).mean()
    spread = width*data.rolling(window).std(ddof=0)
    return pd.DataFrame({"middle": middle, "upper": middle + spread, "lower": middle - spread})

def true_range(data: pd.DataFrame) -> pd.Series:
    '''
    Returns the largest price move of each period, including any gap from the previous close.

    :param data: Data frame of quotes with High, Low, and Close columns
    '''
    previous = data["Close"].shift(1)
    moves = pd.concat([data["High"] - data["Low"], (data["High"] - previous).abs(), (data["Low"] - previous).abs()], axis=1)
    return moves.max(axis=1)

def atr(data: pd.DataFrame, period: int = 14) -> pd.Series:
    '''
    Returns average true range over a given period as series.

    :param data: Data frame of quotes with High, Low, and Close columns
    :param period: Lookback window for the average

    **Usage**

    Measuring how far a stock usually moves in a day, in the same currency as its price.

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> quotes = Equity(tick='AAPL').history(period='6mo')
    >>> atr(data=quotes)
    '''
    return true_range(data).ewm(alpha=1/period, min_periods=period, adjust=False).mean()

def keltner_channels(data: pd.DataFrame, period: int = 20, width: Real = 2) -> pd.DataFrame:
    '''
    Returns dataframe containing columns for:
        "middle": EMA of closing prices
        "upper": middle + width * average true range
        "lower": middle - width * average true range

    :param data: Data frame of quotes with High, Low, and Close columns
    :param period: Lookback window for the EMA and average true range
    :param width: Number of average true ranges between the middle and each band
    '''
    middle = ema(data["Close"], lookback=period)
    spread = width*atr(data, period=period)
    return pd.DataFrame({"middle": middle, "upper": middle + spread, "lower": middle - spread})

def donchian_channels(data: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    '''
    Returns dataframe containing columns for:
        "middle": halfway between upper and lower
        "upper": highest high over the window
        "lower": lowest low over the window

    :param data: Data frame of quotes with High and Low columns
    :param window: Number of observations to look back on at each step
    '''
    upper = data["High"].rolling(window).max()
    lower = data["Low"].rolling(window).min()
    return pd.DataFrame({"middle": (upper + lower)/2, "upper": upper, "lower": lower})

def vwap(data: pd.DataFrame, window: Optional[int] = None) -> pd.Series:
    '''
    Returns volume weighted average price.

    :param data: Data frame of quotes with High, Low, Close, and Volume columns
    :param window: Number of observations to average at each step. If left None, average everything since the first quote

    **Usage**

    Checking if a stock trades above or below the average price paid for it.
    '''
    traded = _typical_price(data)*data["Volume"]
    if window is None:
        return traded.cumsum()/data["Volume"].cumsum()
    return traded.rolling(window).sum()/data["Volume"].rolling(window).sum()

def stochastic(data: pd.DataFrame, period: int = 14, smooth: int = 3, signal: int = 3) -> pd.DataFrame:
    '''
    Returns the stochastic oscillator as a dataframe containing columns for:
        "k": where the close sits between the lowest low (0) and highest high (100), smoothed
        "d": simple moving average of k

    :param data: Data frame of quotes with High, Low, and Close columns
    :param period: Lookback window for the highest high and lowest low
    :param smooth: Number of observations used to smooth k. Use 1 for no smoothing
    :param signal: Number of observations used to average k into d

    **Usage**

    Plotting under a stock's price to see when it closes near the top (above 80) or bottom (below 20) of its recent range.

    **Examples**

    >>> from loubach.instrument.equity import Equity
    >>> quotes = Equity(tick='AAPL').history(period='6mo')
    >>> stochastic(data=quotes)
    '''
    low = data["Low"].rolling(period).min()
    high = data["High"].rolling(period).max()
    k = (100*(data["Close"] - low)/(high - low)).rolling(smooth).mean()
    return pd.DataFrame({"k": k, "d": k.rolling(signal).mean()})

def williams_r(data: pd.DataFrame, period: int = 14) -> pd.Series:
    '''
    Returns Williams %R, which ranges from -100 (close at the lowest low) to 0 (close at the highest high).

    :param data: Data frame of quotes with High, Low, and Close columns
    :param period: Lookback window for the highest high and lowest low
    '''
    low = data["Low"].rolling(period).min()
    high = data["High"].rolling(period).max()
    return -100*(high - data["Close"])/(high - low)

def cci(data: pd.DataFrame, period: int = 20) -> pd.Series:
    '''
    Returns commodity channel index, which measures how far the price is from its average.

    :param data: Data frame of quotes with High, Low, and Close columns
    :param period: Lookback window for the average
    '''
    typical = _typical_price(data)
    average = typical.rolling(period).mean()
    deviation = typical.rolling(period).apply(lambda values: np.abs(values - values.mean()).mean(), raw=True)
    return (typical - average)/(0.015*deviation)

def momentum(data: pd.Series, period: int = 10) -> pd.Series:
    '''
    Returns percent change over a given period as series.

    :param data: Series of reals
    :param period: Number of observations to look back on
    '''
    return 100*data.pct_change(period)

def obv(data: pd.DataFrame) -> pd.Series:
    '''
    Returns on balance volume. Adds volume when the price closes up and subtracts volume when the price closes down.

    :param data: Data frame of quotes with Close and Volume columns
    '''
    return (np.sign(data["Close"].diff()).fillna(0)*data["Volume"]).cumsum()

def adx(data: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    '''
    Returns average directional index as a dataframe containing columns for:
        "adx": strength of the trend from 0 to 100, in either direction
        "plus": strength of upward moves
        "minus": strength of downward moves

    :param data: Data frame of quotes with High, Low, and Close columns
    :param period: Lookback window for the averages

    **Usage**

    Checking if a stock is trending (above 25) before trusting a moving average.
    '''
    up = data["High"].diff()
    down = -data["Low"].diff()
    average_range = atr(data, period=period)

    plus = _wilder(up.where((up > down) & (up > 0), 0.0), period)*100/average_range
    minus = _wilder(down.where((down > up) & (down > 0), 0.0), period)*100/average_range
    strength = 100*(plus - minus).abs()/(plus + minus)
    return pd.DataFrame({"adx": _wilder(strength, period), "plus": plus, "minus": minus})

def _wilder(data: pd.Series, period: int) -> pd.Series:
    return data.ewm(alpha=1/period, min_periods=period, adjust=False).mean()

def _typical_price(data: pd.DataFrame) -> pd.Series:
    return (data["High"] + data["Low"] + data["Close"])/3
