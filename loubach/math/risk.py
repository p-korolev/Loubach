'''
Module for risk and return measures. Functions take a series of returns, where 0.01 means a 1% gain.
'''

import pandas as pd
import numpy as np

from numbers import Real

from loubach.math import stats

def total_return(returns: pd.Series) -> float:
    '''
    Returns the overall percent change after every return in the series.

    :param returns: Series of returns
    '''
    return float((1 + returns).prod() - 1)

def annualized_return(returns: pd.Series, trading_periods: int = 252) -> float:
    '''
    Returns the yearly return that would lead to the same total return.

    :param returns: Series of returns
    :param trading_periods: Number of periods per year (default 252 trading days)
    '''
    return float((1 + total_return(returns))**(trading_periods/len(returns)) - 1)

def volatility(returns: pd.Series, trading_periods: int = 252) -> float:
    '''
    Returns annualized volatility, which is how much returns usually swing in a year.

    :param returns: Series of returns
    :param trading_periods: Number of periods per year (default 252 trading days)
    '''
    return float(stats.standard_deviation(returns)*np.sqrt(trading_periods))

def sharpe_ratio(returns: pd.Series, risk_free_rate: Real = 0.0, trading_periods: int = 252) -> float:
    '''
    Returns the annualized Sharpe ratio, which is the return earned for each unit of volatility.

    :param returns: Series of returns
    :param risk_free_rate: Annualized risk-free rate to subtract from the return (default 0.0)
    :param trading_periods: Number of periods per year (default 252 trading days)

    **Examples**

    >>> from loubach.math.series import change
    >>> returns = change(Equity(tick='AAPL').price(period='1y')).dropna()
    >>> sharpe_ratio(returns, risk_free_rate=0.04)
    '''
    return _ratio(annualized_return(returns, trading_periods) - risk_free_rate, volatility(returns, trading_periods))

def sortino_ratio(returns: pd.Series, risk_free_rate: Real = 0.0, trading_periods: int = 252) -> float:
    '''
    Returns the annualized Sortino ratio. Same as the Sharpe ratio, but only losing periods count as risk.

    :param returns: Series of returns
    :param risk_free_rate: Annualized risk-free rate to subtract from the return (default 0.0)
    :param trading_periods: Number of periods per year (default 252 trading days)
    '''
    losses = (returns - risk_free_rate/trading_periods).clip(upper=0)
    downside = np.sqrt((losses**2).mean()*trading_periods)
    return _ratio(annualized_return(returns, trading_periods) - risk_free_rate, downside)

def drawdown(returns: pd.Series) -> pd.Series:
    '''
    Returns percent decline from the highest value so far at each point.

    :param returns: Series of returns
    '''
    growth = (1 + returns).cumprod()
    return growth/growth.cummax().clip(lower=1) - 1

def max_drawdown(returns: pd.Series) -> float:
    '''
    Returns the largest percent decline from a high point.

    :param returns: Series of returns
    '''
    return float(drawdown(returns).min())

def calmar_ratio(returns: pd.Series, trading_periods: int = 252) -> float:
    '''
    Returns the annualized return divided by the largest decline.

    :param returns: Series of returns
    :param trading_periods: Number of periods per year (default 252 trading days)
    '''
    return _ratio(annualized_return(returns, trading_periods), abs(max_drawdown(returns)))

def value_at_risk(returns: pd.Series, confidence: Real = 0.95) -> float:
    '''
    Returns the loss that was not exceeded in the given share of past periods, as a positive number.

    :param returns: Series of returns
    :param confidence: Share of periods to cover (default 0.95)

    **Examples**

    >>> # on 95% of days, the loss was smaller than 2.1%
    >>> value_at_risk(returns)
    0.021
    '''
    return float(-np.quantile(returns, 1 - confidence))

def expected_shortfall(returns: pd.Series, confidence: Real = 0.95) -> float:
    '''
    Returns the average loss over the periods that were worse than the value at risk, as a positive number.

    :param returns: Series of returns
    :param confidence: Share of periods covered by the value at risk (default 0.95)
    '''
    cutoff = -value_at_risk(returns, confidence)
    return float(-returns[returns <= cutoff].mean())

def beta(returns: pd.Series, market: pd.Series) -> float:
    '''
    Returns how much the returns move for each 1% move of the market.

    :param returns: Series of returns
    :param market: Series of returns for the market, like the S&P 500
    '''
    both = pd.concat([returns, market], axis=1, join="inner").dropna()
    return float(both.cov().iloc[0, 1]/both.iloc[:, 1].var())

def monthly_returns(returns: pd.Series) -> pd.DataFrame:
    '''
    Returns a data frame of returns with one row per year and one column per month.

    :param returns: Series of returns indexed by date
    '''
    monthly = (1 + returns).groupby([returns.index.year, returns.index.month]).prod() - 1
    return monthly.unstack().reindex(columns=range(1, 13)).rename_axis(index="year", columns="month")

def _ratio(top: Real, bottom: Real) -> float:
    # avoid dividing by zero for a series that never moves
    if np.isclose(bottom, 0):
        return float("nan")
    return float(top/bottom)
