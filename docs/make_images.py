# draws every image used in the readme, run from the project folder: python docs/make_images.py
from pathlib import Path

import loubach as lb

OUT = Path(__file__).parent/"images"

AAPL = lb.Equity("AAPL")

# technicals
lb.SinglePricePlot(AAPL, period="1y", techs=["sma:20", "sma:50", "rsi", "stochastic"]).display(save=OUT/"technicals.png")
lb.SinglePricePlot(AAPL, period="6mo", techs=["bollinger", "macd"]).candles(save=OUT/"candles.png")
lb.SinglePricePlot(lb.ETF("SPY"), period="1y", techs=["keltner", "vwap:20", "adx", "atr"]).display(save=OUT/"channels.png")

# comparisons
lb.ComparePlot(lb.load_prices("NVDA", "AAPL", "MSFT", "KO", period="1y")).display(save=OUT/"compare.png")
pair = lb.load_prices("KO", "PEP", period="2y")
lb.PairPlot(pair["KO"], pair["PEP"], lookback="3mo").display(save=OUT/"pair.png")
group = lb.load_prices("AAPL", "MSFT", "XOM", "JNJ", "KO", "GLD", period="5y")
lb.CorrelationPlot(group).display(save=OUT/"correlation.png")

# portfolio
book = lb.Portfolio(
    lb.Holding(AAPL, quantity=20, purchase_date="2024-01-02"),
    lb.Holding(lb.Equity("MSFT"), quantity=8, purchase_date="2024-01-02"),
    lb.Holding(lb.Equity("XOM"), quantity=30, purchase_date="2024-06-03"),
    lb.Holding(lb.ETF("GLD"), quantity=10, purchase_date="2025-01-02"),
    name="Core Book")
lb.PortfolioPlot(book).report(save=OUT/"report.png")
lb.SimulationPlot(lb.Simulation(book.returns(), start_value=10000, seed=7)).display(save=OUT/"simulation.png")
lb.FrontierPlot(lb.Optimizer(group)).display(save=OUT/"frontier.png")

# portfolio test
past = lb.load_prices("AAPL", "MSFT", "XOM", "JNJ", "KO", "GLD", start="2019-01-01", end="2024-01-01")
tested = lb.Portfolio(name="Best Split")
for tick, share in lb.Optimizer(past).max_sharpe().items():
    if share > 0:
        stock = lb.Instrument(tick)
        tested.add_holding(lb.Holding(stock, quantity=10000*share/stock.get_price_at("2024-01-02"), purchase_date="2024-01-02"))
lb.PortfolioPlot(tested).report(save=OUT/"portfolio_test.png")

# backtest
closing = lb.ETF("SPY").price(period="5y")
signal = lb.strategy.moving_average_cross(closing, fast=20, slow=100)
lb.BacktestPlot(lb.Backtest(closing, signal, fee=0.0005), label="SMA 20/100").display(save=OUT/"backtest.png")

# color families
for colors in ("green", "amber", "blue", "mono"):
    lb.SinglePricePlot(AAPL, period="6mo", techs=["sma:20", "rsi"], colors=colors).display(save=OUT/f"colors_{colors}.png", figsize=(8, 5.6))
lb.SinglePricePlot(AAPL, period="6mo", techs=["bollinger", "stochastic"], dark=False).candles(save=OUT/"light.png")
