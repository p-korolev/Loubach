'''
Fonts, colors, and layout shared by every plot in the library.
'''

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from matplotlib import font_manager
from matplotlib.colors import to_rgb
from matplotlib.ticker import FuncFormatter, MaxNLocator
from pathlib import Path
from typing import Union, Optional, List, Tuple

from loubach.error import ColorFamilyError

FONT = ["Roboto Mono", "Courier New", "DejaVu Sans Mono"]

for _file in (Path(__file__).parent/"fonts").glob("*.ttf"):
    font_manager.fontManager.addfont(str(_file))

# first color is for the main line, the rest are for overlays
_DARK = {
    "terminal": {"lines": ["#00a888", "#338ced", "#d28e05", "#e24d8b", "#9887ef"], "up": "#00a888", "down": "#e76624"},
    "green":    {"lines": ["#5bea8c", "#c8ffd9", "#22a957", "#146b38"], "up": "#5bea8c", "down": "#146b38"},
    "amber":    {"lines": ["#ffb833", "#ffe3ae", "#c98203", "#7d5206"], "up": "#ffb833", "down": "#7d5206"},
    "blue":     {"lines": ["#6ab1ff", "#d3e8ff", "#2c7fdc", "#1d5699"], "up": "#6ab1ff", "down": "#1d5699"},
    "mono":     {"lines": ["#f2f4f6", "#b3bac2", "#7d8590", "#515862"], "up": "#f2f4f6", "down": "#515862"},
}

_LIGHT = {
    "terminal": {"lines": ["#00a382", "#257de0", "#f2a600", "#ee7fac", "#6a4ce2"], "up": "#00a382", "down": "#f47230"},
    "green":    {"lines": ["#1a8f49", "#0b4a24", "#4db375", "#74bd91"], "up": "#74bd91", "down": "#0b4a24"},
    "amber":    {"lines": ["#a86a00", "#5c3b00", "#d9931a", "#dda43f"], "up": "#dda43f", "down": "#5c3b00"},
    "blue":     {"lines": ["#2370cd", "#0e3d7e", "#519ced", "#84b9f3"], "up": "#84b9f3", "down": "#0e3d7e"},
    "mono":     {"lines": ["#191d22", "#57606a", "#8b949e", "#b1b8bf"], "up": "#b1b8bf", "down": "#191d22"},
}

class Style:
    def __init__(self, colors: Union[str, List[str]] = "terminal", dark: bool = True):
        '''
        Colors used to draw a plot.

        :param colors: Color family, drawn from {'terminal', 'green', 'amber', 'blue', 'mono'}, or a list of your own colors
        :param dark: True for a dark background, False for a white background

        **Examples**

        >>> Style(colors='amber')
        >>> Style(colors=['#ff6b6b', '#4ecdc4', '#ffe66d'], dark=False)
        '''
        families = _DARK if dark else _LIGHT
        if isinstance(colors, str):
            if colors not in families:
                raise ColorFamilyError(colors=colors, supported=families)
            family = families[colors]
        else:
            family = {**families["terminal"], "lines": list(colors)}

        self.dark = dark
        self.lines = family["lines"]
        self.up = family["up"]
        self.down = family["down"]
        self.surface = "#0d1117" if dark else "#ffffff"
        self.grid = "#1d242e" if dark else "#e9ebee"
        self.axis = "#39424e" if dark else "#c2c7cd"
        self.ink = "#e6edf3" if dark else "#191d22"
        self.muted = "#8b949e" if dark else "#5f6872"

    def line(self, i: int) -> str:
        return self.lines[i % len(self.lines)]

    def shade(self, color: str, strength: float) -> Tuple:
        # mix with the background instead of using transparency, so overlapping shapes stay clean
        return tuple(strength*c + (1 - strength)*s for c, s in zip(to_rgb(color), to_rgb(self.surface)))

