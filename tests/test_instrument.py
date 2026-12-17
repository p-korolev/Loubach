import pytest

import loubach as lb
from loubach.error import *
from loubach.instrument import equity
from loubach.instrument.other import ETF, Index

@pytest.mark.parametrize("kind, tick", [(lb.Equity, "AAPL"), (lb.ETF, "SPY"), (lb.Index, "^GSPC"), (lb.Crypto, "BTC-USD"),
                                        (lb.Currency, "EURUSD=X"), (lb.Future, "GC=F"), (lb.MutualFund, "VFIAX")])
def test_every_instrument_loads(kind, tick):
    instrument = kind(tick)
    assert list(instrument.history(period="1y").columns) == ["Open", "High", "Low", "Close", "Volume"]
    assert instrument.current_price() == 150.0
    assert tick in repr(instrument)

def test_wrong_type_and_unknown_ticker():
    with pytest.raises(InstrumentTypeError):
        lb.Equity("SPY")
    with pytest.raises(TickerUnavailable):
        lb.Equity("NOTREAL")

def test_load_by_company_name(monkeypatch):
    class Search:
        def __init__(self, name):
            self.quotes = [{"symbol": "XAAPL=F", "quoteType": "FUTURE"}, {"symbol": "AAPL", "quoteType": "EQUITY"}] if name == "Apple" else []
    monkeypatch.setattr(equity.yf, "Search", Search)
    assert lb.Equity(company_name="Apple").tick == "AAPL"
    assert equity.search_tick("Apple", "Nothing") == ["AAPL", None]
    with pytest.raises(TickSearchError):
        lb.Equity(company_name="Nothing")
    with pytest.raises(TickCompanyParameterOverload):
        lb.Equity(tick="AAPL", company_name="Apple")

def test_lookback_checks():
    aapl = lb.Equity("AAPL")
    assert len(aapl.price(start="2024-06-03")) > 0
    with pytest.raises(PeriodError):
        aapl.price(period="9zz")
    with pytest.raises(IntervalError):
        aapl.price(period="1y", interval="9zz")
    with pytest.raises(DatesAndPeriodEntered):
        aapl.price(period="1y", start="2024-01-01")
    with pytest.raises(NoDatesOrPeriodEntered):
        aapl.price()

def test_price_on_a_weekend_uses_next_open_day():
    aapl = lb.Equity("AAPL")
    assert aapl.get_price_at("2024-06-01") == aapl.get_price_at("2024-06-03")

def test_load_prices_lines_up_exchanges():
    prices = lb.load_prices("AAPL", "SAP.DE", period="1y")
    assert list(prices.columns) == ["AAPL", "SAP.DE"]
    assert len(prices) == 300
