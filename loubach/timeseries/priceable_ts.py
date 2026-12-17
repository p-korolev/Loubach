import numpy as np
import pandas as pd

from typing import Union, Optional, List, Tuple, Dict
from datetime import datetime
from pathlib import Path

from loubach.error import *
from loubach.data.load import match_dates
from loubach.instrument.instrument import Instrument
from loubach.portfolio.portfolio import Portfolio
from loubach.types.time import Period, Interval
from loubach.math import risk, technicals
from loubach.timeseries import style as st

# technicals with their usual lookback, which can be changed by writing 'sma:50'
_PRICE_TECHS = {"sma": 7, "ema": 12, "wma": 20, "bollinger": 20, "rsi": 14, "macd": None, "momentum": 10}
_QUOTE_TECHS = {"vwap": None, "keltner": 20, "donchian": 20, "volume": None, "stochastic": 14, "atr": 14, "adx": 14,
                "cci": 20, "williams": 14, "obv": None}

class TimeSeriesPlot:
    '''
    Base plotting engine for a single time series (price series or portfolio value series) with
    optional overlays (moving averages, bands, other series) and panels below (RSI, stochastics, volume, etc).
    '''
    def __init__(self, core: pd.Series, label: Optional[str] = None, techs: Optional[List[str]] = None,
                 colors: Union[str, List[str]] = "terminal", dark: bool = True):
        '''
        :param core: Series to use as the primary plotted line
        :param label: Legend label for the core series (defaults to core.name)
        :param techs: List of technicals to include, drawn from {'sma', 'ema', 'wma', 'bollinger', 'rsi', 'macd', 'momentum'}
        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background
        '''
        self.core_data = core
        self.ohlc: Optional[pd.DataFrame] = None
        self.label = label or core.name or "series"
        self.style = st.Style(colors=colors, dark=dark)
        self.headline: Optional[Tuple[str, str]] = None
        self.tag_all = False
        self.note = ""
        self.clear_overlays()
        for t in (techs or []):
            self.include_tech(t)

    def include(self, data: pd.Series, label: Optional[str] = None) -> None:
        '''
        Adds an overlay series to be plotted alongside the core series on the same axis.

        :param data: Series to overlay (e.g. an SMA, EMA, or another instrument's price series)
        :param label: Legend label for the overlay (defaults to data.name)

        **Examples**

        >>> plot.include(sma_series, label='SMA(20)')
        '''
        self.included.append((self._align(data), label or data.name or "overlay"))

    def include_band(self, lower: pd.Series, upper: pd.Series, label: str = "band") -> None:
        '''
        Adds a shaded range to be plotted behind the core series.

        :param lower: Series for the bottom of the range
        :param upper: Series for the top of the range
        :param label: Legend label for the range
        '''
        self.bands.append((self._align(lower), self._align(upper), label))

    def include_panel(self, label: str, lines: Optional[Dict[str, pd.Series]] = None, bars: Optional[pd.Series] = None,
                      levels: Optional[List[float]] = None, limits: Optional[Tuple[float, float]] = None) -> None:
        '''
        Adds a separate panel below the core series.

        :param label: Title of the panel
        :param lines: Series to plot as lines, keyed by legend label
        :param bars: Series to plot as bars
        :param levels: Values to mark with a dashed line
        :param limits: Lowest and highest value shown on the panel

        **Examples**

        >>> plot.include_panel('RSI 14', lines={'RSI': rsi(closing)}, levels=[30, 70], limits=(0, 100))
        '''
        lines = {name: self._align(data) for name, data in (lines or {}).items()}
        bars = None if bars is None else self._align(bars)
        self.panels.append({"label": label, "lines": lines, "bars": bars, "levels": levels or [], "limits": limits})

    def include_tech(self, tech: str) -> None:
        '''
        Adds a technical by name. Follow the name with a number to change its lookback.

        :param tech: Name of the technical

        **Examples**

        >>> plot.include_tech('sma')
        >>> plot.include_tech('sma:50')
        '''
        name, _, number = tech.partition(":")
        supported = _PRICE_TECHS if self.ohlc is None else {**_PRICE_TECHS, **_QUOTE_TECHS}
        if name not in supported:
            raise UnsupportedTechnicalError(tech=tech, supported=supported)

        n = int(number) if number else supported[name]
        prices, quotes = self.core_data, self.ohlc
        title = f"{name.upper()} {n}" if n else name.upper()

        if name == "sma":
            self.include(technicals.simple_moving_average(prices, window=n), label=title)
        elif name == "ema":
            self.include(technicals.ema(prices, lookback=n), label=title)
        elif name == "wma":
            self.include(technicals.weighted_moving_average(prices, window=n), label=title)
        elif name == "vwap":
            self.include(technicals.vwap(quotes, window=n), label=title)
        elif name in ("bollinger", "keltner", "donchian"):
            if name == "bollinger":
                band = technicals.bollinger_bands(prices, window=n)
            elif name == "keltner":
                band = technicals.keltner_channels(quotes, period=n)
            else:
                band = technicals.donchian_channels(quotes, window=n)
            self.include_band(band["lower"], band["upper"], label=title)

        elif name == "rsi":
            self.include_panel(title, lines={"": technicals.rsi(prices, period=n).iloc[n:]}, levels=[30, 70], limits=(0, 100))
        elif name == "stochastic":
            s = technicals.stochastic(quotes, period=n)
            self.include_panel(title, lines={"K": s["k"], "D": s["d"]}, levels=[20, 80], limits=(0, 100))
        elif name == "macd":
            m = technicals.macd_frame(prices)
            self.include_panel(title, lines={"MACD": m["macd"], "SIGNAL": m["signal"]}, bars=m["hist"])
        elif name == "adx":
            a = technicals.adx(quotes, period=n)
            self.include_panel(title, lines={"ADX": a["adx"], "+DI": a["plus"], "-DI": a["minus"]}, levels=[25])
        elif name == "williams":
            self.include_panel(title, lines={"": technicals.williams_r(quotes, period=n)}, levels=[-80, -20], limits=(-100, 0))
        elif name == "cci":
            self.include_panel(title, lines={"": technicals.cci(quotes, period=n)}, levels=[-100, 100])
        elif name == "momentum":
            self.include_panel(title, lines={"": technicals.momentum(prices, period=n)}, levels=[0])
        elif name == "atr":
            self.include_panel(title, lines={"": technicals.atr(quotes, period=n)})
        elif name == "obv":
            self.include_panel(title, lines={"": technicals.obv(quotes)})
        elif name == "volume":
            self.include_panel(title, bars=quotes["Volume"])

    def clear_overlays(self) -> None:
        '''Removes all included overlays and panels, leaving only the core series.'''
        self.included: List[Tuple[pd.Series, str]] = []
        self.bands: List[Tuple[pd.Series, pd.Series, str]] = []
        self.panels: List[dict] = []

    def display(self, title: Optional[str] = None, figsize: Optional[Tuple[float, float]] = None, save: Optional[Union[Path, str]] = None):
        '''
        Plots the core series with any included overlays, and any included panels below.

        :param title: Optional plot title (defaults to the core series label)
        :param figsize: Figure size in inches (grows with the number of panels by default)
        :param save: File path to save the plot to. The plot is not shown on screen if given

        **Examples**

        >>> plot.display(title='AAPL Close with SMA/RSI')
        >>> plot.display(save='aapl.png')
        '''
        return self._draw(title=title, figsize=figsize, save=save)

    def interactive(self, title: Optional[str] = None, candles: bool = False):
        '''
        Returns the same plot as a plotly figure that can be zoomed and hovered over.

        :param title: Optional plot title (defaults to the core series label)
        :param candles: True to draw candles instead of a line (only for priceable instruments)

        **Examples**

        >>> plot.interactive().show()
        >>> plot.interactive().write_html('aapl.html')
        '''
        from loubach.timeseries.interactive import build
        return build(self, title=title or self.label, candles=candles and self.ohlc is not None)

    def _align(self, data: pd.Series) -> pd.Series:
        core = self.core_data.index
        if data.index.equals(core):
            return data
        data = data.copy()
        if getattr(data.index, "tz", None) is not None:
            data.index = data.index.tz_localize(None)
        if getattr(core, "tz", None) is not None:
            core = core.tz_localize(None)
        return data.reindex(core).set_axis(self.core_data.index)

    def _draw(self, title=None, figsize=None, save=None, candles=False, panels=None):
        style = self.style
        panels = self.panels if panels is None else panels
        figsize = figsize or (12, 5.6 + 1.5*len(panels))
        fig, axes = st.new_figure(style, heights=[3.4] + [1]*len(panels), figsize=figsize)
        ax = axes[0]
        core = self.core_data
        x = np.arange(len(core))
        ax.set_xlim(-0.5, len(core) - 0.5 + 0.01*len(core))

        # candles use the first two colors, so overlays start after them
        legend = [(self.label, None if candles else style.line(0))]
        color = 1
        for lower, upper, label in self.bands:
            ax.fill_between(x, lower, upper, color=style.shade(style.line(color), 0.13), linewidth=0, zorder=0.5)
            for edge in (lower, upper):
                ax.plot(x, edge, color=style.shade(style.line(color), 0.65), linewidth=1, zorder=2)
            legend.append((label, style.line(color)))
            color += 1
        for overlay, label in self.included:
            ax.plot(x, overlay, color=style.line(color), linewidth=1.5, zorder=3, solid_capstyle="round", solid_joinstyle="round")
            legend.append((f"{label} {st.price_number(_last(overlay))}", style.line(color)))
            color += 1

        if candles:
            _draw_candles(ax, style, x, self.ohlc)
        else:
            ax.plot(x, core, color=style.line(0), linewidth=2, zorder=4, solid_capstyle="round", solid_joinstyle="round")
        ax.margins(y=0.07)
        ax.autoscale_view(scalex=False)
        if not candles and not self.bands and not self.tag_all:
            st.fade(ax, x, core.to_numpy(dtype=float), style.line(0))

        for panel_ax, panel in zip(axes[1:], panels):
            self._draw_panel(panel_ax, panel, x)

        places, labels = st.date_ticks(core.index)
        axes[-1].set_xticks(places, labels)
        st.write_legend(ax, style, legend)
        last = _last(core)
        tags = [(last, style.line(0))]
        if candles:
            rose = self.ohlc["Close"].iloc[-1] >= self.ohlc["Open"].iloc[-1]
            tags = [(last, style.up if rose else style.down)]
        elif self.tag_all:
            tags += [(_last(overlay), style.line(i + 1)) for i, (overlay, _) in enumerate(self.included)]
        self._draw_tags(ax, tags)
        self._decorate(ax, x)

        value, note = self.headline or (st.price_number(last), f"{st.percent(last/core.dropna().iloc[0] - 1)} over period")
        st.write_header(fig, style, title or self.label, st.date_span(core.index) + self.note, value, note)
        st.finish(fig, save)
        return fig, (axes if panels else ax)

    def _draw_tags(self, ax, tags: List[Tuple[float, str]]) -> None:
        low, high = ax.get_ylim()
        placed = []
        for value, color in tags:
            # skip a tag that would cover another one, its value is still in the legend
            if all(abs(value - other) > 0.06*(high - low) for other in placed):
                st.tag(ax, self.style, value, color)
                placed.append(value)

    def _decorate(self, ax, x: np.ndarray) -> None:
        pass

    def _draw_panel(self, ax, panel: dict, x: np.ndarray) -> None:
        style = self.style
        legend = [(panel["label"], None)]
        if panel["limits"]:
            ax.set_ylim(*panel["limits"])

        if panel["bars"] is not None:
            bars = panel["bars"]
            # color by sign when bars go below zero, otherwise by whether the core series went up
            rising = bars >= 0 if bars.min() < 0 else self.core_data.diff().fillna(0) >= 0
            shades = [style.shade(style.up if up else style.down, 0.6) for up in rising]
            ax.bar(x, bars, width=0.72, color=shades, linewidth=0)
            if not panel["lines"]:
                legend = [(f"{panel['label']} {st.short_number(_last(bars))}", None)]

        for level in panel["levels"]:
            ax.axhline(level, color=style.muted, linewidth=0.9, dashes=(6, 4), alpha=0.6, zorder=1)
        for i, (name, data) in enumerate(panel["lines"].items()):
            ax.plot(x, data, color=style.line(i), linewidth=1.5, zorder=3, solid_capstyle="round", solid_joinstyle="round")
            legend.append((f"{name} {st.price_number(_last(data))}".strip(), style.line(i)))

        if len(panel["levels"]) == 2:
            low, high = panel["levels"]
            data = next(iter(panel["lines"].values())).to_numpy(dtype=float)
            tint = style.shade(style.line(0), 0.35)
            ax.fill_between(x, data, high, where=data > high, interpolate=True, color=tint, linewidth=0)
            ax.fill_between(x, data, low, where=data < low, interpolate=True, color=tint, linewidth=0)
        if len(panel["levels"]) == 2:
            ax.set_yticks(panel["levels"])
            ax.grid(False)
        else:
            ax.yaxis.set_major_locator(st.MaxNLocator(3, steps=[1, 2, 2.5, 5, 10]))
        st.write_legend(ax, style, legend)


