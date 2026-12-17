from typing import Optional

from loubach.types.time import Period, Interval
from loubach.types.priceable import Priceable

class TickerUnavailable(Exception):
    def __init__(self, tick: Optional[str] = None):
        if tick == None:
            super().__init__("Ticker does not exist or cannot be loaded at this time.")
        else:
            super().__init__(f"Ticker {tick} does not exist or cannot be loaded at this time.")

class PeriodError(Exception):
    def __init__(self):
        super().__init__(f"The chosen period is not a valid period. Choose from: {[str(p) for p in Period.all()]}")

class IntervalError(Exception):
    def __init__(self):
        super().__init__(f"The chosen interval is not a valid interval. Choose from: {[str(i) for i in Interval.all()]}")

class TickerNotPriceableError(Exception):
    def __init__(self):
        super().__init__("Ticker is not a priceable instrument.")

class NonPriceableType(Exception):
    def __init__(self):
        super().__init__("Instrument type is not priceable.")

class YFLoadError(Exception):
    def __init__(self, message: str = "Cannot currently load instrument data."):
        super().__init__(message)

class DatesAndPeriodEntered(Exception):
    def __init__(self):
        super().__init__("Must either pass a period OR start-end dates, not both!")

class NoDatesOrPeriodEntered(Exception):
    def __init__(self):
        super().__init__("Must pass either a period or a start date.")

class TickCompanyParameterOverload(Exception):
    def __init__(self):
        super().__init__("Must enter either a ticker or company name, not both.")

class TickSearchError(Exception):
    def __init__(self):
        super().__init__("Cannot match given company name with a ticker.")

class InstrumentTypeError(Exception):
    def __init__(self, desired: str, given: str):
        super().__init__(f"Expected to build an instrument of type {desired}, but given ticker/company is an instrument of type {given}")

class OperationOnSeriesError(Exception):
    def __init__(self, message: str = "Unable to perform certain operations on given series."):
        super().__init__(message)

class LookbackError(Exception):
    def __init__(self, lookback: str, supported):
        super().__init__(f"'{lookback}' is not a valid lookback. Choose from: {list(supported)}")

class SeriesNormalizationMethodError(Exception):
    def __init__(self):
        super().__init__("Cannot normalize the series with the given method. Please choose an appropriate normalization method.")

class EmptyPortfolioError(Exception):
    def __init__(self):
        super().__init__("Portfolio has no holdings. Add a Holding before calling this method.")

class DuplicateHoldingError(Exception):
    def __init__(self, tick: str):
        super().__init__(f"Portfolio already has a holding for ticker {tick}. Remove it first or update its quantity directly.")

class HoldingNotFoundError(Exception):
    def __init__(self, tick: str):
        super().__init__(f"No holding found for ticker {tick} in this portfolio.")

class UnsupportedTechnicalError(Exception):
    def __init__(self, tech: str, supported):
        super().__init__(f"'{tech}' is not a supported technical overlay. Choose from: {sorted(supported)}")

class ColorFamilyError(Exception):
    def __init__(self, colors: str, supported):
        super().__init__(f"'{colors}' is not a color family. Choose from: {sorted(supported)}, or pass a list of colors.")
