# Loubach

Loubach is an open-source Python toolkit aimed to ease quantitative market analysis. Load prices, plot technicals, track portfolios, and test strategies in a few lines of code.

```bash
pip install loubach
```

# Example Usage

Find the best way to split $10,000 using prices from 2019 to 2023, then test that portfolio on the years after.

```python
import loubach as lb

# find the split with the best return for its risk, using prices before 2024
ticks = ["AAPL", "MSFT", "XOM", "JNJ", "KO", "GLD"]
prices = lb.load_prices(*ticks, start="2019-01-01", end="2024-01-01")
split = lb.Optimizer(prices).max_sharpe()

# buy that split at the start of 2024
start = "2024-01-02"
book = lb.Portfolio(name="Best Split")
for tick, share in split.items():
    if share > 0:
        stock = lb.Instrument(tick)
        shares = 10000*share/stock.get_price_at(start)
        book.add_holding(lb.Holding(stock, quantity=shares, purchase_date=start))

# compare it to the market, and simulate the year ahead
beta = book.beta(market=lb.ETF("SPY"))
future = lb.Simulation(book.returns(), start_value=book.current_value()).summary()

# see how it did
lb.PortfolioPlot(book).report()
```

![Report of the tested portfolio, with its value, drawdown, monthly returns, and weights](docs/images/portfolio_test.png)
