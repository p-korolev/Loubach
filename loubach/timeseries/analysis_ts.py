import numpy as np
import pandas as pd

from pathlib import Path
from typing import Union, Optional, List, Tuple

from loubach.math import pairs, risk
from loubach.math.series import scale
from loubach.portfolio.backtest import Backtest
from loubach.portfolio.optimizer import Optimizer
from loubach.portfolio.simulation import Simulation
from loubach.timeseries import style as st
from loubach.timeseries.priceable_ts import TimeSeriesPlot

class ComparePlot(TimeSeriesPlot):
    '''
    Plots several price series on the same scale, where each one starts at 100.
    '''
    def __init__(self, prices: pd.DataFrame, colors: Union[str, List[str]] = "terminal", dark: bool = True):
        '''
        :param prices: Data frame of prices with one column per ticker, like the one from load_prices()
        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background

        **Examples**

        >>> from loubach.data.load import load_prices
        >>> ComparePlot(load_prices('AAPL', 'MSFT', 'NVDA', period='1y')).display()
        '''
        scaled = prices.dropna().apply(scale)
        ticks = list(scaled.columns)
        super().__init__(core=scaled[ticks[0]], label=f"{ticks[0]} {st.price_number(scaled[ticks[0]].iloc[-1])}", colors=colors, dark=dark)
        for t in ticks[1:]:
            self.include(scaled[t], label=t)
        self.title = " / ".join(ticks)
        self.headline = ("", "start = 100")
        self.tag_all = True

    def display(self, title: Optional[str] = None, figsize: Optional[Tuple[float, float]] = None, save: Optional[Union[Path, str]] = None):
        return super().display(title=title or self.title, figsize=figsize, save=save)

    def interactive(self, title: Optional[str] = None, candles: bool = False):
        return super().interactive(title=title or self.title)


class PairPlot(ComparePlot):
    '''
    Plots two price series on the same scale, with their divergence, spread, and correlation below.
    '''
    def __init__(self, first: pd.Series, second: pd.Series, window: int = 60, colors: Union[str, List[str]] = "terminal", dark: bool = True,
                 lookback: Optional[str] = None):
        '''
        :param first: Series of prices
        :param second: Series of prices
        :param window: Number of observations used for the correlation and average spread
        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background
        :param lookback: If given, mark the max, min, and average divergence over this lookback, drawn from
                         {'3d', '1wk', '1mo', '3mo', '6mo', '1y', 'all'}

        **Examples**

        >>> prices = load_prices('KO', 'PEP', period='2y')
        >>> PairPlot(prices['KO'], prices['PEP'], lookback='3mo').display()
        '''
        names = [first.name or "first", second.name or "second"]
        prices = pd.concat([first, second], axis=1, join="inner").dropna().set_axis(names, axis=1)
        super().__init__(prices, colors=colors, dark=dark)

        first, second = prices[names[0]], prices[names[1]]
        self.headline = (f"{pairs.correlation(first, second):.2f}", "correlation")
        self.include_panel("DIVERGENCE", lines=self._divergence_lines(pairs.divergence(first, second), lookback))
        self.include_panel(f"SPREAD Z-SCORE {window}", lines={"": pairs.spread_zscore(first, second, window=window)}, levels=[-2, 2])
        self.include_panel(f"CORRELATION {window}", lines={"": pairs.correlation(first, second, window=window)}, levels=[0])

    def _divergence_lines(self, gap: pd.Series, lookback: Optional[str]) -> dict:
        lines = {"": gap}
        if lookback is not None:
            recent = pairs.last_days(gap, lookback)
            for name, value in (("MAX", recent.max()), ("MIN", recent.min()), ("AVERAGE", recent.mean())):
                lines[f"{name} {lookback.upper()}"] = pd.Series(value, index=recent.index)
        return lines


