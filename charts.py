"""
charts.py
---------
All matplotlib chart generation lives here, kept separate from ui.py so
the visualisation code (figure styling, colours, embedding logic) can be
changed independently of the widget layout.
"""

import matplotlib
matplotlib.use("Agg")  # Backend is swapped to TkAgg by the UI at embed time
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


# Palette shared with the rest of the dark-themed UI
BG_COLOR = "#151726"
CARD_COLOR = "#1B1E30"
ACCENT_PURPLE = "#8B5CF6"
TEXT_COLOR = "#C9CDDC"
GRID_COLOR = "#2B2F45"


class BMITrendChart:
    """
    Builds a small, dark-themed matplotlib line chart showing BMI history
    over time, styled to match the reference dashboard's "BMI Trend" card.
    """

    def __init__(self, parent_frame, figsize=(6.2, 1.7)):
        self.parent_frame = parent_frame
        self.figure = Figure(figsize=figsize, dpi=100, facecolor=CARD_COLOR)
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=parent_frame)
        self._style_axes()

    def _style_axes(self):
        self.ax.set_facecolor(CARD_COLOR)
        # Tick label size trimmed from 7 -> 6 to match the card's smaller
        # footprint (now ~66px tall instead of ~105px) without the labels
        # crowding each other.
        self.ax.tick_params(colors=TEXT_COLOR, labelsize=6)
        for spine in self.ax.spines.values():
            spine.set_visible(False)
        self.ax.grid(True, color=GRID_COLOR, linewidth=0.5, axis="y")
        self.ax.set_ylim(10, 32)

    def update(self, dates, values):
        """Redraws the chart with a new list of (date, bmi) points.

        `dates` may contain more entries than can be legibly labelled on the
        X-axis - only an evenly spaced subset of labels is shown so the
        chart stays readable even with the full 20-record history.
        """
        self.ax.clear()
        self._style_axes()

        if not dates or not values:
            self.ax.text(0.5, 0.5, "No history yet - calculate your first BMI!",
                          color=TEXT_COLOR, ha="center", va="center",
                          transform=self.ax.transAxes, fontsize=9)
        else:
            x = range(len(dates))
            self.ax.plot(x, values, color=ACCENT_PURPLE, linewidth=2.2,
                          marker="o", markersize=4.5,
                          markerfacecolor=ACCENT_PURPLE,
                          markeredgecolor=CARD_COLOR)
            self.ax.fill_between(x, values, min(min(values) - 2, 10),
                                  color=ACCENT_PURPLE, alpha=0.18)

            # Auto-scale the Y axis a little around the data so small
            # movements are still visible, while keeping sane bounds.
            y_low = max(10, min(values) - 4)
            y_high = min(45, max(values) + 4)
            self.ax.set_ylim(y_low, y_high)

            # Only show up to ~7 evenly spaced X labels regardless of how
            # many records are plotted (matches the reference design).
            max_labels = 7
            if len(dates) <= max_labels:
                tick_idx = list(x)
            else:
                step = (len(dates) - 1) / (max_labels - 1)
                tick_idx = sorted({round(i * step) for i in range(max_labels)})
            self.ax.set_xticks(tick_idx)
            self.ax.set_xticklabels([dates[i] for i in tick_idx], rotation=0)
            self.ax.set_xlim(-0.5, len(dates) - 0.5)

        self.figure.tight_layout(pad=0.3)
        self.canvas.draw()

    def get_widget(self):
        return self.canvas.get_tk_widget()
