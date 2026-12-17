# Loubach

Loubach is an open-source Python library aimed to ease quantitative market analysis. Load prices, plot technicals, track portfolios, and test strategies in a few lines of code.

```bash
pip install loubach
```

# Example

```python
import loubach as lb

SPY = lb.ETF("SPY")
plot = lb.SinglePricePlot(SPY, period="1y", techs=["keltner", "vwap:20", "adx", "atr"])
plot.display()
```

![SPY with Keltner channels, VWAP, ADX, and ATR](docs/images/channels.png)
