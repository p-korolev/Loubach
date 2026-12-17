# Changelog

## 2.0.0

### Added
* Short imports: `import loubach as lb`, then `lb.Equity("AAPL")`
* Technicals: weighted moving average, Bollinger Bands, Keltner and Donchian channels, VWAP, stochastic, ATR, ADX, CCI, Williams %R, momentum, and on balance volume
* New plot design with Roboto Mono, color families, white background, and interactive plots
* `ComparePlot`, `PairPlot`, `CorrelationPlot`, `BacktestPlot`, `FrontierPlot`, `SimulationPlot`, and `PortfolioPlot.report()`
* `Backtest`, `Optimizer`, `Simulation`, and ready to use strategies
* `loubach.math.risk` and `loubach.math.pairs`
* Divergence between two stocks, with its max, min, and average over a lookback
* `Crypto`, `Currency`, `Future`, and `MutualFund` instruments
* `load_prices()` to load several tickers at once

### Fixed
* Buying a new holding no longer counts as a gain in portfolio returns, volatility, and Sharpe ratio
* Loading an `Equity` by company name
* `ETF` and `Index` price history, and their current price
* Loading prices with a start date and no end date
* Printing an `Equity` or `Holding`
* Plots failing to import on a new install
* `Interval.WEEK`, which Yahoo Finance did not accept
* `fill()` with back-filling, and repeated dates in `bullish()`
* RSI is drawn in its own panel instead of on top of the price

### Changed
* `stats.variance()` and `stats.standard_deviation()` now return the sample versions, as their descriptions say
* `Holding.currency` is a value, not a function
* `candles()` takes `colors` from the plot instead of an mplfinance `style`
* `Portfolio` raises `DuplicateHoldingError` if it is created with the same ticker twice
* `mplfinance` and `seaborn` are no longer needed

## 1.0

* First release with portfolios and holdings
