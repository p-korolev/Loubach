import numpy as np
import pandas as pd

from numbers import Real
from scipy.optimize import minimize
from typing import Dict, Optional, Union, List

from loubach.error import *

class Optimizer:
    '''
    Find how to split money between instruments, based on their past returns. Weights are never negative and add up to 1.
    '''
    def __init__(self, prices: pd.DataFrame, risk_free_rate: Real = 0.0, trading_periods: int = 252):
        '''
        :param prices: Data frame of prices with one column per ticker, like the one from load_prices()
        :param risk_free_rate: Annualized risk-free rate used for the Sharpe ratio (default 0.0)
        :param trading_periods: Number of periods per year used for annualizing (default 252 trading days)

        **Examples**

        >>> from loubach.data.load import load_prices
        >>> prices = load_prices('AAPL', 'JNJ', 'XOM', 'KO', period='5y')
        >>> opt = Optimizer(prices)
        >>> opt.max_sharpe()
        '''
        returns = prices.pct_change().dropna()
        if len(returns) < 2:
            raise OperationOnSeriesError("Need at least three prices per ticker to find weights.")
        self.ticks = list(prices.columns)
        self.risk_free_rate = risk_free_rate
        self.yearly_returns = returns.mean()*trading_periods
        self.covariance = returns.cov()*trading_periods

    def performance(self, weights: Union[Dict[str, float], List[float]]) -> dict:
        '''
        Returns the yearly return, volatility, and Sharpe ratio of the given weights.

        :param weights: Weights keyed by ticker, or a list in the same order as the price columns

        **Examples**

        >>> opt.performance({'AAPL': 0.5, 'KO': 0.5})
        {'return': 0.17, 'volatility': 0.18, 'sharpe_ratio': 0.94}
        '''
        if isinstance(weights, dict):
            weights = [weights.get(t, 0.0) for t in self.ticks]
        w = np.asarray(weights, dtype=float)
        gain = float(w @ self.yearly_returns.to_numpy())
        swing = float(np.sqrt(w @ self.covariance.to_numpy() @ w))
        return {"return": gain, "volatility": swing, "sharpe_ratio": (gain - self.risk_free_rate)/swing}

    def max_sharpe(self) -> Dict[str, float]:
        '''
        Returns the weights with the highest Sharpe ratio, keyed by ticker.
        '''
        return self._named(self._solve(lambda w: -self.performance(w)["sharpe_ratio"]))

    def min_volatility(self) -> Dict[str, float]:
        '''
        Returns the weights with the lowest volatility, keyed by ticker.
        '''
        return self._named(self._solve(lambda w: self.performance(w)["volatility"]))

    def frontier(self, points: int = 40) -> pd.DataFrame:
        '''
        Returns the lowest volatility possible for a range of yearly returns, along with the weights for each.

        :param points: Number of returns to solve for
        '''
        lowest = self.performance(self.min_volatility())["return"]
        rows = []
        for target in np.linspace(lowest, self.yearly_returns.max(), points):
            w = self._solve(lambda w: self.performance(w)["volatility"], target=target)
            result = self.performance(w)
            rows.append({"return": result["return"], "volatility": result["volatility"], **self._named(w)})
        return pd.DataFrame(rows)

    def _solve(self, goal, target: Optional[float] = None) -> np.ndarray:
        n = len(self.ticks)
        gains = self.yearly_returns.to_numpy()
        rules = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
        if target is not None:
            rules.append({"type": "eq", "fun": lambda w: w @ gains - target})
        result = minimize(goal, np.full(n, 1/n), method="SLSQP", bounds=[(0, 1)]*n, constraints=rules, options={"maxiter": 500})
        if not result.success:
            raise OperationOnSeriesError(f"Could not find weights: {result.message}")
        return result.x

    def _named(self, weights: np.ndarray) -> Dict[str, float]:
        return {t: abs(round(float(w), 4)) for t, w in zip(self.ticks, weights)}
