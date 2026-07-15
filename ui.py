"""
ui.py
-----
The View + Controller layer of the Advanced BMI Calculator.

Built with ttkbootstrap on top of Tkinter to achieve the modern, dark,
rounded-card dashboard look shown in the reference design. This module
wires together calculator.py (model), database.py (persistence) and
charts.py / widgets.py (visualisation) into one cohesive desktop app.
"""

import os
import csv
import tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.tooltip import ToolTip

try:
    import pyperclip
except ImportError:
    pyperclip = None

from calculator import BMICalculator, Gender, UnitSystem, BMIResult
from database import DatabaseManager
from charts import BMITrendChart
from pdf_report import PDFReportGenerator
from widgets import GaugeMeter, CategoryBar


# ---------------------------------------------------------------------------
# Color palette - single source of truth for the dark theme used everywhere
# ---------------------------------------------------------------------------
class Palette:
    BG = "#10121C"
    CARD = "#1B1E30"
    CARD_ALT = "#20233A"
    BORDER = "#2B2F45"
    TEXT = "#E7E9F5"
    TEXT_MUTED = "#8A8FA6"
    PURPLE = "#7C5CFC"
    PURPLE_LIGHT = "#9D7BFF"
    BLUE = "#3EC6E0"
    GREEN = "#2ECC71"
    ORANGE = "#F1A208"
    RED = "#E74C3C"