def new_figure(style: Style, heights: List[float], figsize: Tuple[float, float], header: float = 1.15):
    width, height = figsize
    gap = 0.34
    panel = (height - header - 0.45 - gap*(len(heights) - 1))/len(heights)
    fig, axes = plt.subplots(len(heights), 1, figsize=figsize, dpi=110, squeeze=False, sharex=True,
                             gridspec_kw={"height_ratios": heights})
    fig.set_facecolor(style.surface)
    fig.subplots_adjust(left=0.4/width, right=1 - 0.95/width, top=1 - header/height, bottom=0.45/height, hspace=gap/panel)
    axes = list(axes[:, 0])
    for ax in axes:
        dress(ax, style)
    for ax in axes[:-1]:
        ax.tick_params(labelbottom=False)
    return fig, axes

def dress(ax, style: Style, ticks: int = 5) -> None:
    ax.set_facecolor(style.surface)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=style.grid, linewidth=0.8)
    for side in ("left", "right", "top"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(style.axis)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.yaxis.tick_right()
    ax.yaxis.set_major_locator(MaxNLocator(ticks, steps=[1, 2, 2.5, 5, 10]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: short_number(value)))
    ax.tick_params(axis="both", length=0, pad=7, labelsize=8.5, labelcolor=style.muted, labelfontfamily=FONT)

def write(target, x: float, y: float, text: str, color: str, size: float = 9, bold: bool = False, **options):
    return target.text(x, y, text, color=color, fontsize=size, family=FONT, weight="bold" if bold else "normal", **options)

def write_header(fig, style: Style, title: str, subtitle: str = "", value: str = "", note: str = "", note_color: Optional[str] = None) -> None:
    width, height = fig.get_size_inches()
    left, right = 0.4/width, 1 - 0.4/width
    write(fig, left, 1 - 0.28/height, title, style.ink, size=15, bold=True, va="top")
    write(fig, left, 1 - 0.58/height, subtitle, style.muted, size=8.5, va="top")
    write(fig, right, 1 - 0.28/height, value, style.ink, size=15, bold=True, va="top", ha="right")
    write(fig, right, 1 - 0.58/height, note, note_color or style.muted, size=8.5, va="top", ha="right")

def write_legend(ax, style: Style, items: List[Tuple[str, Optional[str]]], size: float = 8.5) -> None:
    # every letter has the same width in a mono font, so positions can be counted out
    box = ax.get_position()
    width, height = ax.figure.get_size_inches()
    letter = size*0.6/(box.width*width*72)
    y = 1 + 10/(box.height*height*72)
    x = 0.0
    for text, color in items:
        if color is not None:
            ax.plot([x, x + 1.8*letter], [y, y], color=color, linewidth=2.4, transform=ax.transAxes, clip_on=False, solid_capstyle="butt")
            x += 2.6*letter
        write(ax, x, y, text, style.ink if color is None else style.muted, size=size, transform=ax.transAxes, va="center")
        x += (len(text) + 2.5)*letter

def fade(ax, x: np.ndarray, y: np.ndarray, color: str, strength: float = 0.28) -> None:
    low, high = ax.get_ylim()
    left, right = ax.get_xlim()
    area = ax.fill_between(x, y, low, color="none")
    tint = np.ones((64, 1, 4))
    tint[:, :, :3] = to_rgb(color)
    tint[:, 0, 3] = np.linspace(0, strength, 64)
    image = ax.imshow(tint, extent=[x[0], x[-1], low, np.nanmax(y)], aspect="auto", origin="lower", zorder=1)
    image.set_clip_path(area.get_paths()[0], transform=ax.transData)
    ax.set_xlim(left, right)
    ax.set_ylim(low, high)

def tag(ax, style: Style, value: float, color: str, text: Optional[str] = None) -> None:
    # hide the axis label the tag would cover
    low, high = ax.get_ylim()
    near = 0.04*(high - low)
    labels = ax.yaxis.get_major_formatter()
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, i: "" if abs(v - value) < near else labels(v, i)))
    ax.annotate(text or price_number(value), xy=(1, value), xycoords=("axes fraction", "data"), xytext=(7, 0), textcoords="offset points",
                va="center", ha="left", fontsize=8.5, family=FONT, weight="bold", color=style.surface, zorder=7, annotation_clip=False,
                bbox={"boxstyle": "square,pad=0.3", "facecolor": color, "edgecolor": style.surface, "linewidth": 1.5})

