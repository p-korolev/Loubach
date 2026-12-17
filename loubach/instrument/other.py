from loubach.instrument.etf import ETF
from loubach.instrument.index import Index
from loubach.instrument.instrument import Instrument
from loubach.types.priceable import Priceable

class Crypto(Instrument):
    '''
    Cryptocurrency priced in another currency.

    :param tick: Ticker symbol

    **Examples**

    >>> BTC = Crypto(tick='BTC-USD')
    >>> BTC.price(period='1mo')
    '''

    INSTRUMENT_TYPE = Priceable.CRYPTO

class Currency(Instrument):
    '''
    Exchange rate between two currencies.

    :param tick: Ticker symbol

    **Examples**

    >>> EURUSD = Currency(tick='EURUSD=X')
    >>> EURUSD.price(period='1mo')
    '''

    INSTRUMENT_TYPE = Priceable.CURRENCY

class Future(Instrument):
    '''
    Futures contract.

    :param tick: Ticker symbol

    **Examples**

    >>> GOLD = Future(tick='GC=F')
    >>> GOLD.price(period='1mo')
    '''

    INSTRUMENT_TYPE = Priceable.FUTURE

class MutualFund(Instrument):
    '''
    Mutual fund.

    :param tick: Ticker symbol

    **Examples**

    >>> VFIAX = MutualFund(tick='VFIAX')
    >>> VFIAX.price(period='1mo')
    '''

    INSTRUMENT_TYPE = Priceable.MUTUAL_FUND
