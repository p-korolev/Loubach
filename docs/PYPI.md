# Loubach

Loubach is an open-source Python library aimed to ease quantitative market analysis. Fetch, plot, and analyze prices, portfolios, and trading strategies in a few lines of code.

![Price with moving averages, RSI, and stochastics](https://raw.githubusercontent.com/p-korolev/Loubach/main/docs/images/technicals.png)

## Installation

```bash
pip install loubach
```

## Plot a stock with technicals

```python
import loubach as lb

AAPL = lb.Equity("AAPL")
lb.SinglePricePlot(AAPL, period="1y", techs=["sma:20", "sma:50", "rsi", "stochastic"]).display()
lb.SinglePricePlot(AAPL, period="6mo", techs=["bollinger", "macd"]).candles()
```

![Candles with Bollinger Bands, volume, and MACD](https://raw.githubusercontent.com/p-korolev/Loubach/main/docs/images/candles.png)

Choose from `sma`, `ema`, `wma`, `vwap`, `bollinger`, `keltner`, `donchian`, `rsi`, `stochastic`, `macd`, `adx`, `atr`, `cci`, `williams`, `momentum`, `obv`, and `volume`.

Pick a color family with `colors="green"`, `"amber"`, `"blue"`, or `"mono"`, pass your own list of colors, or use a white background with `dark=False`.

## Get the numbers

```python
from loubach.math import technicals

quotes = AAPL.history(period="6mo")
technicals.stochastic(quotes)
technicals.rsi(quotes["Close"], period=14)
```

## Analyze a portfolio

```python
book = lb.Portfolio(
    lb.Holding(AAPL, quantity=20, purchase_date="2024-01-02"),
    lb.Holding(lb.Equity("XOM"), quantity=30, purchase_date="2024-06-03"),
    name="Core Book")

book.sharpe_ratio(risk_free_rate=0.04)
book.max_drawdown()
lb.PortfolioPlot(book).report()
```

![Portfolio report](https://raw.githubusercontent.com/p-korolev/Loubach/main/docs/images/report.png)

## Test a strategy

```python
closing = lb.ETF("SPY").price(period="5y")
signal = lb.strategy.moving_average_cross(closing, fast=20, slow=100)

bt = lb.Backtest(closing, signal, fee=0.0005)
bt.summary()
lb.BacktestPlot(bt).display()
```

## Also included

* **Pairs:** correlation, hedge ratio, and spread between two stocks
* **Weights:** how to split money between stocks for the highest Sharpe ratio or lowest volatility
* **Simulations:** a range of possible futures based on past returns
* **Interactive plots:** zoom and hover with `interactive()`

More examples are in the [quickstart notebook](https://github.com/p-korolev/Loubach/blob/main/examples/quickstart.ipynb).

Loubach is made for research and learning. It is not financial advice.