class BacktestPlot(TimeSeriesPlot):
    '''
    Plots the value of a backtested strategy against buying and holding, with the strategy's drawdown below.
    A strip along the bottom marks when the strategy was invested.
    '''
    def __init__(self, backtest: Backtest, label: str = "STRATEGY", colors: Union[str, List[str]] = "terminal", dark: bool = True):
        '''
        :param backtest: Backtest to plot
        :param label: Legend label for the strategy
        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background

        **Examples**

        >>> BacktestPlot(bt, label='SMA 20/50').display()
        '''
        super().__init__(core=backtest.value, label=label, colors=colors, dark=dark)
        self.backtest = backtest
        self.note = "  |  strip along the bottom = invested"
        self.include(backtest.market_value, label="BUY AND HOLD")
        self.include_panel("DRAWDOWN %", lines={"": 100*risk.drawdown(backtest.returns)}, levels=[0])

    def _decorate(self, ax, x: np.ndarray) -> None:
        invested = self.backtest.held.to_numpy() != 0
        ax.fill_between(x, 0, 0.018, where=invested, step="mid", color=self.style.line(0), linewidth=0,
                        transform=ax.get_xaxis_transform(), zorder=5)


class SimulationPlot:
    '''
    Plots the range of possible futures from a Simulation.
    '''
    def __init__(self, simulation: Simulation, label: str = "SIMULATION", colors: Union[str, List[str]] = "terminal", dark: bool = True):
        '''
        :param simulation: Simulation to plot
        :param label: Plot title
        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background

        **Examples**

        >>> SimulationPlot(Simulation(my_portfolio.returns())).display()
        '''
        self.simulation = simulation
        self.label = label
        self.style = st.Style(colors=colors, dark=dark)

    def display(self, title: Optional[str] = None, figsize: Tuple[float, float] = (12, 6), save: Optional[Union[Path, str]] = None):
        '''
        Plots the middle path, with shaded ranges that hold 50% and 90% of all paths.

        :param title: Optional plot title
        :param figsize: Figure size in inches
        :param save: File path to save the plot to. The plot is not shown on screen if given
        '''
        style, color = self.style, self.style.line(0)
        levels = self.simulation.percentiles()
        x = levels.index.to_numpy()
        fig, (ax,) = st.new_figure(style, heights=[1], figsize=figsize)
        ax.set_xlim(x[0], x[-1])

        outer, inner = style.shade(color, 0.16), style.shade(color, 0.36)
        ax.fill_between(x, levels[5], levels[95], color=outer, linewidth=0)
        ax.fill_between(x, levels[25], levels[75], color=inner, linewidth=0)
        ax.plot(x, levels[50], color=color, linewidth=2)
        ax.axhline(self.simulation.start_value, color=style.muted, linewidth=0.9, dashes=(6, 4), alpha=0.6)

        for level in (95, 50, 5):
            st.tag(ax, style, levels[level].iloc[-1], color if level == 50 else style.muted)
        places, labels = st.date_ticks(levels.index)
        ax.set_xticks(places[1:-1], [f"day {label}" for label in labels[1:-1]])

        st.write_legend(ax, style, [("MIDDLE PATH", color), ("50% OF PATHS", inner), ("90% OF PATHS", outer)])
        paths, periods = self.simulation.paths.shape[1], len(levels) - 1
        st.write_header(fig, style, title or self.label, f"{paths:,} paths over {periods} periods",
                        st.percent(self.simulation.chance_of_loss(), signed=False), "chance of a loss")
        st.finish(fig, save)
        return fig, ax