def short_number(value: float) -> str:
    for limit, unit, letter in ((1e12, 1e12, "T"), (1e9, 1e9, "B"), (1e6, 1e6, "M"), (1e4, 1e3, "K")):
        if abs(value) >= limit:
            return f"{value/unit:,.4g}{letter}"
    return f"{value:,.4g}"

def price_number(value: float) -> str:
    return f"{value:,.2f}" if value == 0 or 0.1 <= abs(value) < 1e4 else short_number(value)

def percent(value: float, signed: bool = True) -> str:
    return f"{100*value:+.1f}%" if signed else f"{100*value:.1f}%"

def date_ticks(index: pd.Index, count: int = 8) -> Tuple[List[int], List[str]]:
    '''
    Picks evenly spaced positions and short labels for a date axis.
    '''
    if not isinstance(index, pd.DatetimeIndex):
        places = np.unique(np.linspace(0, len(index) - 1, count).astype(int))
        return list(places), [str(index[p]) for p in places]

    days = (index[-1] - index[0]).days
    if days > 75:
        months = index.year*12 + index.month
        starts = np.flatnonzero(np.diff(months) > 0) + 1
        step = next((s for s in (1, 2, 3, 6, 12, 24, 60) if len(starts)/s <= count), 120)
        places = [p for p in starts if (index[p].month - 1) % min(step, 12) == 0]
        if step > 12:
            places = places[::step//12]
        return places, [index[p].strftime("%Y") if index[p].month == 1 else index[p].strftime("%b") for p in places]

    starts = np.flatnonzero(np.diff(index.normalize().asi8) > 0) + 1
    if 0 < len(starts) < len(index) - 1:
        # several quotes per day, so label the first one of each day
        places = list(starts[::len(starts)//count + 1])
    else:
        places = list(np.unique(np.linspace(0, len(index) - 1, count + 2).astype(int))[1:-1])
    form = "%b %d" if len(starts) else "%H:%M"
    return places, [index[p].strftime(form) for p in places]

def date_span(index: pd.Index) -> str:
    if not isinstance(index, pd.DatetimeIndex):
        return ""
    return f"{index[0]:%Y-%m-%d} to {index[-1]:%Y-%m-%d}"

def draw_grid(ax, style: Style, values: np.ndarray, limit: float, text) -> None:
    rows, columns = values.shape
    for (i, j), value in np.ndenumerate(values):
        if np.isnan(value):
            continue
        strength = min(abs(value)/limit, 1)
        fill = style.shade(style.up if value >= 0 else style.down, 0.08 + 0.82*strength)
        ax.add_patch(plt.Rectangle((j - 0.47, i - 0.45), 0.94, 0.9, facecolor=fill, linewidth=0))
        bright = 0.299*fill[0] + 0.587*fill[1] + 0.114*fill[2] > 0.5
        write(ax, j, i, text(value), "#0d1117" if bright else "#e6edf3", size=8.5, ha="center", va="center")
    ax.set_xlim(-0.5, columns - 0.5)
    ax.set_ylim(rows - 0.5, -0.5)
    ax.grid(False)
    ax.spines["bottom"].set_visible(False)

def finish(fig, save: Optional[Union[Path, str]] = None) -> None:
    for ax in fig.axes:
        for label in ax.get_yticklabels():
            label.set_verticalalignment("center")
    if save is None:
        plt.show()
    else:
        fig.savefig(save, dpi=200, facecolor=fig.get_facecolor())
