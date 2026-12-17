import pandas as pd
import yfinance as yf

from typing import Union, Optional
from numbers import Real
from datetime import datetime

from loubach.error import *
from loubach.types.priceable import Priceable
from loubach.types.time import Period, Interval
from loubach.types.qtime import QuoteTiming 
from loubach.data.load import Load

class Instrument:
    '''
    Base instrument object. Inherited by Equity, ETF, Index, Future, and other objects for priceables.
    '''

    INSTRUMENT_TYPE = None

    def __init__(self, tick: Optional[str]):
        '''
        Initialize instrument object by loading tradable ticker. 
        
        The constructor will attempt to make a connection to Yahoo Finance's endpoints. If the ticker is not loadable through 
        Yahoo Finance, raise TickerUnavailable message. 
        
        Otherwise, check that the ticker is actually priceable, if not, raise TickerNotPriceableError.

        :param tick: Ticker symbol of a priceable instrument
        '''
        self.connection = yf.Ticker(tick)
        info = self.connection.info
        if not info or not info.get("symbol"):
            raise TickerUnavailable(tick=tick)

        quote_type = str(info.get("quoteType")).lower()
        if quote_type == "mutualfund":
            quote_type = "mutual_fund"
        try:
            self.priceable_type = Priceable(quote_type)
        except ValueError:
            raise TickerNotPriceableError
        if self.INSTRUMENT_TYPE!=None and self.priceable_type != self.INSTRUMENT_TYPE:
            raise InstrumentTypeError(desired=self.INSTRUMENT_TYPE, given=self.priceable_type)

        self.tick = tick.upper()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(tick={self.tick!r})"

    def history(self,
                start: Optional[Union[datetime, str]] = None,
                end: Optional[Union[datetime, str]] = None,
                period: Optional[Union[Period, str]] = None, 
                interval: Optional[Union[Interval, str]] = Interval.DAY
                ) -> pd.DataFrame:
        '''
        Fetches quote history using either start->end or period as lookback periods. Breaks quotes down by interval if specified.

        :param start: Start date for history lookback
        :param end: End date for history lookback
        :param period: Alternative to start-end dates usage. Must be a valid period (check loubach.types.time.Period.all())
        :param interval: Time in between quotes during lookback period (Interval.DAY by default)

        **Examples**

        >>> from loubach.types.time import Period, Interval
        >>> ins = Instrument(tick='aapl')
        >>> ins.history(period=Period.YEAR)
                                            Open        High         Low       Close    Volume
            Date
            2024-09-10 00:00:00-04:00  217.905858  220.453996  215.726000  219.090347  51591000
            2024-09-11 00:00:00-04:00  220.434102  222.056541  216.880633  221.628540  44587100
            2024-09-12 00:00:00-04:00  221.469284  222.514423  218.801706  221.738037  37455600
            2024-09-13 00:00:00-04:00  222.544268  223.002128  220.882006  221.469269  36766600
            2024-09-16 00:00:00-04:00  215.536884  216.213742  212.929026  215.317917  59357400
            ...
            2025-09-04 00:00:00-04:00  238.449997  239.899994  236.740005  239.779999  47549400
            2025-09-05 00:00:00-04:00  240.000000  241.320007  238.490005  239.690002  54870400
            2025-09-08 00:00:00-04:00  239.300003  240.149994  236.339996  237.880005  48999500
            2025-09-09 00:00:00-04:00  237.000000  238.779999  233.360001  234.350006  66153200
            2025-09-10 00:00:00-04:00  232.024994  232.339996  226.240097  226.824997  58031757
        '''
        return Load(tick=self.tick, instrument_type=self.priceable_type, start=start, end=end, period=period, interval=interval).get_core()

    def price(self,
              qtime_pref: Optional[Union[QuoteTiming, str]] = QuoteTiming.CLOSE,
              start: Optional[Union[datetime, str]] = None,
              end: Optional[Union[datetime, str]] = None,
              period: Optional[Union[Period, str]] = None, 
              interval: Optional[Union[Interval, str]] = Interval.DAY
              ) -> pd.Series:
        '''
        Pulls a series of prices by lookback date and interval. Uses qtime_pref to decide which of the Open, High, Low, or Close prices to use.

        :param qtime_pref: Open, High, Low, Close      
        :param start: Start date for history lookback
        :param end: End date for history lookback
        :param period: Alternative to start-end dates usage. Must be a valid period (check loubach.types.time.Period.all())
        :param interval: Time in between quotes during lookback period (Interval.DAY by default)
        '''
        return self.history(start=start, end=end, period=period, interval=interval)[str(qtime_pref)]

    def volume(self,
               start: Optional[Union[datetime, str]] = None,
               end: Optional[Union[datetime, str]] = None,
               period: Optional[Union[Period, str]] = None, 
               interval: Optional[Union[Interval, str]] = Interval.DAY
               ) -> pd.Series:
        '''
        Pulls a series of volume during given interval over the lookback period.

        :param start: Start date for history lookback
        :param end: End date for history lookback
        :param period: Alternative to start-end dates usage. Must be a valid period (check loubach.types.time.Period.all())
        :param interval: Time in between quotes during lookback period (Interval.DAY by default)
        '''
        return self.history(start=start, end=end, period=period, interval=interval)["Volume"]
    
    def current_price(self) -> Real:
        '''
        Returns the most recent price available.
        '''
        info = self.connection.info
        return info.get("currentPrice") or info.get("regularMarketPrice")

    def get_price_at(self,
                     time: Union[datetime, str],
                     ohlc_type: Union[QuoteTiming, str] = QuoteTiming.CLOSE,
                     interval: Optional[Union[Interval, str]] = None
                     ) -> float:
        '''
        Returns the price at a given date or time. If the market was closed, use the next available price.

        :param time: Date or time as datetime or string 'YYYY-MM-DD'
        :param ohlc_type: Open, High, Low, Close
        :param interval: Interval.DAY by default if only a date is given, otherwise Interval.MINUTE

        **Examples**

        >>> Instrument(tick='AAPL').get_price_at('2025-06-02')
        200.5774383544922
        '''
        ts = pd.to_datetime(time)
        if interval is None:
            interval = Interval.DAY if ts == ts.normalize() else Interval.MINUTE

        df = self.history(start=ts - pd.Timedelta(days=3), end=ts + pd.Timedelta(days=4), interval=interval)
        if ts.tzinfo is None:
            ts = ts.tz_localize(df.index.tz)

        later = df[df.index >= ts]
        quote = df.iloc[-1] if later.empty else later.iloc[0]
        return float(quote[str(ohlc_type)])

    def currency(self) -> str:
        '''
        Returns the currency the instrument is priced in.
        '''
        return self.connection.info.get("currency")

    def sector(self) -> str:
        '''
        Returns the instrument's sector as reported by Yahoo Finance. Returns "Unknown" if unavailable.
        '''
        return self.connection.info.get("sector") or "Unknown"