class FrontierPlot:
    '''
    Plots the best return possible for each level of volatility, next to each single ticker.
    '''
    def __init__(self, optimizer: Optimizer, label: str = "EFFICIENT FRONTIER", colors: Union[str, List[str]] = "terminal", dark: bool = True):
        '''
        :param optimizer: Optimizer to plot
        :param label: Plot title
        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background

        **Examples**

        >>> FrontierPlot(Optimizer(prices)).display()
        '''
        self.optimizer = optimizer
        self.label = label
        self.style = st.Style(colors=colors, dark=dark)

    def display(self, title: Optional[str] = None, figsize: Tuple[float, float] = (12, 6.5), save: Optional[Union[Path, str]] = None):
        '''
        Plots the frontier, and marks the portfolios with the highest Sharpe ratio and the lowest volatility.

        :param title: Optional plot title
        :param figsize: Figure size in inches
        :param save: File path to save the plot to. The plot is not shown on screen if given
        '''
        style, opt = self.style, self.optimizer
        fig, (ax,) = st.new_figure(style, heights=[1], figsize=figsize)
        curve = opt.frontier()
        ax.plot(100*curve["volatility"], 100*curve["return"], color=style.line(0), linewidth=2, zorder=3)

        swings = np.sqrt(np.diag(opt.covariance))
        ax.scatter(100*swings, 100*opt.yearly_returns, s=55, color=style.muted, edgecolor=style.surface, linewidth=1.5, zorder=4)
        for tick, swing, gain in zip(opt.ticks, swings, opt.yearly_returns):
            ax.annotate(tick, (100*swing, 100*gain), xytext=(9, 0), textcoords="offset points", va="center",
                        fontsize=8.5, family=st.FONT, color=style.ink, zorder=6)

        best = opt.performance(opt.max_sharpe())
        calm = opt.performance(opt.min_volatility())
        for point, color in ((best, style.line(1)), (calm, style.line(2))):
            ax.scatter(100*point["volatility"], 100*point["return"], s=110, color=color, edgecolor=style.surface, linewidth=2, zorder=5)

        ax.margins(x=0.08, y=0.1)
        ax.xaxis.set_major_locator(st.MaxNLocator(8))
        ax.xaxis.set_major_formatter(st.FuncFormatter(lambda v, _: f"{v:g}%"))
        ax.yaxis.set_major_formatter(st.FuncFormatter(lambda v, _: f"{v:g}%"))
        st.write_legend(ax, style, [("FRONTIER", style.line(0)), ("HIGHEST SHARPE", style.line(1)), ("LOWEST VOLATILITY", style.line(2)),
                                    ("SINGLE TICKERS", style.muted)])
        st.write_header(fig, style, title or self.label, "yearly return (up) against yearly volatility (across)",
                        f"{best['sharpe_ratio']:.2f}", "highest sharpe ratio")
        st.finish(fig, save)
        return fig, ax


class CorrelationPlot:
    '''
    Plots how closely each pair of price series moves together, from -1 (opposite) to 1 (together).
    '''
    def __init__(self, prices: pd.DataFrame, label: str = "CORRELATION", colors: Union[str, List[str]] = "terminal", dark: bool = True):
        '''
        :param prices: Data frame of prices with one column per ticker, like the one from load_prices()
        :param label: Plot title
        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background

        **Examples**

        >>> CorrelationPlot(load_prices('AAPL', 'MSFT', 'XOM', 'JNJ', period='1y')).display()
        '''
        self.prices = prices.dropna()
        self.correlations = self.prices.pct_change().corr()
        self.label = label
        self.style = st.Style(colors=colors, dark=dark)

    def display(self, title: Optional[str] = None, figsize: Optional[Tuple[float, float]] = None, save: Optional[Union[Path, str]] = None):
        '''
        Plots a grid with one cell for each pair.

        :param title: Optional plot title
        :param figsize: Figure size in inches (grows with the number of tickers by default)
        :param save: File path to save the plot to. The plot is not shown on screen if given
        '''
        style, n = self.style, len(self.correlations)
        fig, (ax,) = st.new_figure(style, heights=[1], figsize=figsize or (2 + 1.05*n, 1.6 + 0.72*n))
        st.draw_grid(ax, style, self.correlations.to_numpy(), limit=1, text=lambda v: f"{v:.2f}")
        ax.set_xticks(range(n), self.correlations.columns)
        ax.set_yticks(range(n), self.correlations.index)
        st.write_header(fig, style, title or self.label, st.date_span(self.prices.index))
        st.finish(fig, save)
        return fig, ax
