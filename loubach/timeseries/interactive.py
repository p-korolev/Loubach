import plotly.graph_objects as go

from matplotlib.colors import to_hex, to_rgb
from plotly.subplots import make_subplots

from loubach.timeseries import style as st

_FONT = "Roboto Mono, Courier New, monospace"

def build(plot, title: str, candles: bool = False) -> go.Figure:
    style, core = plot.style, plot.core_data
    rows = 1 + len(plot.panels)
    names = [""] + [panel["label"] for panel in plot.panels]
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.18/(rows + 1), subplot_titles=names,
                        row_heights=[3.4] + [1]*len(plot.panels))

    places, labels = st.date_ticks(core.index)
    # dates as text, so weekends and holidays leave no gaps
    if hasattr(core.index, "strftime"):
        form = "%Y-%m-%d" if (core.index == core.index.normalize()).all() else "%Y-%m-%d %H:%M"
        x = list(core.index.strftime(form))
    else:
        x = [str(i) for i in core.index]

    def line(data, name, color, row=1, width=1.6, **options):
        fig.add_trace(go.Scatter(x=x, y=data, name=name, mode="lines", line={"color": color, "width": width},
                                 hovertemplate="%{y:,.2f}", **options), row=row, col=1)

    color = 1
    for lower, upper, label in plot.bands:
        edge = to_hex(style.shade(style.line(color), 0.65))
        red, green, blue = (int(255*c) for c in to_rgb(style.line(color)))
        line(upper, f"{label} high", edge, width=1)
        line(lower, f"{label} low", edge, width=1, fill="tonexty", fillcolor=f"rgba({red},{green},{blue},0.12)")
        color += 1
    for overlay, label in plot.included:
        line(overlay, label, style.line(color))
        color += 1

    if candles:
        quotes = plot.ohlc
        fig.add_trace(go.Candlestick(x=x, open=quotes["Open"], high=quotes["High"], low=quotes["Low"], close=quotes["Close"], name=plot.label,
                                     increasing={"line": {"color": style.up, "width": 1}, "fillcolor": style.up},
                                     decreasing={"line": {"color": style.down, "width": 1}, "fillcolor": style.down}), row=1, col=1)
    else:
        line(core, plot.label, style.line(0), width=2.2)

    for row, panel in enumerate(plot.panels, start=2):
        if panel["bars"] is not None:
            bars = panel["bars"]
            rising = bars >= 0 if bars.min() < 0 else core.diff().fillna(0) >= 0
            shades = [to_hex(style.shade(style.up if up else style.down, 0.6)) for up in rising]
            fig.add_trace(go.Bar(x=x, y=bars, name=panel["label"], marker={"color": shades, "line": {"width": 0}},
                                 hovertemplate="%{y:,.4s}", showlegend=False), row=row, col=1)
        for i, (name, data) in enumerate(panel["lines"].items()):
            line(data, name or panel["label"], style.line(i), row=row, showlegend=False)
        for level in panel["levels"]:
            fig.add_hline(y=level, line={"color": style.muted, "width": 1, "dash": "dash"}, opacity=0.6, row=row, col=1)
        if panel["limits"]:
            fig.update_yaxes(range=list(panel["limits"]), tickvals=panel["levels"], row=row, col=1)

    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=style.axis, rangeslider={"visible": False},
                     type="category", categoryorder="array", categoryarray=x, tickvals=[x[p] for p in places], ticktext=labels)
    fig.update_yaxes(side="right", gridcolor=style.grid, zeroline=False)
    fig.update_annotations(x=0, xanchor="left", font={"size": 12, "color": style.ink, "family": _FONT})
    fig.update_layout(
        title={"text": f"<b>{title}</b>", "x": 0.02, "font": {"size": 20, "color": style.ink}},
        font={"family": _FONT, "size": 12, "color": style.muted},
        paper_bgcolor=style.surface, plot_bgcolor=style.surface,
        height=520 + 130*len(plot.panels), margin={"l": 30, "r": 70, "t": 100, "b": 40},
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0},
        hovermode="x unified", hoverlabel={"bgcolor": style.surface, "font": {"family": _FONT, "color": style.ink}}, bargap=0.28)
    return fig
