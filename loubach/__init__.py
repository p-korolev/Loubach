"""Loubach: A toolkit for quantitative market analysis"""
__version__ = "2.0.0"

from loubach.data.load import Load, load_prices
from loubach.instrument import Crypto, Currency, Equity, ETF, Future, Index, Instrument, MutualFund
from loubach.math import pairs, risk, series, stats, technicals, trend
from loubach.portfolio import Backtest, Holding, Optimizer, Portfolio, Simulation, strategy
from loubach.timeseries import (BacktestPlot, ComparePlot, CorrelationPlot, FrontierPlot, PairPlot, PortfolioPlot, SimulationPlot,
                                SinglePricePlot, TimeSeriesPlot)
from loubach.types import Interval, Period, Priceable, QuoteTiming
