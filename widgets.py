"""
widgets.py
----------
Custom-drawn Tkinter Canvas widgets that ttkbootstrap does not provide
out of the box: the circular BMI gauge meter and the horizontal BMI
category color bar (with a moving pointer). Isolated here so ui.py stays
focused on layout/composition rather than low-level drawing math.
"""

import math
import tkinter as tk


class GaugeMeter(tk.Canvas):
    """
    A professional semi-circular gauge meter, styled after automotive
    dashboards, used to visualise the BMI value at a glance.

    The gauge always spans a fixed BMI range of 15 - 35 so the needle
    position is visually comparable between different users/readings.
    """

    RANGE_MIN = 15.0
    RANGE_MAX = 35.0

    BANDS = [
        (15.0, 18.5, "#3B9EFF"),   # Underweight - blue
        (18.5, 25.0, "#2ECC71"),   # Normal - green
        (25.0, 30.0, "#F1A208"),   # Overweight - orange
        (30.0, 35.0, "#E74C3C"),   # Obesity - red
    ]

    def __init__(self, parent, width=320, height=190, bg="#1B1E30", **kwargs):
        super().__init__(parent, width=width, height=height, bg=bg,
                          highlightthickness=0, **kwargs)
        self.width = width
        self.height = height
        self.cx = width // 2
        self.cy = int(height * 0.88)
        self.radius = int(min(width, height * 1.55) * 0.42)
        self._needle_id = None
        self._draw_static()
        self.set_value(18.5)

    # ---- Geometry helpers -------------------------------------------------
    def _value_to_angle(self, value: float) -> float:
        """Maps a BMI value to an angle in degrees (180=left, 0=right)."""
        value = max(self.RANGE_MIN, min(self.RANGE_MAX, value))
        ratio = (value - self.RANGE_MIN) / (self.RANGE_MAX - self.RANGE_MIN)
        return 180 - (ratio * 180)

    def _draw_static(self):
        """Draws the colored bands once; the needle is redrawn separately."""
        r = self.radius
        bbox = (self.cx - r, self.cy - r, self.cx + r, self.cy + r)
        total_span = self.RANGE_MAX - self.RANGE_MIN
        # Arc thickness now scales with the gauge's own radius instead of
        # being a fixed 14px, so a smaller gauge (used to save vertical
        # space in the dashboard) still looks correctly proportioned
        # instead of the band looking abnormally thick.
        arc_width = max(8, int(r * 0.24))

        for low, high, color in self.BANDS:
            start_angle = 180 - ((low - self.RANGE_MIN) / total_span) * 180
            extent = -((high - low) / total_span) * 180
            self.create_arc(bbox, start=start_angle, extent=extent,
                             style="arc", outline=color, width=arc_width)

        # Min / max labels
        self.create_text(self.cx - r - 4, self.cy + 8, text=f"{self.RANGE_MIN + 3.5:.1f}",
                          fill="#8A8FA6", font=("Segoe UI", 9), anchor="w")
        self.create_text(self.cx + r + 4, self.cy + 8, text=f"{self.RANGE_MAX - 10.1:.1f}",
                          fill="#8A8FA6", font=("Segoe UI", 9), anchor="e")

        # Center hub
        self.create_oval(self.cx - 7, self.cy - 7, self.cx + 7, self.cy + 7,
                          fill="#FFFFFF", outline="")

    def set_value(self, value: float):
        """Rotates the needle to point at the given BMI value."""
        if self._needle_id:
            self.delete(self._needle_id)
        angle = math.radians(self._value_to_angle(value))
        length = self.radius - 20
        x = self.cx + length * math.cos(angle)
        y = self.cy - length * math.sin(angle)
        self._needle_id = self.create_line(self.cx, self.cy, x, y,
                                            fill="#FFFFFF", width=4,
                                            capstyle=tk.ROUND)


class CategoryBar(tk.Canvas):
    """
    Horizontal gradient-style bar showing the four BMI categories with a
    small triangular pointer marking where the current BMI value sits.
    """

    RANGE_MIN = 12.0
    RANGE_MAX = 38.0

    SEGMENTS = [
        (12.0, 18.5, "#3B9EFF"),
        (18.5, 25.0, "#2ECC71"),
        (25.0, 30.0, "#F1A208"),
        (30.0, 38.0, "#E74C3C"),
    ]

    def __init__(self, parent, width=600, height=46, bg="#1B1E30", **kwargs):
        super().__init__(parent, width=width, height=height, bg=bg,
                          highlightthickness=0, **kwargs)
        self.width = width
        self.height = height
        # Previously fixed at 14/26px, which clipped once the bar's overall
        # height was shrunk below ~28px to save vertical space. Deriving
        # these from `height` keeps the pointer + bar proportioned (and
        # fully inside the canvas) at any size.
        self.bar_top = max(6, int(height * 0.40))
        self.bar_bottom = max(self.bar_top + 6, int(height) - 4)
        self._pointer_id = None
        self._draw_static()
        self.set_value(22.0)

    def _value_to_x(self, value: float) -> float:
        value = max(self.RANGE_MIN, min(self.RANGE_MAX, value))
        ratio = (value - self.RANGE_MIN) / (self.RANGE_MAX - self.RANGE_MIN)
        return ratio * self.width

    def _draw_static(self):
        for low, high, color in self.SEGMENTS:
            x1 = self._value_to_x(low)
            x2 = self._value_to_x(high)
            self.create_rectangle(x1, self.bar_top, x2, self.bar_bottom,
                                   fill=color, outline="")
        # Rounded end caps illusion
        self.create_oval(0, self.bar_top, 12, self.bar_bottom,
                          fill=self.SEGMENTS[0][2], outline="")
        self.create_oval(self.width - 12, self.bar_top, self.width, self.bar_bottom,
                          fill=self.SEGMENTS[-1][2], outline="")

    def set_value(self, value: float):
        if self._pointer_id:
            self.delete(self._pointer_id)
        x = self._value_to_x(value)
        pointer_size = max(5, self.bar_top - 2)
        self._pointer_id = self.create_polygon(
            x - 7, 2, x + 7, 2, x, 2 + pointer_size,
            fill="#FFFFFF", outline=""
        )
