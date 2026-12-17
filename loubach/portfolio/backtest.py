import pandas as pd

from numbers import Real

from loubach.error import *
from loubach.math import risk

class Backtest:
    '''
    Test how a strategy would have done on past prices.
    '''
    def __init__(self, prices: pd.Series, signal: pd.Series, cash: Real = 10000, fee: Real = 0.0, trading_periods: int = 252):
        '''
        Run a strategy over a series of prices. Trades are made at the closing price of the day the signal changes.

        :param prices: Series of prices
        :param signal: Series of 1 (hold) and 0 (cash), like the ones in loubach.portfolio.strategy. Use -1 to bet against the price
        :param cash: Amount of money to start with
        :param fee: Cost of each trade as a share of the amount traded (0.001 is 0.1%)
        :param trading_periods: Number of periods per year used for annualizing (default 252 trading days)

        **Examples**

        >>> from loubach.portfolio.strategy import moving_average_cross
        >>> closing = Equity(tick='AAPL').price(period='5y')
        >>> bt = Backtest(prices=closing, signal=moving_average_cross(closing), fee=0.001)
        >>> bt.summary()
        '''
        if len(prices) < 2:
            raise OperationOnSeriesError("Need at least two prices to run a backtest.")
        self.prices = prices
        self.signal = signal.reindex(prices.index).fillna(0)
        self.cash = cash
        self.fee = fee
        self.trading_periods = trading_periods

        # a signal is only known at the close, so it earns from the next period on
        self.held = self.signal.shift(1).fillna(0)
        traded = self.held.diff().abs().fillna(0)
        self.market_returns = prices.pct_change().fillna(0)
        self.returns = (1 + self.held*self.market_returns)*(1 - traded*fee) - 1

        self.value = (cash*(1 + self.returns).cumprod()).rename("strategy")
        self.market_value = (cash*(1 + self.market_returns).cumprod()).rename("buy and hold")

    def trades(self) -> pd.DataFrame:
        '''
        Returns a data frame with the entry date, exit date, and return of each trade.

        **Examples**

        >>> bt.trades()
        '''
        rows = []
        blocks = (self.held != self.held.shift(1)).cumsum()
        dates = self.prices.index
        for _, block in self.held.groupby(blocks):
            if block.iloc[0] == 0:
                continue
            first = dates.get_loc(block.index[0])
            rows.append({
                "entry": dates[first - 1],
                "exit": block.index[-1],
                "return": risk.total_return(self.returns[block.index]),
            })
        return pd.DataFrame(rows, columns=["entry", "exit", "return"])

    def summary(self) -> dict:
        '''
        Returns the main results of the strategy next to buying and holding.

        **Examples**

        >>> bt.summary()
        {'total_return': 0.61, 'buy_and_hold': 0.87, 'annualized_return': 0.1, 'volatility': 0.17, 'sharpe_ratio': 0.59,
         'max_drawdown': -0.18, 'trades': 12, 'win_rate': 0.58}
        '''
        returns = self.returns.iloc[1:]
        trades = self.trades()
        return {
            "total_return": risk.total_return(returns),
            "buy_and_hold": risk.total_return(self.market_returns),
            "annualized_return": risk.annualized_return(returns, self.trading_periods),
            "volatility": risk.volatility(returns, self.trading_periods),
            "sharpe_ratio": risk.sharpe_ratio(returns, trading_periods=self.trading_periods),
            "max_drawdown": risk.max_drawdown(returns),
            "trades": len(trades),
            "win_rate": float((trades["return"] > 0).mean()) if len(trades) else 0.0,
        }

    def __repr__(self) -> str:
        return f"Backtest(total_return={risk.total_return(self.returns):.4f}, trades={len(self.trades())})"
