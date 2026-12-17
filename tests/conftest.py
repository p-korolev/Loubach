import matplotlib
import numpy as np
import pandas as pd
import pytest
import yfinance as yf

matplotlib.use("Agg")

KINDS = {"AAPL": "EQUITY", "KO": "EQUITY", "SPY": "ETF", "^GSPC": "INDEX", "BTC-USD": "CRYPTOCURRENCY",
         "EURUSD=X": "CURRENCY", "GC=F": "FUTURE", "VFIAX": "MUTUALFUND", "SAP.DE": "EQUITY"}

def make_quotes(seed=1, n=300, start="2024-01-01", tz="America/New_York"):
    rng = np.random.default_rng(seed)
    index = pd.bdate_range(start, periods=n, tz=tz, name="Date")
    close = 100*np.cumprod(1 + rng.normal(0.0005, 0.015, n))
    opened = close*(1 + rng.normal(0, 0.005, n))
    high = np.maximum(opened, close)*(1 + rng.uniform(0, 0.01, n))
    low = np.minimum(opened, close)*(1 - rng.uniform(0, 0.01, n))
    return pd.DataFrame({"Open": opened, "High": high, "Low": low, "Close": close, "Volume": rng.integers(1e6, 5e6, n),
                         "Dividends": 0.0, "Stock Splits": 0.0}, index=index)

class FakeTicker:
    '''Stands in for Yahoo Finance so tests run without internet.'''
    def __init__(self, tick):
        self.tick = tick.upper()
        kind = KINDS.get(self.tick)
        self.info = {} if kind is None else {"symbol": self.tick, "quoteType": kind, "regularMarketPrice": 150.0,
                                             "currency": "EUR" if self.tick.endswith(".DE") else "USD", "sector": "Technology" if kind == "EQUITY" else None}

    def history(self, start=None, end=None, period=None, interval="1d"):
        if self.tick not in KINDS:
            return pd.DataFrame()
        tz = "Europe/Berlin" if self.tick.endswith(".DE") else "America/New_York"
        quotes = make_quotes(seed=list(KINDS).index(self.tick), tz=tz)
        if self.tick == "SPY":
            quotes["Capital Gains"] = 0.0
        if start is not None:
            quotes = quotes[quotes.index >= pd.Timestamp(start).tz_localize(tz)]
        if end is not None:
            quotes = quotes[quotes.index < pd.Timestamp(end).tz_localize(tz)]
        return quotes

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(yf, "Ticker", FakeTicker)
    yield
    matplotlib.pyplot.close("all")

@pytest.fixture
def quotes():
    return make_quotes()[["Open", "High", "Low", "Close", "Volume"]]

@pytest.fixture
def closing(quotes):
    return quotes["Close"]
