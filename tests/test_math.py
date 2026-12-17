import numpy as np
import pandas as pd
import pytest

from loubach.error import LookbackError
from loubach.math import pairs, risk, series, stats, technicals, trend

def test_fill_both_ways():
    s = pd.Series([np.nan, 2.0, np.nan, 4.0, np.nan])
    assert series.fill(s).tolist() == [3, 2, 2, 4, 4]
    assert series.fill(s, "bfill").tolist() == [2, 2, 4, 4, 3]

def test_sample_statistics():
    assert stats.variance([1, 2, 3]) == 1
    assert stats.standard_deviation([1, 2, 3]) == 1

def test_stochastic_matches_hand_calculation(quotes):
    s = technicals.stochastic(quotes, period=14, smooth=1, signal=3)
    week = quotes.iloc[86:100]
    low, high = week["Low"].min(), week["High"].max()
    assert s["k"].iloc[99] == pytest.approx(100*(quotes["Close"].iloc[99] - low)/(high - low))
    assert s["d"].iloc[99] == pytest.approx(s["k"].iloc[97:100].mean())
    assert s["k"].dropna().between(0, 100).all()

def test_bands_surround_the_middle(quotes):
    for band in (technicals.bollinger_bands(quotes["Close"]), technicals.keltner_channels(quotes), technicals.donchian_channels(quotes)):
        band = band.dropna()
        assert len(band) > 200
        assert (band["lower"] < band["middle"]).all() and (band["middle"] < band["upper"]).all()

def test_bollinger_width():
    band = technicals.bollinger_bands(pd.Series([1.0, 3.0]), window=2, width=1)
    assert band.iloc[-1].tolist() == [2, 3, 1]

def test_weighted_moving_average():
    assert technicals.weighted_moving_average(pd.Series([1.0, 2.0, 3.0]), window=3).iloc[-1] == pytest.approx(14/6)

def test_true_range_counts_gaps():
    quotes = pd.DataFrame({"High": [10, 15], "Low": [9, 14], "Close": [9.5, 14.5]})
    assert technicals.true_range(quotes).tolist() == [1, 5.5]

def test_vwap_and_obv():
    quotes = pd.DataFrame({"High": [10, 20], "Low": [10, 20], "Close": [10, 20], "Volume": [1, 3]})
    assert technicals.vwap(quotes).iloc[-1] == 17.5
    assert technicals.obv(quotes).tolist() == [0, 3]

def test_macd_parts_agree(closing):
    frame = technicals.macd_frame(closing)
    pd.testing.assert_series_equal(frame["hist"], technicals.macd_hist(closing), check_names=False)

def test_trends_have_no_repeated_dates():
    s = pd.Series([1, 2, 3, 4, 5, 4, 3, 2, 1.0])
    up, down = trend.bullish(s, 3, 0.2), trend.bearish(s, 3, 0.2)
    assert up.index.is_unique and up.tolist() == [1, 2, 3, 4, 5]
    assert down.tolist() == [5, 4, 3, 2, 1]

def test_crossover():
    first, second = pd.Series([1, 3, 3, 1, 1]), pd.Series([2, 2, 2, 2, 2])
    assert trend.crossover(first, second).tolist() == [0, 1, 0, -1, 0]

def test_risk_measures():
    returns = pd.Series([0.1, -0.5, 0.2])
    assert risk.total_return(returns) == pytest.approx(1.1*0.5*1.2 - 1)
    assert risk.max_drawdown(returns) == pytest.approx(-0.5)
    assert risk.max_drawdown(pd.Series([-0.1, -0.1])) == pytest.approx(-0.19)
    assert risk.annualized_return(returns, trading_periods=3) == pytest.approx(risk.total_return(returns))
    assert risk.beta(2*returns, returns) == pytest.approx(2)
    assert np.isnan(risk.sharpe_ratio(pd.Series([0.0, 0.0, 0.0])))

def test_value_at_risk_is_a_positive_loss():
    returns = pd.Series(np.arange(-50, 51)/1000)
    assert risk.value_at_risk(returns, 0.9) == pytest.approx(0.04)
    assert risk.expected_shortfall(returns, 0.9) == pytest.approx(0.045)

def test_monthly_returns():
    returns = pd.Series([0.1, 0.1, -0.1], index=pd.to_datetime(["2024-01-02", "2024-01-03", "2024-02-01"]))
    table = risk.monthly_returns(returns)
    assert table.loc[2024, 1] == pytest.approx(0.21) and table.loc[2024, 2] == pytest.approx(-0.1)
    assert np.isnan(table.loc[2024, 3])

def test_pairs(closing):
    other = 2*closing + 5
    assert pairs.hedge_ratio(other, closing) == pytest.approx(2)
    assert pairs.correlation(closing, closing) == pytest.approx(1)

def test_divergence():
    dates = pd.bdate_range("2024-01-01", periods=4)
    first, second = pd.Series([10, 11, 12, 10.0], index=dates), pd.Series([50, 50, 45, 60.0], index=dates)
    assert pairs.divergence(first, second).tolist() == pytest.approx([0, 10, 30, 20])
    summary = pairs.divergence_summary(first, second)
    assert list(summary.index) == ["3d", "all"]
    assert summary.loc["3d"].tolist() == pytest.approx([30, 10, 20])
    assert summary.loc["all"].tolist() == pytest.approx([30, 0, 15])
    assert pairs.divergence(first, first, method="z").max() == 0

def test_lookback_counts_days():
    times = pd.DatetimeIndex([d + pd.Timedelta(hours=h) for d in pd.bdate_range("2024-01-01", periods=10) for h in (10, 12, 14)])
    assert len(pairs.last_days(pd.Series(1.0, index=times), "1wk")) == 15
    with pytest.raises(LookbackError):
        pairs.last_days(pd.Series(1.0, index=times), "2 weeks")

def test_half_life():
    rng = np.random.default_rng(0)
    second = pd.Series(100 + np.cumsum(rng.normal(0, 1, 4000)))
    gap = np.zeros(4000)
    for i in range(1, 4000):
        gap[i] = 0.9*gap[i - 1] + rng.normal()
    assert pairs.half_life(second + gap, second) == pytest.approx(np.log(0.5)/np.log(0.9), rel=0.2)
