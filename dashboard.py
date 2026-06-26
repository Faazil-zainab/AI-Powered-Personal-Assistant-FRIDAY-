"""dashboard.py
Jarvis-style dashboard control panel for FRIDAY assistant.
"""

import customtkinter as ctk

from automation import open_chrome, open_vscode, take_screenshot
from widgets import SystemInfoWidget


class FridayDashboard(ctk.CTk):
    """Standalone dashboard window with quick assistant controls."""

    def __init__(self):
        super().__init__()
        self.title("FRIDAY Dashboard")
        self.geometry("480x430")
        self.minsize(420, 360)
        self.attributes("-topmost", True)

        self._build_ui()

    def _build_ui(self):
        """Build dashboard widgets."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkLabel(
            self,
            text="FRIDAY Control Panel",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        header.grid(row=0, column=0, padx=14, pady=(14, 8), sticky="w")

        controls = ctk.CTkFrame(self, corner_radius=12)
        controls.grid(row=1, column=0, padx=14, pady=8, sticky="ew")
        controls.grid_columnconfigure((0, 1, 2), weight=1)

        chrome_btn = ctk.CTkButton(
            controls,
            text="Open Chrome",
            command=lambda: self._run_action(open_chrome),
        )
        chrome_btn.grid(row=0, column=0, padx=8, pady=10, sticky="ew")

        vscode_btn = ctk.CTkButton(
            controls,
            text="Open VS Code",
            command=lambda: self._run_action(open_vscode),
        )
        vscode_btn.grid(row=0, column=1, padx=8, pady=10, sticky="ew")

        screenshot_btn = ctk.CTkButton(
            controls,
            text="Take Screenshot",
            command=lambda: self._run_action(take_screenshot),
        )
        screenshot_btn.grid(row=0, column=2, padx=8, pady=10, sticky="ew")

        self.result_label = ctk.CTkLabel(
            self,
            text="FRIDAY Ready",
            justify="left",
            wraplength=430,
        )
        self.result_label.grid(row=2, column=0, padx=14, pady=(4, 8), sticky="nw")

        self.system_widget = SystemInfoWidget(self)
        self.system_widget.grid(row=3, column=0, padx=14, pady=(0, 14), sticky="nsew")
        self.system_widget.start()

    def _run_action(self, action):
        """Execute dashboard button action and display result."""
        try:
            result = action()
            self.result_label.configure(text=result)
        except Exception:
            self.result_label.configure(text="Action failed. Please try again.")


def launch_dashboard() -> None:
    """Launch the standalone FRIDAY dashboard app."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    app = FridayDashboard()
    app.mainloop()


if __name__ == "__main__":
    launch_dashboard()
