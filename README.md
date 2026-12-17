# Loubach

[![PyPI](https://img.shields.io/pypi/v/loubach?color=00a888&labelColor=0d1117)](https://pypi.org/project/loubach/)
[![Python](https://img.shields.io/pypi/pyversions/loubach?color=00a888&labelColor=0d1117)](https://pypi.org/project/loubach/)
[![License](https://img.shields.io/badge/license-MIT-00a888?labelColor=0d1117)](LICENSE)

Loubach is an open-source Python library aimed to ease quantitative market analysis. Users can reduce 100+ lines of code used to fetch, clean, plot, and analyze financial data to a few lines using loubach.

![Price with moving averages, RSI, and stochastics](docs/images/technicals.png)

```python
import loubach as lb

AAPL = lb.Equity("AAPL")
lb.SinglePricePlot(AAPL, period="1y", techs=["sma:20", "sma:50", "rsi", "stochastic"]).display()
```

# Installation

```bash
pip install loubach
```

# Contents

- [Loading prices](#loading-prices)
- [Technicals](#technicals)
- [Colors](#colors)
- [Interactive plots](#interactive-plots)
- [Comparing stocks](#comparing-stocks)
- [Portfolios](#portfolios)
- [Backtesting](#backtesting)
- [Splitting money between stocks](#splitting-money-between-stocks)
- [Simulating the future](#simulating-the-future)
- [Modules](#modules)

# Loading prices

Load an instrument by its ticker, or by company name. Prices come from Yahoo Finance and are adjusted for splits and dividends.

```python
import loubach as lb

AAPL = lb.Equity("AAPL")
TSLA = lb.Equity(company_name="Tesla")

AAPL.price(period="6mo")                             # closing prices as a pd.Series
AAPL.history(start="2025-01-01", end="2025-06-30")   # open, high, low, close, volume
AAPL.get_price_at("2025-06-02")                      # price on a date
AAPL.current_price()
```

The same works for `lb.ETF("SPY")`, `lb.Index("^GSPC")`, `lb.Crypto("BTC-USD")`, `lb.Currency("EURUSD=X")`, `lb.Future("GC=F")`, and `lb.MutualFund("VFIAX")`.

# Technicals

Pass the names of the technicals to include. Add a number to change the lookback, like `"sma:50"`.

### Candles, Bollinger Bands, and MACD

![Candles with Bollinger Bands, volume, and MACD](docs/images/candles.png)

```python
lb.SinglePricePlot(AAPL, period="6mo", techs=["bollinger", "macd"]).candles()
```

### Keltner channels, VWAP, ADX, and ATR

![Keltner channels with VWAP, ADX, and ATR](docs/images/channels.png)

```python
lb.SinglePricePlot(lb.ETF("SPY"), period="1y", techs=["keltner", "vwap:20", "adx", "atr"]).display()
```

### All technicals

| Name | Technical | Drawn |
|---|---|---|
| `sma` `ema` `wma` | Simple, exponential, and weighted moving average | on the price |
| `vwap` | Volume weighted average price | on the price |
| `bollinger` `keltner` `donchian` | Bollinger Bands, Keltner and Donchian channels | on the price |
| `rsi` | Relative strength index | below |
| `stochastic` | Stochastic oscillator | below |
| `macd` | Moving average convergence divergence | below |
| `adx` | Average directional index | below |
| `atr` | Average true range | below |
| `cci` | Commodity channel index | below |
| `williams` | Williams %R | below |
| `momentum` | Percent change over the lookback | below |
| `obv` `volume` | On balance volume, volume | below |

Every technical is also a function, so you can use the numbers on their own.

```python
from loubach.math import technicals

quotes = AAPL.history(period="6mo")

technicals.stochastic(quotes)                  # columns: k, d
technicals.bollinger_bands(quotes["Close"])    # columns: middle, upper, lower
technicals.rsi(quotes["Close"], period=14)
```

You can also add your own series to a plot.

```python
plot = lb.SinglePricePlot(AAPL, period="1y")
plot.include(technicals.ema(plot.core_data, lookback=30), label="MY EMA")
plot.include_panel("RETURNS %", bars=100*plot.core_data.pct_change())
plot.display(title="Apple", save="apple.png")
```

# Colors

Every plot takes a color family with `colors`, and a white background with `dark=False`. The default family is `"terminal"`.

| `colors="green"` | `colors="amber"` |
|---|---|
| ![Green](docs/images/colors_green.png) | ![Amber](docs/images/colors_amber.png) |
| **`colors="blue"`** | **`colors="mono"`** |
| ![Blue](docs/images/colors_blue.png) | ![Mono](docs/images/colors_mono.png) |

```python
lb.SinglePricePlot(AAPL, period="6mo", techs=["sma:20", "rsi"], colors="amber").display()
lb.SinglePricePlot(AAPL, period="6mo", techs=["bollinger", "stochastic"], dark=False).candles()

# or pick your own colors
lb.SinglePricePlot(AAPL, period="6mo", techs=["sma:20"], colors=["#ff6b6b", "#4ecdc4"]).display()
```

![Candles on a white background](docs/images/light.png)

# Interactive plots

Use `interactive()` in place of `display()` to zoom in and hover over values.

```python
plot = lb.SinglePricePlot(AAPL, period="1y", techs=["bollinger", "stochastic"])
figure = plot.interactive(candles=True)

figure.show()
figure.write_html("aapl.html")
```

# Comparing stocks

![Four stocks starting at 100](docs/images/compare.png)

```python
prices = lb.load_prices("NVDA", "AAPL", "MSFT", "KO", period="1y")
lb.ComparePlot(prices).display()
```

### Pairs

See if two stocks move together, and when they drift apart.

![KO and PEP with their spread and correlation](docs/images/pair.png)

```python
pair = lb.load_prices("KO", "PEP", period="2y")
lb.PairPlot(pair["KO"], pair["PEP"]).display()

lb.pairs.correlation(pair["KO"], pair["PEP"])     # 0.61
lb.pairs.spread_zscore(pair["KO"], pair["PEP"], window=60)
```

### Correlation

<img src="docs/images/correlation.png" alt="Correlation between six tickers" width="620">

```python
group = lb.load_prices("AAPL", "MSFT", "XOM", "JNJ", "KO", "GLD", period="5y")
lb.CorrelationPlot(group).display()
```

# Portfolios

A `Portfolio` is a collection of holdings. Each `Holding` has a quantity and a purchase date.

```python
book = lb.Portfolio(
    lb.Holding(AAPL, quantity=20, purchase_date="2024-01-02"),
    lb.Holding(lb.Equity("MSFT"), quantity=8, purchase_date="2024-01-02"),
    lb.Holding(lb.Equity("XOM"), quantity=30, purchase_date="2024-06-03"),
    lb.Holding(lb.ETF("GLD"), quantity=10, purchase_date="2025-01-02"),
    name="Core Book")

book.weights()                              # {'AAPL': 0.37, 'MSFT': 0.2, 'XOM': 0.25, 'GLD': 0.19}
book.total_return()                         # 0.54
book.sharpe_ratio(risk_free_rate=0.04)      # 0.74
book.max_drawdown()                         # -0.17
book.beta(market=lb.ETF("SPY"))             # 0.67
```

Get everything on one page with `report()`.

![Portfolio report](docs/images/report.png)

```python
lb.PortfolioPlot(book).report()
```

The jumps in value are new purchases. They are not counted as gains in any of the returns.

# Backtesting

Test how a strategy would have done on past prices. A strategy is a series of 1 (hold) and 0 (cash), so it is easy to write your own.

![Moving average strategy against buying and holding](docs/images/backtest.png)

```python
closing = lb.ETF("SPY").price(period="5y")
signal = lb.strategy.moving_average_cross(closing, fast=20, slow=100)

bt = lb.Backtest(closing, signal, fee=0.0005)
bt.summary()     # total_return, buy_and_hold, sharpe_ratio, max_drawdown, trades, win_rate, ...
bt.trades()      # entry, exit, and return of each trade

lb.BacktestPlot(bt, label="SMA 20/100").display()
```

Also included: `lb.strategy.macd_cross()` and `lb.strategy.rsi_reversal()`.

# Splitting money between stocks

Find the weights that had the best return for the risk taken.

![Efficient frontier](docs/images/frontier.png)

```python
opt = lb.Optimizer(group)
opt.max_sharpe()         # {'AAPL': 0.06, 'MSFT': 0.03, 'XOM': 0.23, 'JNJ': 0.14, 'KO': 0.24, 'GLD': 0.29}
opt.min_volatility()

lb.FrontierPlot(opt).display()
```

# Simulating the future

Replay past returns in a random order to see a range of possible outcomes.

![Simulation of 1,000 paths](docs/images/simulation.png)

```python
sim = lb.Simulation(book.returns(), start_value=10000, periods=252, seed=7)
sim.summary()            # {'bad': 8932.38, 'middle': 11549.11, 'good': 14828.21, 'chance_of_loss': 0.18}

lb.SimulationPlot(sim).display()
```

# Modules

* **loubach.data:** Loads prices from Yahoo Finance, and feeds **loubach.instrument** modules
* **loubach.instrument:** Equities, ETFs, indexes, crypto, currencies, futures, and mutual funds
* **loubach.math:** Series operations, statistics, technicals, trend detection, risk measures, and pair analysis
* **loubach.portfolio:** Portfolios, holdings, strategies, backtests, weights, and simulations
* **loubach.timeseries:** Every plot shown on this page
* **loubach.types:** Valid periods, intervals, sectors, and instrument types

More examples are in [examples/quickstart.ipynb](examples/quickstart.ipynb), and changes between versions are in the [changelog](CHANGELOG.md).

# License

MIT. Plots use the [Roboto Mono](https://github.com/googlefonts/RobotoMono) font, included under the [SIL Open Font License](loubach/timeseries/fonts/OFL.txt).

Loubach is made for research and learning. It is not financial advice, and past prices do not tell you what happens next.
