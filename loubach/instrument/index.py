from loubach.instrument.instrument import Instrument
from loubach.types.priceable import Priceable

class Index(Instrument):
    '''
    Market index.

    :param tick: Ticker symbol

    **Examples**

    >>> SPX = Index(tick='^GSPC')
    >>> SPX.price(period='1mo')
    '''

    INSTRUMENT_TYPE = Priceable.INDEX
