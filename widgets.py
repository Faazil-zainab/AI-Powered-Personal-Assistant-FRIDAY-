"""widgets.py
Reusable CustomTkinter widgets for FRIDAY dashboard surfaces.
"""

import customtkinter as ctk

from status import get_system_metrics


def create_card(parent, title: str, body: str):
    """Create a simple reusable card widget."""
    card = ctk.CTkFrame(parent, corner_radius=12)

    title_label = ctk.CTkLabel(
        card,
        text=title,
        font=ctk.CTkFont(size=16, weight="bold"),
    )
    title_label.pack(anchor="w", padx=12, pady=(10, 4))

    body_label = ctk.CTkLabel(
        card,
        text=body,
        wraplength=280,
        justify="left",
    )
    body_label.pack(anchor="w", padx=12, pady=(0, 10))

    return card


def create_status_pill(parent, text: str):
    """Create a compact status pill label."""
    return ctk.CTkLabel(
        parent,
        text=text,
        corner_radius=100,
        fg_color=("#2f3340", "#2f3340"),
        padx=12,
        pady=5,
    )


class SystemInfoWidget(ctk.CTkFrame):
    """Live system info card for CPU, RAM, and local time."""

    def __init__(self, parent, refresh_ms: int = 1000):
        super().__init__(parent, corner_radius=12)
        self.refresh_ms = max(300, int(refresh_ms))

        title = ctk.CTkLabel(
            self,
            text="System Info",
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        title.grid(row=0, column=0, columnspan=2, padx=12, pady=(10, 8), sticky="w")

        self.cpu_label = ctk.CTkLabel(self, text="CPU Usage:")
        self.cpu_label.grid(row=1, column=0, padx=(12, 8), pady=4, sticky="w")
        self.cpu_value = ctk.CTkLabel(self, text="0%")
        self.cpu_value.grid(row=1, column=1, padx=(8, 12), pady=4, sticky="e")

        self.ram_label = ctk.CTkLabel(self, text="RAM Usage:")
        self.ram_label.grid(row=2, column=0, padx=(12, 8), pady=4, sticky="w")
        self.ram_value = ctk.CTkLabel(self, text="0%")
        self.ram_value.grid(row=2, column=1, padx=(8, 12), pady=4, sticky="e")

        self.time_label = ctk.CTkLabel(self, text="Current Time:")
        self.time_label.grid(row=3, column=0, padx=(12, 8), pady=(4, 10), sticky="w")
        self.time_value = ctk.CTkLabel(self, text="--:--:--")
        self.time_value.grid(row=3, column=1, padx=(8, 12), pady=(4, 10), sticky="e")

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self._running = False

    def start(self) -> None:
        """Start periodic updates."""
        if self._running:
            return
        self._running = True
        self._tick()

    def stop(self) -> None:
        """Stop periodic updates."""
        self._running = False

    def _tick(self) -> None:
        if not self._running:
            return

        metrics = get_system_metrics()
        self.cpu_value.configure(text=f"{metrics['cpu']:.1f}%")
        self.ram_value.configure(text=f"{metrics['ram']:.1f}%")
        self.time_value.configure(text=metrics["time"])

        self.after(self.refresh_ms, self._tick)
