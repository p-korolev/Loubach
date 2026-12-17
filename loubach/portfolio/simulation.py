import numpy as np
import pandas as pd

from numbers import Real
from typing import Optional, Tuple

from loubach.error import *

class Simulation:
    '''
    Simulate many possible futures by replaying past returns in a random order.
    '''
    def __init__(self, returns: pd.Series, start_value: Real = 10000, periods: int = 252, paths: int = 1000, seed: Optional[int] = None):
        '''
        :param returns: Series of past returns, like the one from Portfolio.returns()
        :param start_value: Value to start every path with
        :param periods: Number of periods to simulate (252 trading days is about a year)
        :param paths: Number of futures to simulate
        :param seed: Any whole number. Use the same number to get the same result again

        **Examples**

        >>> sim = Simulation(my_portfolio.returns(), start_value=10000, periods=252)
        >>> sim.summary()
        '''
        past = returns.dropna().to_numpy()
        if len(past) == 0:
            raise OperationOnSeriesError("Need at least one return to simulate from.")
        picks = np.random.default_rng(seed).choice(past, size=(periods, paths))
        growth = np.vstack([np.ones(paths), np.cumprod(1 + picks, axis=0)])
        self.start_value = start_value
        self.paths = pd.DataFrame(start_value*growth)

    def percentiles(self, levels: Tuple[Real, ...] = (5, 25, 50, 75, 95)) -> pd.DataFrame:
        '''
        Returns a data frame with one column per level. 5% of paths are below the column for 5, and so on.

        :param levels: Levels between 0 and 100
        '''
        return pd.DataFrame(np.percentile(self.paths, levels, axis=1).T, columns=list(levels))

    def chance_of_loss(self) -> float:
        '''
        Returns the share of paths that end below the starting value.
        '''
        return float((self.paths.iloc[-1] < self.start_value).mean())

    def summary(self) -> dict:
        '''
        Returns the final value of a bad (5), middle (50), and good (95) path, and the chance of a loss.

        **Examples**

        >>> sim.summary()
        {'bad': 8412.55, 'middle': 11620.31, 'good': 16103.87, 'chance_of_loss': 0.21}
        '''
        bad, middle, good = np.percentile(self.paths.iloc[-1], (5, 50, 95))
        return {"bad": float(bad), "middle": float(middle), "good": float(good), "chance_of_loss": self.chance_of_loss()}