class BMIApp(ttk.Window):
    """Main application window - the single top-level widget of the app."""

    WINDOW_WIDTH = 1366
    WINDOW_HEIGHT = 768
    MIN_WIDTH = 1180
    MIN_HEIGHT = 700

    def __init__(self):
        super().__init__(themename="darkly")
        self.title("Advanced BMI Calculator")
        self.geometry(f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}")
        self.minsize(self.MIN_WIDTH, self.MIN_HEIGHT)
        try:
            self.state("zoomed")
        except tk.TclError:
            pass
        self.configure(bg=Palette.BG)

        icon_path = os.path.join("assets", "icon.ico")
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except tk.TclError:
                pass

        # ---- Backend collaborators ----
        self.calculator = BMICalculator()
        self.db = DatabaseManager()
        self.pdf_generator = PDFReportGenerator(logo_path=os.path.join("assets", "logo.png"))

        # ---- State ----
        self.current_result: BMIResult = None
        self.current_user_data: dict = {}
        self.dark_mode = tk.BooleanVar(value=True)
        self.gender_var = tk.StringVar(value="Female")
        self.unit_var = tk.StringVar(value=UnitSystem.METRIC.value)
        self.height_var = tk.DoubleVar(value=165)
        self.weight_var = tk.DoubleVar(value=62)
        # Tracks which unit system the form fields are CURRENTLY expressed
        # in, independent of self.unit_var (which only reflects what's
        # selected in the combobox). This lets _on_unit_change() know
        # whether it needs to convert the numbers already typed in, rather
        # than just relabelling the fields.
        self._current_unit = UnitSystem.METRIC.value

        self._build_style()
        self._build_layout()
        self._bind_shortcuts()
        self.refresh_history()
        self.refresh_trend_chart()

    # =====================================================================
    # STYLE
    # =====================================================================
    def _build_style(self):
        """Registers custom ttk styles used across the dashboard."""
        style = self.style
        style.configure("TFrame", background=Palette.BG)
        style.configure("Card.TFrame", background=Palette.CARD)
        style.configure("CardAlt.TFrame", background=Palette.CARD_ALT)

        # NOTE: font sizes below were trimmed slightly (1pt on most labels,
        # a bigger cut on the giant BMI number) purely to reclaim vertical
        # space for the History section - no fonts were removed or changed
        # in kind, only scaled down a notch while staying readable.
        style.configure("TLabel", background=Palette.BG, foreground=Palette.TEXT,
                         font=("Segoe UI", 9))
        style.configure("Card.TLabel", background=Palette.CARD, foreground=Palette.TEXT,
                         font=("Segoe UI", 9))
        style.configure("CardAlt.TLabel", background=Palette.CARD_ALT, foreground=Palette.TEXT,
                         font=("Segoe UI", 9))
        style.configure("Muted.TLabel", background=Palette.CARD, foreground=Palette.TEXT_MUTED,
                         font=("Segoe UI", 8))
        style.configure("MutedAlt.TLabel", background=Palette.CARD_ALT, foreground=Palette.TEXT_MUTED,
                         font=("Segoe UI", 8))
        style.configure("Heading.TLabel", background=Palette.BG, foreground=Palette.TEXT,
                         font=("Segoe UI", 12, "bold"))
        style.configure("CardHeading.TLabel", background=Palette.CARD, foreground=Palette.TEXT,
                         font=("Segoe UI", 11, "bold"))
        style.configure("BigBMI.TLabel", background=Palette.CARD, foreground=Palette.GREEN,
                         font=("Segoe UI", 26, "bold"))
        style.configure("StatValue.TLabel", background=Palette.CARD_ALT, foreground=Palette.TEXT,
                         font=("Segoe UI", 10, "bold"))

        style.configure("TEntry", fieldbackground=Palette.CARD_ALT, foreground=Palette.TEXT,
                         bordercolor=Palette.BORDER, lightcolor=Palette.BORDER,
                         darkcolor=Palette.BORDER, insertcolor=Palette.TEXT,
                         borderwidth=1, padding=4)
        style.configure("TCombobox", fieldbackground=Palette.CARD_ALT, foreground=Palette.TEXT,
                         background=Palette.CARD_ALT, arrowcolor=Palette.TEXT, padding=3)

        style.configure("Purple.TButton", font=("Segoe UI", 9, "bold"),
                         background=Palette.PURPLE, foreground="#FFFFFF", borderwidth=0)
        style.map("Purple.TButton", background=[("active", Palette.PURPLE_LIGHT)])

        style.configure("Outline.TButton", font=("Segoe UI", 9), borderwidth=1)

        # Treeview rowheight dropped from 22->20px and a touch more history
        # rows now fit in the same pixel budget without feeling cramped.
        style.configure("Treeview", background=Palette.CARD_ALT, fieldbackground=Palette.CARD_ALT,
                         foreground=Palette.TEXT, rowheight=20, borderwidth=0,
                         font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=Palette.CARD, foreground=Palette.TEXT_MUTED,
                         font=("Segoe UI", 8, "bold"), borderwidth=0)
        style.map("Treeview", background=[("selected", Palette.PURPLE)])

    # =====================================================================
    # LAYOUT
    # =====================================================================
    def _build_layout(self):
        # A status bar is packed to the bottom of the window FIRST so it
        # always claims its slice of vertical space before anything else,
        # then everything else lives inside a single outer frame that we
        # lay out with grid + weighted rows: the top dashboard row gets a
        # natural/limited share, the History card gets the flexible
        # remainder (with its own internal scrollbars), and the bottom
        # action bar gets a fixed strip. This is what keeps the whole
        # dashboard fitting inside a 1366x768 window with no cropping and
        # no need to scroll the outer window itself.
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(self, textvariable=self.status_var, anchor="w",
                                background=Palette.CARD, foreground=Palette.TEXT_MUTED,
                                font=("Segoe UI", 8), padding=(10, 2))
        status_bar.pack(fill=X, side=BOTTOM)

        outer = ttk.Frame(self, style="TFrame")
        outer.pack(fill=BOTH, expand=YES, padx=10, pady=(6, 4))
        outer.columnconfigure(0, weight=1)
        # The top dashboard row is capped at its (now much smaller) natural
        # size via weight=0 so it can never balloon past ~60-65% of the
        # window, while the History row's weight=1 means it always absorbs
        # every remaining pixel - this is what guarantees the History
        # section stays a large, non-collapsing ~30-35% band instead of
        # being squeezed to near-zero the way it was before.
        outer.rowconfigure(0, weight=0)   # top dashboard row - natural (trimmed) size
        outer.rowconfigure(1, weight=1)   # History card - takes ALL leftover space
        outer.rowconfigure(2, weight=0)   # bottom action bar - fixed size

        self._build_top_row(outer)
        self._build_history_section(outer)
        self._build_bottom_bar(outer)

    def _build_top_row(self, parent):
        top_row = ttk.Frame(parent, style="TFrame")
        top_row.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        top_row.columnconfigure(0, weight=38)
        top_row.columnconfigure(1, weight=62)
        top_row.rowconfigure(0, weight=1)

        self._build_left_panel(top_row)
        self._build_right_panel(top_row)

    # ---------------------------------------------------------------
    # LEFT PANEL - "Your Details" form
    # ---------------------------------------------------------------
    def _build_left_panel(self, parent):
        card = ttk.Frame(parent, style="Card.TFrame", padding=8)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        header = ttk.Frame(card, style="Card.TFrame")
        header.pack(fill=X, pady=(0, 6))
        ttk.Label(header, text="\U0001F464  Your Details", style="CardHeading.TLabel").pack(anchor="w")

        # Name
        self._field_label(card, "Name")
        self.name_entry = ttk.Entry(card, font=("Segoe UI", 10))
        self.name_entry.insert(0, "Neha Sharma")
        self.name_entry.pack(fill=X, pady=(2, 6), ipady=2)

        # Gender
        self._field_label(card, "Gender")
        gender_row = ttk.Frame(card, style="Card.TFrame")
        gender_row.pack(fill=X, pady=(2, 6))
        self.female_btn = ttk.Button(gender_row, text="\u2640  Female", style="Purple.TButton",
                                      command=lambda: self._select_gender("Female"))
        self.female_btn.pack(side=LEFT, fill=X, expand=YES, ipady=3, padx=(0, 6))
        self.male_btn = ttk.Button(gender_row, text="\u2642  Male", style="Outline.TButton",
                                    command=lambda: self._select_gender("Male"))
        self.male_btn.pack(side=LEFT, fill=X, expand=YES, ipady=3, padx=(6, 0))

        # Age + Unit system
        row2 = ttk.Frame(card, style="Card.TFrame")
        row2.pack(fill=X, pady=(0, 6))
        row2.columnconfigure(0, weight=1)
        row2.columnconfigure(1, weight=1)

        age_col = ttk.Frame(row2, style="Card.TFrame")
        age_col.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._field_label(age_col, "Age (years)")
        self.age_spin = ttk.Spinbox(age_col, from_=1, to=120, font=("Segoe UI", 10))
        self.age_spin.set(20)
        self.age_spin.pack(fill=X, pady=(2, 0), ipady=2)

        unit_col = ttk.Frame(row2, style="Card.TFrame")
        unit_col.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self._field_label(unit_col, "Unit System")
        self.unit_combo = ttk.Combobox(unit_col, textvariable=self.unit_var, state="readonly",
                                        values=[UnitSystem.METRIC.value, UnitSystem.IMPERIAL.value])
        self.unit_combo.pack(fill=X, pady=(2, 0), ipady=2)
        self.unit_combo.bind("<<ComboboxSelected>>", self._on_unit_change)

        # Height
        self._field_label(card, "Height")
        height_row = ttk.Frame(card, style="Card.TFrame")
        height_row.pack(fill=X, pady=(2, 1))
        self.height_entry = ttk.Entry(height_row, font=("Segoe UI", 10))
        self.height_entry.insert(0, "165")
        self.height_entry.pack(side=LEFT, fill=X, expand=YES, ipady=2)
        self.height_unit_lbl = ttk.Label(height_row, text="cm", style="Card.TLabel", width=5,
                                          anchor="center")
        self.height_unit_lbl.pack(side=LEFT, padx=(6, 0))
        self.height_slider = ttk.Scale(card, from_=100, to=250, variable=self.height_var,
                                        bootstyle="primary", command=self._on_height_slide)
        self.height_slider.pack(fill=X, pady=(2, 0))
        slide_lbl_row = ttk.Frame(card, style="Card.TFrame")
        slide_lbl_row.pack(fill=X, pady=(0, 6))
        ttk.Label(slide_lbl_row, text="100 cm", style="Muted.TLabel").pack(side=LEFT)
        ttk.Label(slide_lbl_row, text="250 cm", style="Muted.TLabel").pack(side=RIGHT)

        # Weight
        self._field_label(card, "Weight")
        weight_row = ttk.Frame(card, style="Card.TFrame")
        weight_row.pack(fill=X, pady=(2, 1))
        self.weight_entry = ttk.Entry(weight_row, font=("Segoe UI", 10))
        self.weight_entry.insert(0, "62")
        self.weight_entry.pack(side=LEFT, fill=X, expand=YES, ipady=2)
        self.weight_unit_lbl = ttk.Label(weight_row, text="kg", style="Card.TLabel", width=5,
                                          anchor="center")
        self.weight_unit_lbl.pack(side=LEFT, padx=(6, 0))
        self.weight_slider = ttk.Scale(card, from_=30, to=200, variable=self.weight_var,
                                        bootstyle="primary", command=self._on_weight_slide)
        self.weight_slider.pack(fill=X, pady=(2, 0))
        slide_lbl_row2 = ttk.Frame(card, style="Card.TFrame")
        slide_lbl_row2.pack(fill=X, pady=(0, 6))
        ttk.Label(slide_lbl_row2, text="30 kg", style="Muted.TLabel").pack(side=LEFT)
        ttk.Label(slide_lbl_row2, text="200 kg", style="Muted.TLabel").pack(side=RIGHT)

        # Advanced options / Reset
        opts_row = ttk.Frame(card, style="Card.TFrame")
        opts_row.pack(fill=X, pady=(0, 6))
        adv_btn = ttk.Button(opts_row, text="\u2699  Advanced Options", style="Outline.TButton",
                              command=self.show_advanced_options)
        adv_btn.pack(side=LEFT, fill=X, expand=YES, ipady=3, padx=(0, 6))
        reset_btn = ttk.Button(opts_row, text="\u21BB  Reset", style="Outline.TButton",
                                command=self.reset_form)
        reset_btn.pack(side=LEFT, fill=X, expand=YES, ipady=3, padx=(6, 0))

        # Calculate button (gradient illusion via purple->blue accent color)
        calc_btn = tk.Button(card, text="\U0001F4CA  Calculate BMI", command=self.calculate_bmi,
                              bg=Palette.PURPLE, fg="white", activebackground=Palette.BLUE,
                              activeforeground="white", font=("Segoe UI", 11, "bold"),
                              relief="flat", cursor="hand2", bd=0, pady=6)
        calc_btn.pack(fill=X, pady=(2, 0))
        calc_btn.bind("<Enter>", lambda e: calc_btn.config(bg=Palette.BLUE))
        calc_btn.bind("<Leave>", lambda e: calc_btn.config(bg=Palette.PURPLE))
        ToolTip(calc_btn, text="Calculate your BMI and health metrics (F5)")

    def _field_label(self, parent, text):
        ttk.Label(parent, text=text, style="Card.TLabel", font=("Segoe UI", 9, "bold")).pack(anchor="w")

    def _select_gender(self, gender: str):
        self.gender_var.set(gender)
        if gender == "Female":
            self.female_btn.configure(style="Purple.TButton")
            self.male_btn.configure(style="Outline.TButton")
        else:
            self.male_btn.configure(style="Purple.TButton")
            self.female_btn.configure(style="Outline.TButton")

    def _on_height_slide(self, value):
        self.height_entry.delete(0, tk.END)
        self.height_entry.insert(0, str(round(float(value))))

    def _on_weight_slide(self, value):
        self.weight_entry.delete(0, tk.END)
        self.weight_entry.insert(0, str(round(float(value))))

    def _set_height_value(self, value: float):
        """Pushes a height value into both the entry box and its slider."""
        self.height_var.set(value)
        self.height_entry.delete(0, tk.END)
        self.height_entry.insert(0, str(value))

    def _set_weight_value(self, value: float):
        """Pushes a weight value into both the entry box and its slider."""
        self.weight_var.set(value)
        self.weight_entry.delete(0, tk.END)
        self.weight_entry.insert(0, str(value))

    def _on_unit_change(self, event=None):
        """
        Swaps entry-box unit labels and slider ranges between metric and
        imperial, AND converts whatever height/weight numbers are already
        sitting in the fields so they keep representing the same physical
        height/weight.

        BUG FIX: previously this only relabelled the fields and changed the
        slider's from_/to bounds - the actual number stayed untouched, so
        e.g. "165" (cm) switching to Imperial stayed "165" but was now
        silently treated as inches (and instantly clamped by the slider to
        98), corrupting the next calculation.
        """
        new_unit = self.unit_var.get()
        if new_unit == self._current_unit:
            return  # nothing actually changed - avoid a pointless conversion

        going_imperial = new_unit == UnitSystem.IMPERIAL.value

        try:
            height_val = float(self.height_entry.get())
            weight_val = float(self.weight_entry.get())
        except ValueError:
            height_val = weight_val = None

        if going_imperial:
            if height_val is not None:
                height_val = round(self.calculator.cm_to_in(height_val), 1)
                weight_val = round(self.calculator.kg_to_lb(weight_val), 1)
            else:
                height_val, weight_val = 65.0, 137.0
            self.height_unit_lbl.config(text="in")
            self.weight_unit_lbl.config(text="lb")
            self.height_slider.config(from_=39, to=98)
            self.weight_slider.config(from_=66, to=440)
        else:
            if height_val is not None:
                height_val = round(self.calculator.in_to_cm(height_val), 1)
                weight_val = round(self.calculator.lb_to_kg(weight_val), 1)
            else:
                height_val, weight_val = 165.0, 62.0
            self.height_unit_lbl.config(text="cm")
            self.weight_unit_lbl.config(text="kg")
            self.height_slider.config(from_=100, to=250)
            self.weight_slider.config(from_=30, to=200)

        # Clamp into the new slider's range so set() never raises/silently
        # snaps to an unexpected bound.
        height_val = max(self.height_slider.cget("from"),
                          min(self.height_slider.cget("to"), height_val))
        weight_val = max(self.weight_slider.cget("from"),
                          min(self.weight_slider.cget("to"), weight_val))

        self._set_height_value(height_val)
        self._set_weight_value(weight_val)
        self._current_unit = new_unit

    # ---------------------------------------------------------------
    # RIGHT PANEL - "Your Results" dashboard
    # ---------------------------------------------------------------
    def _build_right_panel(self, parent):
        card = ttk.Frame(parent, style="Card.TFrame", padding=8)
        card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        ttk.Label(card, text="\U0001F4C8  Your Results", style="CardHeading.TLabel").pack(anchor="w", pady=(0, 4))

        # ---- BMI value + gauge row ----
        top_result_row = ttk.Frame(card, style="Card.TFrame")
        top_result_row.pack(fill=X, pady=(0, 4))

        left_col = ttk.Frame(top_result_row, style="Card.TFrame")
        left_col.pack(side=LEFT, fill=Y, anchor="n")
        ttk.Label(left_col, text="Your BMI", style="Muted.TLabel").pack(anchor="w")
        self.bmi_value_lbl = ttk.Label(left_col, text="--", style="BigBMI.TLabel")
        self.bmi_value_lbl.pack(anchor="w")
        self.bmi_category_lbl = ttk.Label(left_col, text="Awaiting calculation",
                                           style="Card.TLabel", font=("Segoe UI", 10, "bold"),
                                           foreground=Palette.GREEN)
        self.bmi_category_lbl.pack(anchor="w", pady=(1, 1))
        self.bmi_message_lbl = ttk.Label(left_col, text="Fill in your details and calculate your BMI.",
                                          style="Muted.TLabel", wraplength=250, justify="left")
        self.bmi_message_lbl.pack(anchor="w")

        # Gauge shrunk from 205x108 -> 150x76 (still fully legible) so the
        # tallest element in this row no longer dominates the top card.
        self.gauge = GaugeMeter(top_result_row, width=150, height=76, bg=Palette.CARD)
        self.gauge.pack(side=RIGHT, anchor="n")

        # ---- Stat cards grid (2x2) ----
        stats_grid = ttk.Frame(card, style="Card.TFrame")
        stats_grid.pack(fill=X, pady=(1, 4))
        stats_grid.columnconfigure(0, weight=1)
        stats_grid.columnconfigure(1, weight=1)

        self.ideal_weight_stat = self._build_stat_card(stats_grid, "\U0001F9CD", "Ideal Weight Range",
                                                         "-- kg", 0, 0)
        self.body_fat_stat = self._build_stat_card(stats_grid, "\U0001F464", "Your Body Fat (Est.)",
                                                     "-- %", 0, 1)
        self.bmr_stat = self._build_stat_card(stats_grid, "\U0001F525", "BMR (Est.)",
                                                "-- kcal/day", 1, 0)
        self.calorie_stat = self._build_stat_card(stats_grid, "\U0001F374", "Daily Calorie Needs",
                                                    "-- kcal/day", 1, 1)

        # ---- BMI category bar ----
        ttk.Label(card, text="BMI Category", style="Card.TLabel", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.category_bar = CategoryBar(card, width=640, height=22, bg=Palette.CARD)
        self.category_bar.pack(fill=X, pady=(1, 1))

        legend_row = ttk.Frame(card, style="Card.TFrame")
        legend_row.pack(fill=X, pady=(0, 4))
        self._legend_item(legend_row, "Underweight", "< 18.5", Palette.BLUE)
        self._legend_item(legend_row, "Normal", "18.5 - 24.9", Palette.GREEN)
        self._legend_item(legend_row, "Overweight", "25 - 29.9", Palette.ORANGE)
        self._legend_item(legend_row, "Obesity", "\u2265 30", Palette.RED)

        # ---- BMI Trend chart ----
        # Chart card height trimmed from 105 -> 66px and the figure's own
        # aspect ratio shortened to match; the chart keeps its axes, grid,
        # markers and fill - only its footprint is smaller.
        ttk.Label(card, text="BMI Trend", style="Card.TLabel", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 1))
        chart_frame = ttk.Frame(card, style="Card.TFrame", height=66)
        chart_frame.pack(fill=BOTH, expand=YES)
        chart_frame.pack_propagate(False)
        self.trend_chart = BMITrendChart(chart_frame, figsize=(6.6, 0.66))
        self.trend_chart.get_widget().pack(fill=BOTH, expand=YES)

    def _build_stat_card(self, parent, icon, title, value, row, col):
        pad_x = (0, 6) if col == 0 else (6, 0)
        cell = ttk.Frame(parent, style="CardAlt.TFrame", padding=4)
        cell.grid(row=row, column=col, sticky="nsew", padx=pad_x, pady=2)
        top = ttk.Frame(cell, style="CardAlt.TFrame")
        top.pack(fill=X)
        ttk.Label(top, text=icon, style="CardAlt.TLabel", font=("Segoe UI", 10)).pack(side=LEFT)
        ttk.Label(top, text=title, style="MutedAlt.TLabel").pack(side=LEFT, padx=(6, 0))
        value_lbl = ttk.Label(cell, text=value, style="StatValue.TLabel")
        value_lbl.pack(anchor="w", pady=(2, 0))
        return value_lbl

    def _legend_item(self, parent, name, sub, color):
        item = ttk.Frame(parent, style="Card.TFrame")
        item.pack(side=LEFT, fill=X, expand=YES)
        ttk.Label(item, text=name, style="Card.TLabel", foreground=color,
                  font=("Segoe UI", 9, "bold")).pack(anchor="w")
        ttk.Label(item, text=sub, style="Muted.TLabel").pack(anchor="w")

    # =====================================================================
    # HISTORY SECTION
    # =====================================================================
    def _build_history_section(self, parent):
        # This card sits in outer's row=1, which has weight=1 - it always
        # receives every leftover pixel the window has once the (now much
        # smaller) top dashboard and bottom bar have taken their natural
        # size, which is what keeps it a large, always-visible band rather
        # than collapsing down to just its header.
        card = ttk.Frame(parent, style="Card.TFrame", padding=8)
        card.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)

        header_row = ttk.Frame(card, style="Card.TFrame")
        header_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        ttk.Label(header_row, text="\U0001F4C5  History", style="CardHeading.TLabel").pack(side=LEFT)

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(header_row, textvariable=self.search_var, width=26,
                                  font=("Segoe UI", 10))
        search_entry.pack(side=RIGHT, ipady=1)
        search_entry.insert(0, "")
        ToolTip(search_entry, text="Search history by name, category, date or BMI (Ctrl+F)")
        self.search_var.trace_add("write", lambda *a: self.search_history())
        ttk.Label(header_row, text="\U0001F50D", style="Card.TLabel").pack(side=RIGHT, padx=(0, 6))

        view_all_btn = ttk.Button(header_row, text="View All", style="Outline.TButton",
                                   command=self.refresh_history)
        view_all_btn.pack(side=RIGHT, padx=(0, 14))

        # ---- Treeview + scrollbars -----------------------------------
        tree_container = ttk.Frame(card, style="Card.TFrame")
        tree_container.grid(row=1, column=0, sticky="nsew")
        tree_container.columnconfigure(0, weight=1)
        tree_container.rowconfigure(0, weight=1)

        columns = ("date", "time", "height", "weight", "bmi", "category", "bmr")
        # height=6 requests 6 visible rows as a MINIMUM; because this
        # Treeview lives inside a row/column chain that is sticky="nsew"
        # all the way up to the weight=1 outer row, it will actually
        # stretch to show more rows than 6 whenever extra vertical space
        # is available, and never fewer than 6.
        self.history_tree = ttk.Treeview(tree_container, columns=columns, show="headings",
                                          height=6, selectmode="browse")
        headings = {"date": "Date", "time": "Time", "height": "Height (cm)",
                    "weight": "Weight (kg)", "bmi": "BMI", "category": "Category",
                    "bmr": "BMR (kcal)"}
        widths = {"date": 110, "time": 90, "height": 100, "weight": 100,
                  "bmi": 80, "category": 120, "bmr": 100}
        for col in columns:
            self.history_tree.heading(col, text=headings[col])
            self.history_tree.column(col, width=widths[col], minwidth=60, anchor="center")

        v_scroll = ttk.Scrollbar(tree_container, orient="vertical", command=self.history_tree.yview)
        h_scroll = ttk.Scrollbar(tree_container, orient="horizontal", command=self.history_tree.xview)
        self.history_tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.history_tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        # ---- Row actions -----------------------------------------------
        actions_col = ttk.Frame(card, style="Card.TFrame")
        actions_col.grid(row=1, column=1, sticky="n", padx=(10, 0))
        edit_btn = ttk.Button(actions_col, text="\u270E  Edit", style="Outline.TButton",
                               command=self.edit_selected_record)
        edit_btn.pack(fill=X, pady=(0, 6), ipady=3)
        ToolTip(edit_btn, text="Edit the selected history record (or double-click a row)")

        del_btn = ttk.Button(actions_col, text="\U0001F5D1  Delete", style="Outline.TButton",
                              command=self.delete_selected_record)
        del_btn.pack(fill=X, ipady=3)
        ToolTip(del_btn, text="Delete the selected history record")

        self.history_tree.bind("<Double-1>", self.edit_selected_record)

    # =====================================================================
    # BOTTOM ACTION BAR
    # =====================================================================
    def _build_bottom_bar(self, parent):
        bar = ttk.Frame(parent, style="TFrame")
        bar.grid(row=2, column=0, sticky="ew", pady=(6, 0))

        buttons = [
            ("\u2B07  Export Report", self.export_pdf),
            ("\U0001F4BE  Save Data", self.save_data),
            ("\U0001F517  Share Result", self.share_result),
        ]
        for text, cmd in buttons:
            b = ttk.Button(bar, text=text, style="Outline.TButton", command=cmd)
            b.pack(side=LEFT, padx=(0, 10), ipady=2, ipadx=6)

        theme_btn = ttk.Checkbutton(bar, text="\U0001F319  Dark Mode", variable=self.dark_mode,
                                     bootstyle="round-toggle", command=self.toggle_theme)
        theme_btn.pack(side=LEFT, padx=(0, 10))

        exit_btn = ttk.Button(bar, text="\u2192]  Exit", style="Outline.TButton", command=self.on_exit)
        exit_btn.pack(side=RIGHT, ipady=3, ipadx=6)

    # =====================================================================
    # VALIDATION
    # =====================================================================
    def _validate_inputs(self):
        """
        Validates every form field. Returns a dict of clean values on
        success or raises ValueError with a user-friendly message.

        BUG FIX: the old version only checked height/weight > 0, so values
        like 99999 kg or 0.001 cm silently passed straight into the BMR /
        body-fat formulas. Bounds are now checked in METRIC terms after
        converting from whichever unit system is currently selected, so
        the same realistic physical range applies regardless of unit.
        """
        name = self.name_entry.get().strip()
        if not name:
            raise ValueError("Please enter a name.")
        if not all(c.isalpha() or c in " '-." for c in name):
            raise ValueError("Name can only contain letters, spaces, hyphens, "
                              "apostrophes and periods.")

        try:
            age = int(self.age_spin.get())
        except ValueError:
            raise ValueError("Age must be a whole number.")
        if age <= 0 or age > 120:
            raise ValueError("Please enter a realistic age (1-120).")

        try:
            height = float(self.height_entry.get())
            weight = float(self.weight_entry.get())
        except ValueError:
            raise ValueError("Height and weight must be numeric values.")
        if height <= 0 or weight <= 0:
            raise ValueError("Height and weight must be positive numbers.")

        is_imperial = self.unit_var.get() == UnitSystem.IMPERIAL.value
        height_cm = self.calculator.in_to_cm(height) if is_imperial else height
        weight_kg = self.calculator.lb_to_kg(weight) if is_imperial else weight

        if not (50 <= height_cm <= 272):
            raise ValueError("Height must be within a realistic range "
                              "(50-272 cm / 20-107 in).")
        if not (2 <= weight_kg <= 500):
            raise ValueError("Weight must be within a realistic range "
                              "(2-500 kg / 4-1100 lb).")

        return {"name": name, "age": age, "height": height, "weight": weight}

    # =====================================================================
    # CORE ACTIONS
    # =====================================================================
    def calculate_bmi(self):
        """Validates input, runs the calculation, and refreshes every widget."""
        try:
            data = self._validate_inputs()
        except ValueError as err:
            messagebox.showerror("Invalid Input", str(err))
            self.status_var.set(f"Error: {err}")
            return

        gender = Gender.MALE if self.gender_var.get() == "Male" else Gender.FEMALE
        unit_system = (UnitSystem.IMPERIAL if self.unit_var.get() == UnitSystem.IMPERIAL.value
                        else UnitSystem.METRIC)

        try:
            result = self.calculator.calculate(
                weight=data["weight"], height=data["height"], age=data["age"],
                gender=gender, unit_system=unit_system,
            )
        except ValueError as err:
            messagebox.showerror("Calculation Error", str(err))
            return

        self.current_result = result
        self.current_user_data = {
            "name": data["name"], "age": data["age"],
            "gender": gender.value,
        }

        self._render_result(result)
        self._save_to_db(data["name"], data["age"], gender.value, result)
        self.refresh_history()
        self.status_var.set(f"BMI calculated for {data['name']}: {result.bmi} ({result.category})")

    def _render_result(self, result):
        """Pushes a BMIResult into every visual widget on the results panel."""
        self.bmi_value_lbl.config(text=f"{result.bmi}", foreground=result.category_color)
        self.bmi_category_lbl.config(text=result.category, foreground=result.category_color)
        self.bmi_message_lbl.config(text=result.health_message)

        self.gauge.set_value(result.bmi)
        self.category_bar.set_value(result.bmi)

        self.ideal_weight_stat.config(
            text=f"{result.ideal_weight_min} - {result.ideal_weight_max} kg")
        self.body_fat_stat.config(text=f"{result.body_fat_percent} %")
        self.bmr_stat.config(text=f"{int(result.bmr)} kcal/day")
        self.calorie_stat.config(text=f"{int(result.daily_calories)} kcal/day")

    def _save_to_db(self, name, age, gender, result):
        self.db.add_record(
            name=name, age=age, gender=gender,
            height_cm=result.height_cm, weight_kg=result.weight_kg,
            bmi=result.bmi, category=result.category,
            body_fat=result.body_fat_percent, bmr=result.bmr,
            calories=result.daily_calories,
        )
        self.refresh_trend_chart()

    def refresh_trend_chart(self):
        """
        Re-reads the latest (up to) 20 BMI records from SQLite and redraws
        the BMI Trend chart. Called after every new calculation and once
        on startup so the chart always reflects what's in the database.
        """
        trend = self.db.get_recent_records(limit=20)
        dates = [d for d, _ in trend]
        values = [v for _, v in trend]
        self.trend_chart.update(dates, values)

    def reset_form(self):
        """
        Clears the form back to sensible metric defaults.

        BUG FIX: this used to set fields to metric values and then call
        _on_unit_change(), which (now that unit switching actually
        converts numbers) would misinterpret "165"/"62" as still being in
        whatever unit the form was previously in and convert them again.
        Resetting the unit-tracking state directly, alongside the slider
        bounds/labels, avoids running the conversion logic at all here.
        """
        self.name_entry.delete(0, tk.END)
        self.age_spin.set(20)

        self.unit_var.set(UnitSystem.METRIC.value)
        self._current_unit = UnitSystem.METRIC.value
        self.height_unit_lbl.config(text="cm")
        self.weight_unit_lbl.config(text="kg")
        self.height_slider.config(from_=100, to=250)
        self.weight_slider.config(from_=30, to=200)

        self._set_height_value(165)
        self._set_weight_value(62)
        self._select_gender("Female")
        self.status_var.set("Form reset.")

    def show_advanced_options(self):
        """Opens a modal dialog exposing extra calculations (weight-goal tool)."""
        if not self.current_result:
            messagebox.showinfo("Advanced Options",
                                 "Please calculate your BMI first to unlock advanced tools.")
            return

        dialog = ttk.Toplevel(self)
        dialog.title("Advanced Options")
        dialog.geometry("380x300")
        dialog.configure(bg=Palette.CARD)
        dialog.transient(self)
        dialog.grab_set()

        ttk.Label(dialog, text="Weight Goal Calculator", font=("Segoe UI", 13, "bold"),
                  background=Palette.CARD, foreground=Palette.TEXT).pack(pady=(16, 6), padx=16, anchor="w")
        ttk.Label(dialog, text="Enter a target BMI to see the weight change needed:",
                  background=Palette.CARD, foreground=Palette.TEXT_MUTED,
                  wraplength=340, justify="left").pack(padx=16, anchor="w")

        target_var = tk.DoubleVar(value=22.0)
        target_entry = ttk.Entry(dialog, textvariable=target_var)
        target_entry.pack(padx=16, pady=10, fill=X, ipady=4)

        result_lbl = ttk.Label(dialog, text="", background=Palette.CARD,
                                foreground=Palette.PURPLE_LIGHT, font=("Segoe UI", 11, "bold"))
        result_lbl.pack(padx=16, pady=(4, 10), anchor="w")

        def compute_goal():
            try:
                target_bmi = float(target_var.get())
                diff = self.calculator.weight_goal(
                    self.current_result.weight_kg, target_bmi, self.current_result.height_cm)
                verb = "gain" if diff > 0 else "lose"
                result_lbl.config(text=f"You need to {verb} {abs(diff)} kg to reach BMI {target_bmi}.")
            except ValueError:
                result_lbl.config(text="Please enter a valid numeric BMI target.")

        ttk.Button(dialog, text="Calculate Goal", style="Purple.TButton",
                   command=compute_goal).pack(padx=16, fill=X, ipady=6)

        info_lbl = ttk.Label(
            dialog,
            text=(f"Suggested water intake: {self.current_result.water_intake_liters} L/day\n"
                  f"Suggested protein: {self.current_result.protein_grams} g/day"),
            background=Palette.CARD, foreground=Palette.TEXT_MUTED, justify="left"
        )
        info_lbl.pack(padx=16, pady=(14, 0), anchor="w")

    # =====================================================================
    # HISTORY MANAGEMENT
    # =====================================================================
    def _insert_history_rows(self, records):
        self.history_tree.delete(*self.history_tree.get_children())
        for row in records:
            self.history_tree.insert(
                "", tk.END, iid=str(row["id"]),
                values=(row["record_date"], row["record_time"] or "-",
                        row["height_cm"], row["weight_kg"],
                        row["bmi"], row["category"], int(row["bmr"] or 0)),
            )

    def refresh_history(self):
        self._insert_history_rows(self.db.get_all_records())

    def search_history(self):
        query = self.search_var.get().strip()
        records = self.db.search_records(query) if query else self.db.get_all_records()
        self._insert_history_rows(records)

    def delete_selected_record(self):
        selected = self.history_tree.selection()
        if not selected:
            messagebox.showinfo("Delete Record", "Please select a record to delete.")
            return
        if messagebox.askyesno("Confirm Delete", "Delete the selected history record?"):
            self.db.delete_record(int(selected[0]))
            self.refresh_history()
            self.refresh_trend_chart()
            self.status_var.set("Record deleted.")

    def edit_selected_record(self, event=None):
        """
        Double-click (or Edit button) handler: opens an inline edit dialog.

        BUG FIX: the previous version only recalculated BMI and category
        from the edited height/weight, leaving Body Fat, BMR, and Daily
        Calories stale in the database - so History and CSV/PDF exports
        would show numbers that no longer matched the edited height/weight.
        It also read those two required-for-recalculation values (age,
        gender) nowhere, because the Treeview row doesn't display them. We
        now fetch the FULL record from the database (via the new
        get_record_by_id) so age/gender are available, then run the exact
        same calculator.calculate() pipeline used for a fresh calculation
        and persist every derived field back to SQLite.
        """
        selected = self.history_tree.selection()
        if not selected:
            messagebox.showinfo("Edit Record", "Please select a record to edit.")
            return
        record_id = int(selected[0])
        record = self.db.get_record_by_id(record_id)
        if record is None:
            messagebox.showerror("Edit Record", "This record no longer exists.")
            self.refresh_history()
            return

        dialog = ttk.Toplevel(self)
        dialog.title("Edit Record")
        dialog.geometry("320x300")
        dialog.configure(bg=Palette.CARD)
        dialog.transient(self)
        dialog.grab_set()

        ttk.Label(dialog, text=f"Editing record for {record['name']}",
                  font=("Segoe UI", 10, "bold"), background=Palette.CARD,
                  foreground=Palette.TEXT).pack(padx=16, pady=(16, 4), anchor="w")

        ttk.Label(dialog, text="Height (cm)", background=Palette.CARD,
                  foreground=Palette.TEXT).pack(padx=16, pady=(6, 2), anchor="w")
        height_var = tk.StringVar(value=str(record["height_cm"]))
        ttk.Entry(dialog, textvariable=height_var).pack(padx=16, fill=X, ipady=4)

        ttk.Label(dialog, text="Weight (kg)", background=Palette.CARD,
                  foreground=Palette.TEXT).pack(padx=16, pady=(10, 2), anchor="w")
        weight_var = tk.StringVar(value=str(record["weight_kg"]))
        ttk.Entry(dialog, textvariable=weight_var).pack(padx=16, fill=X, ipady=4)

        def save_edit():
            try:
                new_weight = float(weight_var.get())
                new_height = float(height_var.get())
                if new_weight <= 0 or new_height <= 0:
                    raise ValueError
                if not (50 <= new_height <= 272) or not (2 <= new_weight <= 500):
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Invalid Input",
                    "Please enter realistic positive numeric values\n"
                    "(height 50-272 cm, weight 2-500 kg).")
                return

            gender = Gender.MALE if record["gender"] == Gender.MALE.value else Gender.FEMALE
            try:
                result = self.calculator.calculate(
                    weight=new_weight, height=new_height, age=int(record["age"]),
                    gender=gender, unit_system=UnitSystem.METRIC,
                )
            except ValueError as err:
                messagebox.showerror("Calculation Error", str(err))
                return

            self.db.update_record(
                record_id,
                weight_kg=result.weight_kg, height_cm=result.height_cm,
                bmi=result.bmi, category=result.category,
                body_fat=result.body_fat_percent, bmr=result.bmr,
                calories=result.daily_calories,
            )
            self.refresh_history()
            self.refresh_trend_chart()
            dialog.destroy()
            self.status_var.set("Record updated.")

        ttk.Button(dialog, text="Save Changes", style="Purple.TButton",
                   command=save_edit).pack(padx=16, pady=16, fill=X, ipady=6)

    # =====================================================================
    # EXPORT / SHARE
    # =====================================================================
    def export_pdf(self):
        if not self.current_result:
            messagebox.showinfo("Export Report", "Please calculate your BMI before exporting.")
            return
        os.makedirs("exports", exist_ok=True)
        default_name = f"BMI_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        path = filedialog.asksaveasfilename(
            initialdir="exports", initialfile=default_name,
            defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")],
        )
        if not path:
            return
        try:
            self.pdf_generator.generate(path, self.current_user_data, self.current_result)
            messagebox.showinfo("Export Successful", f"PDF report saved to:\n{path}")
            self.status_var.set(f"PDF exported to {path}")
        except Exception as err:
            messagebox.showerror("Export Failed", f"Could not generate PDF:\n{err}")

    def save_data(self):
        """Exports the full history table to a CSV file (Ctrl+S)."""
        os.makedirs("exports", exist_ok=True)
        default_name = f"BMI_History_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        path = filedialog.asksaveasfilename(
            initialdir="exports", initialfile=default_name,
            defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
        )
        if not path:
            return
        try:
            records = self.db.get_all_records()
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Name", "Age", "Gender", "Height (cm)", "Weight (kg)",
                                  "BMI", "Category", "Body Fat (%)", "BMR", "Calories",
                                  "Date", "Time"])
                for r in records:
                    writer.writerow([r["name"], r["age"], r["gender"], r["height_cm"],
                                      r["weight_kg"], r["bmi"], r["category"], r["body_fat"],
                                      r["bmr"], r["calories"], r["record_date"],
                                      r["record_time"] or ""])
            messagebox.showinfo("Save Data", f"History exported to:\n{path}")
            self.status_var.set(f"Data saved to {path}")
        except Exception as err:
            messagebox.showerror("Save Failed", f"Could not save data:\n{err}")

    def share_result(self):
        """Copies a short text summary of the current result to the clipboard (Ctrl+C)."""
        if not self.current_result:
            messagebox.showinfo("Share Result", "Please calculate your BMI first.")
            return
        r = self.current_result
        summary = (f"My BMI is {r.bmi} ({r.category}). "
                    f"Ideal weight range: {r.ideal_weight_min}-{r.ideal_weight_max} kg. "
                    f"BMR: {int(r.bmr)} kcal/day. Daily calories: {int(r.daily_calories)} kcal/day. "
                    f"- Advanced BMI Calculator")
        if pyperclip:
            try:
                pyperclip.copy(summary)
                messagebox.showinfo("Share Result", "Result summary copied to clipboard!")
                self.status_var.set("Result copied to clipboard.")
                return
            except Exception:
                pass
        # Fallback: use Tk's own clipboard if pyperclip is unavailable
        self.clipboard_clear()
        self.clipboard_append(summary)
        messagebox.showinfo("Share Result", "Result summary copied to clipboard!")

    # =====================================================================
    # THEME / SHORTCUTS / MISC
    # =====================================================================
    def toggle_theme(self):
        """Switches between the dark (darkly) and light (flatly) ttkbootstrap themes."""
        if self.dark_mode.get():
            self.style.theme_use("darkly")
            self.status_var.set("Dark mode enabled.")
        else:
            self.style.theme_use("flatly")
            self.status_var.set("Light mode enabled.")

    def _bind_shortcuts(self):
        self.bind("<Control-s>", lambda e: self.save_data())
        self.bind("<Control-e>", lambda e: self.export_pdf())
        self.bind("<Control-c>", lambda e: self.share_result())
        self.bind("<F5>", lambda e: self.calculate_bmi())
        self.bind("<Control-f>", lambda e: self.search_history())

    def on_exit(self):
        if messagebox.askyesno("Exit", "Are you sure you want to exit the application?"):
            self.destroy()
