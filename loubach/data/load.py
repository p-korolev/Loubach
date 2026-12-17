import yfinance as yf
import pandas as pd

from pathlib import Path
from typing import Union, Optional
from datetime import datetime

from loubach.error import *
from loubach.types.priceable import Priceable
from loubach.types.time import Period, Interval

_INTRADAY = {
    Interval.MINUTE,
    Interval.TWO_MINUTE,
    Interval.FIVE_MINUTE,
    Interval.FIFTEEN_MINUTE,
    Interval.THIRTY_MINUTE,
    Interval.HOUR,
}

class Load:
    def __init__(self,
                 tick: str,
                 instrument_type: Union[Priceable, str],
                 start: Optional[Union[datetime, str]] = None,
                 end: Optional[Union[datetime, str]] = None,
                 period: Optional[Union[Period, str]] = None,
                 interval: Union[Interval, str] = Interval.DAY):
        '''
        Loads data using yahoo finance api based on given start-end times or period. Quotes can be broken down by given interval.

        :param tick: Ticker symbol as string for priceable asset
        :param instrument_type: Priceable type (i.e.: Equity)
        :param start: History lookback start time as datetime or string 'YYYY-MM-DD'
        :param end: History lookback end time as datetime or string 'YYYY-MM-DD'
        :param period: Period for data lookback
        :param interval: Interval to split quotes by during lookback period

        **Examples**

        >>> from loubach.types.priceable import Priceable
        >>> from loubach.types.time import Period, Interval
        >>> load = Load(tick='aapl', instrument_type=Priceable.EQUITY, period=Period.MONTH, interval=Interval.DAY)
        >>> # alternatively, using start, end parameters:
        >>> alt_load = Load(tick='aapl', instrument_type=Priceable.EQUITY, start='2025-01-01', end='2025-09-10', interval=Interval.HOUR)
        '''
        # type param check
        try:
            self.priceable_type = Priceable(instrument_type)
        except ValueError:
            raise NonPriceableType

        # lookback param checks
        if period!=None and (start!=None or end!=None):
            raise DatesAndPeriodEntered
        if period==None and start==None:
            raise NoDatesOrPeriodEntered
        if period!=None:
            try:
                period = Period(period)
            except ValueError:
                raise PeriodError

        # interval param check
        try:
            interval = Interval(interval)
        except ValueError:
            raise IntervalError

        # try load
        if period!=None:
            core = yf.Ticker(tick).history(period=str(period), interval=str(interval))
        else:
            core = yf.Ticker(tick).history(start=start, end=end, interval=str(interval))
        if core.empty:
            raise YFLoadError(f"No quotes found for {tick} over the given dates.")

        self.core = core[["Open", "High", "Low", "Close", "Volume"]]
        self.lookback = period
        self.q_interval = interval

    def download_csv(self, save_folder: Union[Path, str], file_name: str) -> None:
        '''
        Saves loaded core data frame as a csv to specified folder under specified file name.

        :param save_folder: Folder path
        :param file_name: Name to save file as
        '''
        folder = save_folder
        if ".csv" not in file_name:
            file_name += ".csv"
        if isinstance(save_folder, str):
            try:
                folder = Path(save_folder)
            except Exception:
                raise Exception("Could not convert string path into type Path.")
        if not folder.exists():
            raise Exception("Folder path does not exist.")
        final = folder/file_name
        self.core.to_csv(final)

    def get_core(self) -> pd.DataFrame:
        return self.core

def load_prices(*ticks: str,
                start: Optional[Union[datetime, str]] = None,
                end: Optional[Union[datetime, str]] = None,
                period: Optional[Union[Period, str]] = None,
                interval: Union[Interval, str] = Interval.DAY) -> pd.DataFrame:
    '''
    Returns a data frame of closing prices with one column per ticker. Only keeps dates where every ticker has a price.

    :param ticks: Ticker symbols as strings
    :param start: History lookback start time as datetime or string 'YYYY-MM-DD'
    :param end: History lookback end time as datetime or string 'YYYY-MM-DD'
    :param period: Period for data lookback
    :param interval: Interval to split quotes by during lookback period

    **Usage**

    Getting prices for a pair of stocks, or for a group of stocks to build a portfolio from.

    **Examples**

    >>> load_prices('KO', 'PEP', period='1y')
    '''
    closes = {}
    for t in ticks:
        core = Load(tick=t, instrument_type=Priceable.EQUITY, start=start, end=end, period=period, interval=interval).get_core()
        closes[t] = match_dates(core["Close"], interval=interval)
    return pd.DataFrame(closes).dropna()

def match_dates(series: pd.Series, interval: Union[Interval, str] = Interval.DAY) -> pd.Series:
    # exchanges report in their own time zone, so daily quotes only line up by calendar date
    series = series.copy()
    if series.index.tz is None:
        return series
    if Interval(interval) in _INTRADAY:
        series.index = series.index.tz_convert("America/New_York")
    else:
        series.index = series.index.tz_localize(None).normalize()
    return series
