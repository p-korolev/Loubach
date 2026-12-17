'''
Module to load priceable instruments and fetch their prices.

Includes Equity, ETF, Index, Crypto, Currency, Future, and MutualFund.
'''

from loubach.instrument.instrument import Instrument
from loubach.instrument.equity import Equity
from loubach.instrument.etf import ETF
from loubach.instrument.index import Index
from loubach.instrument.other import Crypto, Currency, Future, MutualFund
