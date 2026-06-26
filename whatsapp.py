"""whatsapp.py
Basic WhatsApp launcher helpers for FRIDAY.
"""

import os
import urllib.parse

try:
    import pywhatkit
except Exception:
    pywhatkit = None


def open_whatsapp() -> str:
    """Try opening WhatsApp Desktop application."""
    import subprocess
    
    # Method 1: Use Get-AppxPackage to find WhatsApp (most reliable)
    try:
        result = subprocess.run(
            ['powershell', '-Command', 'Get-AppxPackage *WhatsApp* | Select-Object -ExpandProperty InstallLocation'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.stdout.strip():
            install_location = result.stdout.strip()
            # Try WhatsApp.Root.exe first
            whatsapp_root = os.path.join(install_location, "WhatsApp.Root.exe")
            if os.path.exists(whatsapp_root):
                os.startfile(whatsapp_root)
                return "Opening WhatsApp Desktop."
            # Fall back to WhatsApp.exe
            whatsapp_exe = os.path.join(install_location, "WhatsApp.exe")
            if os.path.exists(whatsapp_exe):
                os.startfile(whatsapp_exe)
                return "Opening WhatsApp Desktop."
    except Exception:
        pass
    
    # Method 2: Try common paths
    desktop_paths = [
        os.path.join(
            os.environ.get("LOCALAPPDATA", ""),
            "WhatsApp",
            "WhatsApp.exe",
        ),
        r"C:\Program Files\WindowsApps\WhatsApp.exe",
    ]

    for app_path in desktop_paths:
        if app_path and os.path.exists(app_path):
            try:
                os.startfile(app_path)
                return "Opening WhatsApp Desktop."
            except Exception:
                continue
    
    return "WhatsApp Desktop application not found. Please ensure WhatsApp is installed on your system."


def open_whatsapp_chat(phone_number: str, message: str = "") -> str:
    """Open WhatsApp chat link for a phone number with optional message."""
    clean_number = "".join(ch for ch in phone_number if ch.isdigit())
    if not clean_number:
        return "Please provide a valid phone number."

    encoded_message = urllib.parse.quote(message.strip())
    url = f"https://wa.me/{clean_number}"
    if encoded_message:
        url += f"?text={encoded_message}"

    os.startfile(url)
    return "Opening WhatsApp chat."


def send_whatsapp_message(phone_number: str, message: str) -> str:
    """Send WhatsApp message using pywhatkit (no paid API)."""
    clean_number = "".join(ch for ch in phone_number if ch.isdigit())
    text = (message or "").strip()

    if not clean_number:
        return "Please provide a valid WhatsApp number."
    if not text:
        return "Please provide a message to send."

    international_number = clean_number
    if not international_number.startswith("+"):
        international_number = f"+{international_number}"

    if pywhatkit is None:
        # Fallback opens chat with prefilled message.
        return open_whatsapp_chat(international_number, text)

    try:
        pywhatkit.sendwhatmsg_instantly(
            phone_no=international_number,
            message=text,
            wait_time=12,
            tab_close=False,
            close_time=3,
        )
        return "Sending WhatsApp message now."
    except Exception:
        return "I could not send via pywhatkit, opening chat instead. " + open_whatsapp_chat(
            international_number,
            text,
        )
