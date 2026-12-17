import yfinance as yf

from typing import Union, Optional, List

from loubach.error import *
from loubach.instrument.instrument import Instrument
from loubach.types.priceable import Priceable

class Equity(Instrument):

    INSTRUMENT_TYPE = Priceable.EQUITY

    def __init__(self, tick: Optional[str] = None, company_name: Optional[str] = None) -> None:
        '''
        Initialize stock object by entering either the company's publicly traded stock ticker symbol, or name of company.

        :param tick: Ticker symbol
        :param company_name: Name of the company (enter only if ticker is left None)

        **Examples**

        >>> # Load AAPL by ticker
        >>> AAPL = Equity(tick="AAPL")
        >>> # Load AAPL by company name
        >>> AAPL = Equity(company_name="Apple")
        '''
        # parameter checks
        if company_name!=None and tick!=None:
            raise TickCompanyParameterOverload
        if company_name==None and tick==None:
            raise ValueError("Must enter a ticker or a company name.")

        if company_name!=None:
            tick = search_tick(company_name)
            if tick==None:
                raise TickSearchError

        super().__init__(tick=tick)

# helper query to search yahoo finance for tick given company name
def search_tick(*company: str) -> Union[List, str, None]:
    '''
    Return tick symbol(s) of inputted company name(s). Returns None for a name that has no match.

    :param company: Name of public company as string

    **Examples**

    >>> search_tick("Apple")
    "AAPL"

    >>> search_tick("Apple", "Tesla")
    ["AAPL", "TSLA"]
    '''
    ticks = []
    for c in company:
        quotes = yf.Search(c).quotes
        matches = [q.get("symbol") for q in quotes if q.get("quoteType")=="EQUITY"]
        ticks.append(matches[0] if matches else None)
    if len(ticks)==1:
        return ticks[0]
    return ticks
