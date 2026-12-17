import numpy as np
import pandas as pd
import pytest

import loubach as lb
from loubach.error import *

class FlatStock:
    '''Instrument whose price never moves.'''
    tick, priceable_type = "FLAT", lb.Priceable.EQUITY

    def __init__(self, tick):
        self.tick = tick
    def currency(self):
        return "USD"
    def current_price(self):
        return 10.0
    def get_price_at(self, time):
        return 10.0
    def price(self, start, **options):
        return pd.Series(10.0, index=pd.bdate_range(start, "2024-03-01"))

@pytest.fixture
def book():
    return lb.Portfolio(lb.Holding(lb.Equity("AAPL"), 10, "2024-01-02"), lb.Holding(lb.Equity("KO"), 5, "2024-06-03"), name="Book")

def test_buying_more_is_not_a_gain():
    p = lb.Portfolio(lb.Holding(FlatStock("A"), 10, "2024-01-02"), lb.Holding(FlatStock("B"), 10, "2024-02-01"))
    assert p.portfolio_value_history().iloc[[0, -1]].tolist() == [100, 200]
    assert p.total_return() == 0
    assert p.volatility() == 0
    assert p.max_drawdown() == 0

def test_one_holding_matches_its_price(book):
    single = lb.Portfolio(book.holdings[0])
    prices = lb.Equity("AAPL").price(start="2024-01-02")
    assert single.total_return() == pytest.approx(prices.iloc[-1]/prices.iloc[0] - 1)

def test_portfolio_measures(book):
    assert sum(book.weights().values()) == pytest.approx(1)
    assert book.sector_allocation() == {"Technology": pytest.approx(1)}
    assert -1 < book.max_drawdown() < 0
    assert np.isfinite([book.sharpe_ratio(), book.sortino_ratio(), book.value_at_risk(), book.beta(lb.ETF("SPY"))]).all()
    assert book.summary()["holdings"] == 2
    assert len(book.portfolio_value_history(union_index=False)) < len(book.portfolio_value_history())

def test_adding_and_removing(book):
    with pytest.raises(DuplicateHoldingError):
        book.add_holding(lb.Holding(lb.Equity("AAPL"), 1))
    assert book.remove_holding("KO").tick == "KO"
    with pytest.raises(HoldingNotFoundError):
        book.get_holding("KO")
    with pytest.raises(EmptyPortfolioError):
        lb.Portfolio().current_value()
    with pytest.warns(UserWarning, match="EUR"):
        book.add_holding(lb.Holding(lb.Equity("SAP.DE"), 1))

def test_holding_text():
    h = lb.Holding(lb.Equity("AAPL"), 10)
    assert "AAPL" in repr(h) and "AAPL" in str(h)
    assert h.currency == "USD" and h.profit() == 0

def test_backtest_only_earns_after_the_signal():
    dates = pd.bdate_range("2024-01-01", periods=5)
    prices = pd.Series([100, 110, 121, 121, 60.5], index=dates)
    signal = pd.Series([0, 1, 1, 0, 0], index=dates)
    bt = lb.Backtest(prices, signal, cash=1000)
    # bought at 110, sold at 121
    assert bt.value.iloc[-1] == pytest.approx(1100)
    assert bt.trades().iloc[0].tolist() == [dates[1], dates[3], pytest.approx(0.1)]
    assert bt.summary()["trades"] == 1 and bt.summary()["win_rate"] == 1

def test_backtest_fees_and_always_holding(closing):
    always = pd.Series(1, index=closing.index)
    bt = lb.Backtest(closing, always)
    assert bt.value.iloc[-1] == pytest.approx(bt.market_value.iloc[-1])
    assert lb.Backtest(closing, always, fee=0.01).value.iloc[-1] == pytest.approx(0.99*bt.value.iloc[-1])

@pytest.mark.parametrize("name", ["moving_average_cross", "macd_cross", "rsi_reversal"])
def test_strategies_only_hold_or_wait(closing, name):
    assert set(getattr(lb.strategy, name)(closing).unique()) <= {0, 1}

def test_optimizer():
    prices = lb.load_prices("AAPL", "KO", "SPY", period="1y")
    opt = lb.Optimizer(prices)
    best, calm = opt.max_sharpe(), opt.min_volatility()
    assert sum(best.values()) == pytest.approx(1, abs=1e-3) and min(best.values()) >= 0
    for w in np.random.default_rng(0).dirichlet([1, 1, 1], 300):
        assert opt.performance(w)["sharpe_ratio"] <= opt.performance(best)["sharpe_ratio"] + 1e-3
        assert opt.performance(w)["volatility"] >= opt.performance(calm)["volatility"] - 1e-3
    assert opt.frontier(10)["return"].is_monotonic_increasing

def test_simulation():
    returns = pd.Series([0.01, -0.01, 0.02])
    sim = lb.Simulation(returns, start_value=100, periods=20, paths=50, seed=1)
    assert sim.paths.shape == (21, 50) and (sim.paths.iloc[0] == 100).all()
    assert sim.paths.equals(lb.Simulation(returns, start_value=100, periods=20, paths=50, seed=1).paths)
    assert sim.summary()["bad"] <= sim.summary()["middle"] <= sim.summary()["good"]
    assert lb.Simulation(pd.Series([0.01]), paths=5).chance_of_loss() == 0
