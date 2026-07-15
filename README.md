# Advanced BMI Calculator

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)

A professional, desktop BMI (Body Mass Index) health dashboard built with
Python and Tkinter/ttkbootstrap. Designed to look and feel like a modern
SaaS analytics product — dark theme, rounded cards, gradient buttons, a
custom-drawn gauge meter, and a live trend chart — while running as a
fully native, offline desktop application.

<p align="center">
  <img src="assets/logo.png" width="96" alt="Advanced BMI Calculator logo">
</p>

---

## Project Overview

This project was built as a resume-quality portfolio piece demonstrating:

- Clean, modular **Object-Oriented Python** architecture (Model / View / Persistence separation)
- A polished, custom-themed **Tkinter + ttkbootstrap** desktop UI
- Real health-science formulas (Mifflin-St Jeor BMR, Deurenberg body-fat estimate, WHO BMI categories)
- **SQLite** persistence with full CRUD history management
- **Matplotlib** data visualisation embedded directly in the Tkinter window
- **ReportLab** PDF report generation
- CSV export, clipboard sharing, keyboard shortcuts, and a splash screen

---

## Features

- 📊 Instant BMI calculation with animated needle gauge and category color bar
- 🚻 Metric & Imperial unit support (auto-converts height/weight sliders and entries)
- 🎚️ Interactive height & weight sliders synced with entry boxes
- 🧮 Ideal weight range, estimated body fat %, BMR, and daily calorie needs
- 💧 Water intake and protein requirement suggestions
- 🎯 Weight-goal calculator (Advanced Options dialog)
- 📈 Per-user BMI trend chart, generated live from SQLite history
- 🗂️ Sortable, searchable, editable, deletable history table (double-click to edit)
- 🧾 One-click professional PDF report export (ReportLab)
- 💾 Full history export to CSV
- 🔗 "Share Result" — copies a text summary to the clipboard
- 🌗 Dark / Light mode toggle
- ⌨️ Keyboard shortcuts: `Ctrl+S` save data, `Ctrl+E` export PDF, `Ctrl+C` share, `F5` calculate, `Ctrl+F` search
- ✅ Full input validation (name, age, height, weight) with friendly error dialogs
- 🖼️ Branded splash screen with animated loading bar
- 🔁 Resizable window with a sensible minimum size
- 🧰 Status bar and tooltips throughout

---

## Screenshots

> Screenshots aren't included in this repo yet since it's a desktop Tkinter
> app (nothing to render headlessly in CI). After you run the app locally,
> drop your own screenshots into an `assets/screenshots/` folder and embed
> them here, for example:
>
> ```markdown
> ![Dashboard](assets/screenshots/dashboard.png)
> ![History & Search](assets/screenshots/history.png)
> ![PDF Report](assets/screenshots/pdf_report.png)
> ```

---

## Folder Structure

```
Advanced_BMI_Calculator/
├── main.py                # Entry point - splash screen + app launch
├── ui.py                  # Main dashboard UI (ttkbootstrap)
├── widgets.py             # Custom canvas widgets (gauge meter, category bar)
├── calculator.py          # Pure BMI / health formula engine (no UI code)
├── database.py            # SQLite persistence layer
├── charts.py              # Matplotlib BMI trend chart
├── pdf_report.py          # ReportLab PDF report generator
├── requirements.txt
├── .gitignore
├── README.md
├── assets/
│   ├── icon.ico           # Window / taskbar icon
│   └── logo.png           # Splash screen + PDF report logo
├── database/
│   ├── .gitkeep
│   └── bmi_history.db     # Created automatically on first run (git-ignored)
└── exports/
    ├── .gitkeep
    └── *.pdf / *.csv      # User-generated reports (git-ignored)
```

---

## Installation

### 1. Requirements
- Python 3.12+
- Windows / macOS / Linux (Tk must be available - on Linux install `python3-tk`
  via your package manager, e.g. `sudo apt install python3-tk`)

### 2. Clone / copy the project folder, then install dependencies

```bash
cd Advanced_BMI_Calculator
pip install -r requirements.txt
```

### 3. Required Libraries

| Library | Purpose |
|---|---|
| `ttkbootstrap` | Modern themed Tkinter widgets (dark theme, toggles, sliders) |
| `Pillow` | Logo / icon image handling |
| `matplotlib` | BMI trend chart, embedded in the Tk window |
| `reportlab` | PDF report generation |
| `pyperclip` | Clipboard access for the "Share Result" feature |

*(`tkinter` and `sqlite3` ship with the Python standard library and do not need to be installed separately.)*

### 4. Run the application

```bash
python main.py
```

The app opens with a short splash screen, then launches directly into the
main dashboard.

---

## How to Use

1. Enter your **Name**, select **Gender**, and set your **Age**.
2. Choose **Metric** or **Imperial** units.
3. Set your **Height** and **Weight** using the entry boxes or sliders.
4. Click **Calculate BMI** (or press `F5`).
5. View your BMI, category, gauge meter, and full set of health metrics.
6. Use **Advanced Options** to run the weight-goal calculator.
7. Every calculation is automatically saved to your **History**.
8. Export a PDF report, save your full history as CSV, or share a quick
   text summary — all from the bottom action bar.

---

## Future Improvements

- Multi-user profile switching with saved avatars
- Cloud sync / account login for cross-device history
- Additional body-composition metrics (waist-to-hip ratio, visceral fat estimate)
- Mobile companion app with shared SQLite/REST backend
- Localization (multi-language UI)
- Custom theming (color picker for accent color)
- Export trend chart as a standalone image
- Notification reminders for periodic re-measurement

---

## Disclaimer

This application provides estimated health metrics for informational
purposes only and is **not** a substitute for professional medical advice,
diagnosis, or treatment.

---

## License

This project is licensed under the [MIT License](LICENSE).
