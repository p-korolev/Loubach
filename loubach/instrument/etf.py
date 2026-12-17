from loubach.instrument.instrument import Instrument
from loubach.types.priceable import Priceable

class ETF(Instrument):
    '''
    Exchange traded fund.

    :param tick: Ticker symbol

    **Examples**

    >>> SPY = ETF(tick='SPY')
    >>> SPY.price(period='1mo')
    '''

    INSTRUMENT_TYPE = Priceable.ETF
