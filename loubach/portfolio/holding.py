import pandas as pd

from datetime import datetime
from typing import Union, Optional
from numbers import Real

from loubach.error import *
from loubach.data.load import match_dates
from loubach.instrument.instrument import Instrument
from loubach.types.priceable import Priceable
from loubach.types.qtime import QuoteTiming
from loubach.types.time import Interval

class Holding:
    '''
    Capture a holding of a particular priceable instrument.
    '''
    def __init__(self, instrument: Instrument, quantity: Real, purchase_date: Optional[Union[datetime, str]] = 'current'):
        '''
        Initialize a holding of a priceable instrument.

        :param instrument: Instrument object for the priceable to hold
        :param quantity: number of shares of instrument to hold
        :param purchase_date: Optional date of instrument purchase

        **Examples**

        >>> from loubach.instrument.equity import Equity
        >>> CVX = Equity(tick='CVX')
        >>> hold_cvx = Holding(instrument = CVX, quantity = 100, purchase_date = '2025-09-19')
        >>> print(hold_cvx)
        100 CVX at 156.13 USD, purchased 2025-09-19
        '''
        self.instrument = instrument
        self.quantity = quantity
        self.currency = instrument.currency()
        self.tick = instrument.tick
        if purchase_date == "current":
            self.purchase_date = datetime.now()
            self.price = instrument.current_price()
        else:
            self.purchase_date = purchase_date
            self.price = instrument.get_price_at(time = purchase_date)

    def value_at_purchase(self) -> Real:
        '''
        Returns the value of the holding on the day it was purchased.
        '''
        return self.quantity*self.price

    def current_value(self) -> Real:
        '''
        Returns the value of the holding at the most recent price available.
        '''
        return self.quantity*(self.instrument.current_price())

    def profit(self) -> Real:
        '''
        Returns the value gained or lost since purchase.
        '''
        return self.current_value() - self.value_at_purchase()

    def get_instrument_ticker(self) -> str:
        return self.tick

    def get_type(self) -> Priceable:
        return self.instrument.priceable_type

    def value_history(self, interval: Optional[Union[Interval, str]] = Interval.DAY) -> pd.Series:
        '''
        Returns the value of the holding since its purchase date as a series.

        :param interval: Interval to slice the value history by
        '''
        start = pd.to_datetime(self.purchase_date).normalize()
        try:
            prices = self.instrument.price(qtime_pref=QuoteTiming.CLOSE, start=start, interval=interval)
        except YFLoadError:
            raise YFLoadError(f"{self.tick} has no price history since its purchase date. Pass an earlier purchase_date to look back.")
        return (match_dates(prices, interval=interval)*self.quantity).rename(self.tick)

    def __repr__(self) -> str:
        return f"Holding(tick={self.tick!r}, quantity={self.quantity}, price={self.price:.2f})"

    def __str__(self) -> str:
        return f"{self.quantity} {self.tick} at {self.price:.2f} {self.currency}, purchased {pd.to_datetime(self.purchase_date):%Y-%m-%d}"