class SinglePricePlot(TimeSeriesPlot):
    '''
    Plots a single priceable instrument's price series, with optional technical overlays.
    '''
    def __init__(self,
                 priceable: Instrument,
                 start: Optional[Union[datetime, str]] = None,
                 end: Optional[Union[datetime, str]] = None,
                 period: Optional[Union[Period, str]] = None,
                 interval: Optional[Union[Interval, str]] = Interval.DAY,
                 qtime_pref: str = "Close",
                 techs: Optional[List[str]] = None,
                 colors: Union[str, List[str]] = "terminal",
                 dark: bool = True):
        '''
        :param priceable: Priceable instrument to plot
        :param start: Optional start date for data lookback
        :param end: Optional end date for data lookback
        :param period: Optional period for data lookback (alternative to start/end)
        :param interval: Interval between quotes during lookback (Interval.DAY by default)
        :param qtime_pref: Which OHLC column to plot as the core series ("Close" by default)
        :param techs: List of technicals to include. On the price: {'sma', 'ema', 'wma', 'vwap', 'bollinger', 'keltner', 'donchian'}.
                      In a panel below: {'volume', 'rsi', 'stochastic', 'macd', 'adx', 'atr', 'cci', 'williams', 'momentum', 'obv'}.
                      Follow the name with a number to change its lookback, like 'sma:50'
        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background

        **Examples**

        >>> from loubach.instrument.equity import Equity
        >>> spp = SinglePricePlot(priceable=Equity(tick='AAPL'), period='6mo', techs=['sma:20', 'rsi'])
        >>> spp.display()
        '''
        ohlc = priceable.history(start=start, end=end, period=period, interval=interval)
        ohlc.index = match_dates(ohlc["Close"], interval=interval).index
        price_series = ohlc[str(qtime_pref)].copy()
        price_series.name = getattr(priceable, "tick", str(qtime_pref))

        super().__init__(core=price_series, colors=colors, dark=dark)
        self.ohlc = ohlc
        for t in (techs or []):
            self.include_tech(t)

    def candles(self, volume: bool = True, title: Optional[str] = None, figsize: Optional[Tuple[float, float]] = None,
                save: Optional[Union[Path, str]] = None):
        '''
        Plots open, high, low, and close prices as candles, with any included overlays and panels.

        :param volume: Whether to include a volume panel
        :param title: Optional plot title (defaults to the ticker)
        :param figsize: Figure size in inches (grows with the number of panels by default)
        :param save: File path to save the plot to. The plot is not shown on screen if given

        **Examples**

        >>> spp.candles()
        >>> spp.candles(volume=False, save='aapl_candles.png')
        '''
        panels = list(self.panels)
        if volume and not any(p["label"] == "VOLUME" for p in panels):
            panels.insert(0, {"label": "VOLUME", "lines": {}, "bars": self.ohlc["Volume"], "levels": [], "limits": None})
        return self._draw(title=title, figsize=figsize, save=save, candles=True, panels=panels)


