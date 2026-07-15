"""
main.py
-------
Application entry point.

Run with:  python main.py

Shows a brief branded splash screen while the main dashboard (ui.py)
initialises, then hands control over to the BMIApp main loop.
"""

import os
import tkinter as tk
from ui import BMIApp, Palette


class SplashScreen(tk.Toplevel):
    """A small, borderless splash window shown for ~1.5s on startup."""

    def __init__(self, master):
        super().__init__(master)
        self.overrideredirect(True)  # Borderless window
        width, height = 420, 260
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.configure(bg=Palette.BG)

        container = tk.Frame(self, bg=Palette.CARD, highlightbackground=Palette.PURPLE,
                              highlightthickness=2)
        container.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        logo_path = os.path.join("assets", "logo.png")
        if os.path.exists(logo_path):
            try:
                from PIL import Image, ImageTk
                img = Image.open(logo_path).resize((72, 72))
                self._logo_img = ImageTk.PhotoImage(img)
                tk.Label(container, image=self._logo_img, bg=Palette.CARD).pack(pady=(30, 10))
            except Exception:
                tk.Label(container, text="\U0001F4CA", font=("Segoe UI", 42),
                         bg=Palette.CARD, fg=Palette.PURPLE).pack(pady=(30, 10))
        else:
            tk.Label(container, text="\U0001F4CA", font=("Segoe UI", 42),
                     bg=Palette.CARD, fg=Palette.PURPLE).pack(pady=(30, 10))

        tk.Label(container, text="Advanced BMI Calculator", font=("Segoe UI", 15, "bold"),
                 bg=Palette.CARD, fg=Palette.TEXT).pack()
        tk.Label(container, text="Loading your health dashboard...", font=("Segoe UI", 9),
                 bg=Palette.CARD, fg=Palette.TEXT_MUTED).pack(pady=(6, 0))

        progress = tk.Canvas(container, width=260, height=6, bg=Palette.CARD_ALT,
                              highlightthickness=0)
        progress.pack(pady=(24, 0))
        bar = progress.create_rectangle(0, 0, 0, 6, fill=Palette.PURPLE, width=0)
        self._animate_progress(progress, bar, 0)

    def _animate_progress(self, canvas, bar, width):
        """Simple linear progress-bar animation while the app loads."""
        if width <= 260:
            canvas.coords(bar, 0, 0, width, 6)
            self.after(15, lambda: self._animate_progress(canvas, bar, width + 6))


def main():
    """Boots the splash screen, then launches the main BMIApp window."""
    app = BMIApp()
    app.withdraw()  # Hide main window until splash finishes

    splash = SplashScreen(app)

    def launch_main():
        splash.destroy()
        app.deiconify()
        app.lift()
        app.focus_force()

    app.after(1600, launch_main)
    app.mainloop()


if __name__ == "__main__":
    main()
