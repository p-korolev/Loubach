import numpy as np

from loubach.math import risk
from loubach.timeseries import style as st

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

def build(plot, title: str, save=None):
    style, returns, values = plot.style, plot.returns, plot.core_data
    monthly = risk.monthly_returns(returns)
    weights = plot.holding_values.ffill().iloc[-1]
    weights = (weights/weights.sum()).sort_values(ascending=False)

    bottom_height = 0.34*max(len(monthly), len(weights))
    height = 8.35 + bottom_height
    fig = st.plt.figure(figsize=(12, height), dpi=110, facecolor=style.surface)

    def place(left, top, width, tall):
        ax = fig.add_axes([left/12, 1 - (top + tall)/height, width/12, tall/height])
        st.dress(ax, style)
        return ax

    numbers = [
        ("TOTAL RETURN", st.percent(risk.total_return(returns))),
        ("YEARLY RETURN", st.percent(risk.annualized_return(returns))),
        ("VOLATILITY", st.percent(risk.volatility(returns), signed=False)),
        ("SHARPE", f"{risk.sharpe_ratio(returns):.2f}"),
        ("SORTINO", f"{risk.sortino_ratio(returns):.2f}"),
        ("MAX DRAWDOWN", st.percent(risk.max_drawdown(returns))),
        ("BAD DAY (5%)", st.percent(-risk.value_at_risk(returns))),
    ]
    step = 11.2/len(numbers)
    for i, (name, number) in enumerate(numbers):
        st.write(fig, (0.4 + i*step)/12, 1 - 1.12/height, name, style.muted, size=8, va="top")
        st.write(fig, (0.4 + i*step)/12, 1 - 1.32/height, number, style.ink, size=14, bold=True, va="top")

    x = np.arange(len(values))
    places, labels = st.date_ticks(values.index)
    top = place(0.4, 2.25, 10.65, 3.1)
    top.set_xlim(-0.5, 1.01*len(values) - 0.5)
    top.plot(x, values, color=style.line(0), linewidth=2, zorder=4)
    top.margins(y=0.07)
    top.autoscale_view(scalex=False)
    st.fade(top, x, values.to_numpy(), style.line(0))
    st.tag(top, style, values.iloc[-1], style.line(0))
    top.set_xticks(places, [""]*len(places))
    st.write_legend(top, style, [("VALUE", None)])

    below = place(0.4, 5.75, 10.65, 1.1)
    fall = 100*risk.drawdown(returns).reindex(values.index).fillna(0)
    below.set_xlim(top.get_xlim())
    below.fill_between(x, fall, 0, color=style.shade(style.down, 0.3), linewidth=0)
    below.plot(x, fall, color=style.down, linewidth=1.3)
    below.yaxis.set_major_locator(st.MaxNLocator(3))
    below.yaxis.set_major_formatter(st.FuncFormatter(lambda v, _: f"{v:g}%"))
    below.set_xticks(places, labels)
    st.write_legend(below, style, [("DRAWDOWN", None)])

    left = place(0.85, 7.75, 6.75, 0.34*len(monthly))
    limit = np.nanmax(np.abs(monthly.to_numpy()))
    st.draw_grid(left, style, monthly.to_numpy(), limit=limit, text=lambda v: f"{100*v:.1f}")
    left.yaxis.tick_left()
    left.tick_params(length=0)
    left.set_yticks(range(len(monthly)), monthly.index)
    left.set_xticks(range(12), _MONTHS)
    st.write_legend(left, style, [("MONTHLY RETURNS %", None)])

    right = place(8.75, 7.75, 2.3, 0.34*len(weights))
    y = np.arange(len(weights))
    right.barh(y, 100*weights, height=0.42, color=style.line(0), linewidth=0)
    right.set_ylim(len(weights) - 0.5, -0.5)
    right.set_xlim(0, 100*weights.max())
    right.yaxis.tick_left()
    right.set_yticks(y, weights.index)
    right.tick_params(length=0)
    right.set_xticks([])
    right.grid(False)
    right.spines["bottom"].set_visible(False)
    for i, share in enumerate(weights):
        right.annotate(st.percent(share, signed=False), (100*share, i), xytext=(6, 0), textcoords="offset points", va="center",
                       fontsize=8.5, family=st.FONT, color=style.ink, annotation_clip=False)
    st.write_legend(right, style, [("WEIGHTS", None)])

    st.write_header(fig, style, title, st.date_span(values.index), st.price_number(values.iloc[-1]), "current value")
    st.finish(fig, save)
    return fig, fig.axes