class PortfolioPlot(TimeSeriesPlot):
    '''
    Plots a Portfolio's aggregate value over time, with optional per-holding overlays, technical
    overlays, and drawdown visualization.
    '''
    def __init__(self,
                 portfolio: Portfolio,
                 interval: Optional[Union[Interval, str]] = Interval.DAY,
                 techs: Optional[List[str]] = None,
                 show_holdings: bool = False,
                 colors: Union[str, List[str]] = "terminal",
                 dark: bool = True):
        '''
        :param portfolio: Portfolio to plot
        :param interval: Interval used to build the underlying value history
        :param techs: List of technicals to include, drawn from {'sma', 'ema', 'wma', 'bollinger', 'rsi', 'macd', 'momentum'}
        :param show_holdings: If True, overlays each individual holding's value history alongside the total
        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background

        **Examples**

        >>> from loubach.portfolio.portfolio import Portfolio
        >>> pp = PortfolioPlot(portfolio=my_portfolio, techs=['sma'], show_holdings=True)
        >>> pp.display()
        >>> pp.display_with_drawdown()
        >>> pp.report()
        '''
        self.portfolio = portfolio
        self.holding_values = portfolio.holding_value_history(interval=interval)
        self.returns = portfolio.returns(interval=interval, values=self.holding_values)
        value_series = self.holding_values.ffill().sum(axis=1)
        value_series.name = portfolio.name or "Portfolio Value"
        super().__init__(core=value_series, techs=techs, colors=colors, dark=dark)

        if show_holdings:
            for tick in self.holding_values:
                self.include(self.holding_values[tick], label=tick)

    def drawdown(self) -> pd.Series:
        '''
        Returns the portfolio's drawdown series: percent decline from the running peak at each point.
        Buying a new holding does not count as a gain.

        **Examples**

        >>> pp.drawdown().min()
        -0.14
        '''
        return risk.drawdown(self.returns).rename("drawdown")

    def display_with_drawdown(self, title: Optional[str] = None, figsize: Optional[Tuple[float, float]] = None,
                              save: Optional[Union[Path, str]] = None):
        '''
        Plots portfolio value (with any included overlays) on top and drawdown on a panel below.

        :param title: Optional plot title (defaults to the portfolio name)
        :param figsize: Figure size in inches
        :param save: File path to save the plot to. The plot is not shown on screen if given

        **Examples**

        >>> pp.display_with_drawdown()
        '''
        drawdown = {"label": "DRAWDOWN %", "lines": {"": self._align(100*self.drawdown())}, "bars": None, "levels": [0], "limits": None}
        return self._draw(title=title, figsize=figsize, save=save, panels=self.panels + [drawdown])

    def report(self, title: Optional[str] = None, save: Optional[Union[Path, str]] = None):
        '''
        Plots a one page report with the main risk and return measures, value history, drawdown, monthly returns, and weights.

        :param title: Optional plot title (defaults to the portfolio name)
        :param save: File path to save the plot to. The plot is not shown on screen if given

        **Examples**

        >>> pp.report(save='report.png')
        '''
        from loubach.timeseries.report import build
        return build(self, title=title or self.label, save=save)


def _last(data: pd.Series) -> float:
    known = data.dropna()
    return float(known.iloc[-1]) if len(known) else float("nan")

def _draw_candles(ax, style: st.Style, x: np.ndarray, quotes: pd.DataFrame) -> None:
    up = (quotes["Close"] >= quotes["Open"]).to_numpy()
    tallest = (quotes["High"].max() - quotes["Low"].min())
    for side, color in ((up, style.up), (~up, style.down)):
        day = quotes[side]
        bottom = day[["Open", "Close"]].min(axis=1)
        height = (day["Open"] - day["Close"]).abs().clip(lower=0.002*tallest)
        ax.vlines(x[side], day["Low"], day["High"], color=color, linewidth=1, zorder=4)
        ax.bar(x[side], height, bottom=bottom, width=0.68, color=color, linewidth=0, zorder=5)
