"""status.py
Shared assistant status utilities for FRIDAY.
"""

from dataclasses import dataclass
from datetime import datetime

import psutil


@dataclass
class AssistantStatus:
    """Simple state container for FRIDAY runtime status."""

    mode: str = "ready"
    message: str = "FRIDAY Ready"
    updated_at: str = ""

    def set(self, mode: str, message: str) -> None:
        """Update mode/message and timestamp."""
        self.mode = mode.strip().lower()
        self.message = message.strip()
        self.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def format_status_line(status: AssistantStatus) -> str:
    """Return a human-readable status line for UI widgets."""
    time_text = status.updated_at or "not-updated"
    return f"[{time_text}] {status.message}"


def get_cpu_usage_percent() -> float:
    """Return current CPU usage percentage."""
    return float(psutil.cpu_percent(interval=0.2))


def get_ram_usage_percent() -> float:
    """Return current RAM usage percentage."""
    return float(psutil.virtual_memory().percent)


def get_current_time_text() -> str:
    """Return human-friendly current local time."""
    return datetime.now().strftime("%I:%M:%S %p")


def get_system_metrics() -> dict:
    """Return snapshot of key system metrics for dashboard widgets."""
    return {
        "cpu": get_cpu_usage_percent(),
        "ram": get_ram_usage_percent(),
        "time": get_current_time_text(),
    }
