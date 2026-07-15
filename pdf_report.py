"""
pdf_report.py
-------------
Generates a single-page PDF health report from a BMI calculation,
styled to loosely echo the dark purple/teal branding of the desktop
dashboard.

NOTE: this file was missing from the project entirely. Since ui.py does
`from pdf_report import PDFReportGenerator`, its absence caused an
ImportError the moment the app started - meaning the whole window
(History, charts, everything) never rendered at all. This is a fresh,
complete implementation of the class matching the interface ui.py
already expects: `PDFReportGenerator(logo_path=...)` with a
`.generate(path, user_data, result)` method.

This module has no Tkinter dependency by design - it only needs a plain
`user_data` dict and a `calculator.BMIResult`, so it stays reusable
outside the GUI (CLI export, batch reporting, etc).

Requires the `reportlab` package: pip install reportlab
"""

import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth


# Palette mirrors ui.Palette so exported reports feel visually consistent
# with the live dashboard. Duplicated (rather than imported from ui.py)
# to keep this module free of any Tkinter/UI dependency.
BG = HexColor("#10121C")
CARD = HexColor("#1B1E30")
CARD_ALT = HexColor("#20233A")
TEXT = HexColor("#E7E9F5")
TEXT_MUTED = HexColor("#8A8FA6")


class PDFReportGenerator:
    """Builds a branded, single-page PDF health report for one BMI result."""

    PAGE_W, PAGE_H = A4

    def __init__(self, logo_path: str = None):
        self.logo_path = logo_path

    # ------------------------------------------------------------------
    def generate(self, path: str, user_data: dict, result) -> None:
        """
        Renders `result` (a calculator.BMIResult) plus `user_data`
        (name/age/gender) to a PDF file at `path`. Raises whatever
        reportlab raises on an invalid path so callers (ui.py's
        export_pdf) can surface a friendly error message.
        """
        c = canvas.Canvas(path, pagesize=A4)
        self._draw_background(c)
        self._draw_header(c, user_data)
        self._draw_bmi_block(c, result)
        self._draw_stats_grid(c, result)
        self._draw_footer(c)
        c.showPage()
        c.save()

    # ------------------------------------------------------------------
    def _draw_background(self, c):
        c.setFillColor(BG)
        c.rect(0, 0, self.PAGE_W, self.PAGE_H, fill=1, stroke=0)

    def _draw_header(self, c, user_data):
        c.setFillColor(CARD)
        c.roundRect(15 * mm, self.PAGE_H - 45 * mm, self.PAGE_W - 30 * mm,
                    30 * mm, 4, fill=1, stroke=0)

        text_x = 20 * mm
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                c.drawImage(self.logo_path, 20 * mm, self.PAGE_H - 40 * mm,
                            width=18 * mm, height=18 * mm, mask="auto")
                text_x = 42 * mm
            except Exception:
                text_x = 20 * mm

        c.setFillColor(TEXT)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(text_x, self.PAGE_H - 25 * mm,
                     "Advanced BMI Calculator - Health Report")

        c.setFont("Helvetica", 9)
        c.setFillColor(TEXT_MUTED)
        generated = datetime.now().strftime("%d %b %Y, %I:%M %p")
        c.drawString(text_x, self.PAGE_H - 31 * mm, f"Generated on {generated}")

        name = user_data.get("name", "-")
        age = user_data.get("age", "-")
        gender = user_data.get("gender", "-")
        c.setFillColor(TEXT)
        c.setFont("Helvetica", 10)
        c.drawString(text_x, self.PAGE_H - 39 * mm,
                     f"Name: {name}    Age: {age}    Gender: {gender}")

    def _draw_bmi_block(self, c, result):
        top = self.PAGE_H - 55 * mm
        c.setFillColor(CARD)
        c.roundRect(15 * mm, top - 35 * mm, self.PAGE_W - 30 * mm, 35 * mm,
                    4, fill=1, stroke=0)

        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica", 9)
        c.drawString(22 * mm, top - 10 * mm, "Your BMI")

        c.setFillColor(HexColor(result.category_color))
        c.setFont("Helvetica-Bold", 30)
        c.drawString(22 * mm, top - 24 * mm, f"{result.bmi}")

        c.setFillColor(TEXT)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(65 * mm, top - 20 * mm, result.category)

        c.setFillColor(TEXT_MUTED)
        self._wrapped_text(c, result.health_message, 65 * mm, top - 27 * mm,
                            max_width=110 * mm, font_size=9)

    def _draw_stats_grid(self, c, result):
        top = self.PAGE_H - 95 * mm
        stats = [
            ("Ideal Weight Range", f"{result.ideal_weight_min} - {result.ideal_weight_max} kg"),
            ("Body Fat (Est.)", f"{result.body_fat_percent} %"),
            ("BMR (Est.)", f"{int(result.bmr)} kcal/day"),
            ("Daily Calorie Needs", f"{int(result.daily_calories)} kcal/day"),
            ("Water Intake", f"{result.water_intake_liters} L/day"),
            ("Protein Intake", f"{result.protein_grams} g/day"),
        ]
        col_w = (self.PAGE_W - 30 * mm - 10 * mm) / 2
        row_h = 22 * mm
        for i, (label, value) in enumerate(stats):
            row, col = divmod(i, 2)
            x = 15 * mm + col * (col_w + 10 * mm)
            y = top - row * (row_h + 5 * mm)
            c.setFillColor(CARD_ALT)
            c.roundRect(x, y - row_h, col_w, row_h, 3, fill=1, stroke=0)
            c.setFillColor(TEXT_MUTED)
            c.setFont("Helvetica", 8)
            c.drawString(x + 6 * mm, y - 8 * mm, label)
            c.setFillColor(TEXT)
            c.setFont("Helvetica-Bold", 12)
            c.drawString(x + 6 * mm, y - 16 * mm, value)

    def _draw_footer(self, c):
        c.setFillColor(TEXT_MUTED)
        c.setFont("Helvetica-Oblique", 8)
        c.drawCentredString(
            self.PAGE_W / 2, 12 * mm,
            "This report is generated for informational purposes only and "
            "is not a substitute for professional medical advice.")

    def _wrapped_text(self, c, text, x, y, max_width, font_size=9, leading=11):
        """Minimal word-wrap helper so health messages fit inside their box."""
        words = text.split()
        lines = []
        line = ""
        for word in words:
            trial = f"{line} {word}".strip()
            if stringWidth(trial, "Helvetica", font_size) <= max_width:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)

        c.setFont("Helvetica", font_size)
        for i, ln in enumerate(lines[:3]):
            c.drawString(x, y - i * leading, ln)
