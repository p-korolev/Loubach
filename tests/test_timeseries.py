import pandas as pd
import pytest

import loubach as lb
from loubach.error import *
from loubach.timeseries import style as st

TECHS = ["sma:20", "ema", "wma", "vwap:20", "bollinger", "keltner", "donchian", "volume", "rsi", "stochastic", "macd", "adx", "atr",
         "cci", "williams", "momentum", "obv"]

@pytest.fixture
def book():
    return lb.Portfolio(lb.Holding(lb.Equity("AAPL"), 10, "2024-01-02"), lb.Holding(lb.Equity("KO"), 5, "2024-06-03"), name="Book")

@pytest.mark.parametrize("tech", TECHS)
def test_every_technical_draws(tech, tmp_path):
    plot = lb.SinglePricePlot(lb.Equity("AAPL"), period="1y", techs=[tech])
    plot.display(save=tmp_path/"line.png")
    plot.candles(save=tmp_path/"candles.png")
    assert (tmp_path/"line.png").stat().st_size > 0 and (tmp_path/"candles.png").stat().st_size > 0
    assert len(plot.interactive(candles=True).data) > 1

@pytest.mark.parametrize("colors", ["terminal", "green", "amber", "blue", "mono", ["#ff6b6b", "#4ecdc4"]])
@pytest.mark.parametrize("dark", [True, False])
def test_color_families(colors, dark, tmp_path):
    lb.SinglePricePlot(lb.Equity("AAPL"), period="1y", techs=["sma", "ema"], colors=colors, dark=dark).display(save=tmp_path/"a.png")

def test_unknown_names():
    with pytest.raises(UnsupportedTechnicalError):
        lb.SinglePricePlot(lb.Equity("AAPL"), period="1y", techs=["magic"])
    with pytest.raises(ColorFamilyError):
        lb.TimeSeriesPlot(pd.Series([1.0, 2.0]), colors="rainbow")

def test_overlay_from_another_source_lines_up(closing):
    plot = lb.TimeSeriesPlot(closing)
    plot.include(closing.tz_localize(None).iloc[10:], label="same")
    overlay = plot.included[0][0]
    assert overlay.iloc[:10].isna().all() and (overlay.iloc[10:] == closing.iloc[10:]).all()

def test_portfolio_plots(book, tmp_path):
    plot = lb.PortfolioPlot(book, techs=["sma"], show_holdings=True)
    plot.display(save=tmp_path/"a.png")
    plot.display_with_drawdown(save=tmp_path/"b.png")
    plot.report(save=tmp_path/"c.png")
    assert plot.drawdown().min() == pytest.approx(book.max_drawdown())

def test_analysis_plots(closing, tmp_path):
    prices = lb.load_prices("AAPL", "KO", "SPY", period="1y")
    lb.ComparePlot(prices).display(save=tmp_path/"a.png")
    lb.ComparePlot(prices).interactive()
    lb.PairPlot(prices["AAPL"], prices["KO"], lookback="3mo").display(save=tmp_path/"b.png")
    lb.CorrelationPlot(prices).display(save=tmp_path/"c.png")
    lb.FrontierPlot(lb.Optimizer(prices)).display(save=tmp_path/"d.png")
    lb.BacktestPlot(lb.Backtest(closing, lb.strategy.macd_cross(closing))).display(save=tmp_path/"e.png")
    lb.SimulationPlot(lb.Simulation(closing.pct_change(), seed=1)).display(save=tmp_path/"f.png")
    assert len(list(tmp_path.iterdir())) == 6

def test_numbers_and_font():
    assert [st.short_number(n) for n in (12345, 2.5e6, 350, 0)] == ["12.35K", "2.5M", "350", "0"]
    names = {f.name for f in st.font_manager.fontManager.ttflist}
    assert "Roboto Mono" in names

def test_date_labels_never_repeat():
    minutes = pd.DatetimeIndex([d + pd.Timedelta(minutes=15*i) for d in pd.bdate_range("2024-01-01", periods=5) for i in range(26)])
    for index in (minutes, minutes[:26], pd.bdate_range("2024-01-01", periods=40), pd.bdate_range("2024-01-01", periods=200)):
        labels = st.date_ticks(index)[1]
        assert len(labels) > 1 and len(labels) == len(set(labels))
