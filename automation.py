"""automation.py
Handles system automation commands for FRIDAY.
"""

import os
import re
import threading
import time
import ctypes
import shutil
import subprocess
import sys
import urllib.parse
import webbrowser
from datetime import datetime

import pyautogui
import speech_recognition as sr

from file_search import find_first_file, open_file_by_name
from file_index import get_file_indexer, index_pc_files_async, search_file_everywhere
from memory import add_reminder, get_due_reminders, get_memory, mark_reminder_triggered, save_memory
from notes_writer import generate_and_save_notes, save_report
from planner import plan_workflow
from scheduler import get_scheduler
from whatsapp import open_whatsapp, send_whatsapp_message
from workflow_agent import WorkflowAgent


SCREENSHOT_DIR = "screenshots"
WAKE_WORD = "hey friday"
REMINDER_CHECK_INTERVAL_SECONDS = 20
_REMINDER_SERVICE_STARTED = False
_FILE_INDEXING_STARTED = False
_COMMAND_SCHEDULER = get_scheduler()
_LAST_WORKFLOW_SUMMARY = "No workflow has been run yet."
_LAST_WORKFLOW_STEPS = []


def _get_safe_search_roots():
    """Return approved folders for local file/folder search."""
    home = os.path.expanduser("~")
    candidates = [
        os.getcwd(),
        os.path.join(home, "Desktop"),
        os.path.join(home, "Documents"),
        os.path.join(home, "Downloads"),
        os.path.join(home, "Pictures"),
        os.path.join(home, "Videos"),
        os.path.join(home, "Music"),
        os.path.join(home, "OneDrive", "Desktop"),
        os.path.join(home, "OneDrive", "Documents"),
        os.path.join(home, "OneDrive", "Downloads"),
    ]

    roots = []
    seen = set()
    for path in candidates:
        normalized = os.path.normcase(os.path.abspath(path))
        if normalized in seen:
            continue
        seen.add(normalized)
        if os.path.isdir(path):
            roots.append(path)

    return roots


def get_safe_search_roots_response() -> str:
    """Human-readable summary of active approved search folders."""
    roots = _get_safe_search_roots()
    if not roots:
        return "I do not have any approved search folders configured."

    return "I can search in these folders: " + "; ".join(roots)


def _clean_text(text: str) -> str:
    """Normalize text for intent matching."""
    normalized = (text or "").lower().strip()
    normalized = re.sub(r"[^a-z0-9\s]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized


def _contains_any(text: str, keywords) -> bool:
    """Check whether any keyword appears in normalized text."""
    return any(word in text for word in keywords)


def _natural_language_automation(command: str):
    """Interpret conversational phrasing and map to automation actions."""
    cleaned = _clean_text(command)

    open_words = ["open", "launch", "start", "run"]
    browser_words = ["chrome", "browser", "google"]

    if _contains_any(cleaned, open_words) and _contains_any(cleaned, browser_words):
        return open_chrome()

    if _contains_any(cleaned, ["firefox", "mozilla"]):
        if _contains_any(cleaned, open_words):
            return open_firefox()

    if _contains_any(cleaned, ["edge", "microsoft edge"]):
        if _contains_any(cleaned, open_words):
            return open_edge()

    if _contains_any(cleaned, ["github", "github desktop"]):
        if _contains_any(cleaned, open_words):
            return open_github_desktop()

    if _contains_any(cleaned, ["youtube", "you tube"]):
        if _contains_any(cleaned, open_words + ["go to", "play"]):
            return open_youtube()

    if _contains_any(cleaned, ["notepad", "note pad", "text editor"]):
        if _contains_any(cleaned, open_words):
            return open_notepad()

    if _contains_any(cleaned, ["screenshot", "screen shot", "capture screen", "snap screen"]):
        return take_screenshot()

    if _contains_any(cleaned, ["capture", "snap", "take"]) and _contains_any(
        cleaned,
        ["screen", "display"],
    ):
        return take_screenshot()

    if _contains_any(cleaned, ["shutdown", "shut down", "turn off pc", "turn off computer"]):
        return shutdown_pc()

    if _contains_any(cleaned, ["time", "current time", "what time"]):
        if "date" not in cleaned:
            return get_time_response()

    if _contains_any(cleaned, ["date", "today s date", "todays date"]):
        return get_date_response()

    if _contains_any(cleaned, ["downloads", "download folder"]):
        if _contains_any(cleaned, open_words + ["show"]):
            return open_downloads()

    if _contains_any(cleaned, ["documents", "document folder", "docs folder"]):
        if _contains_any(cleaned, open_words + ["show"]):
            return open_documents()

    if _contains_any(cleaned, ["desktop", "desktop folder"]):
        if _contains_any(cleaned, open_words + ["show"]):
            return open_desktop()

    if _contains_any(cleaned, ["vs code", "vscode", "visual studio code"]):
        if _contains_any(cleaned, open_words):
            return open_vscode()

    if _contains_any(cleaned, ["whatsapp", "whats app"]):
        if _contains_any(cleaned, open_words):
            return open_whatsapp()

    if _contains_any(cleaned, ["project folder", "my project"]):
        if _contains_any(cleaned, open_words + ["show"]):
            return open_project_folder()

    if _contains_any(cleaned, ["dashboard", "control panel"]):
        if _contains_any(cleaned, open_words + ["show"]):
            return open_dashboard()

    # Generic catch-all for any other "open [app_name]" command
    if _contains_any(cleaned, open_words):
        # Extract app name after "open"
        for word in open_words:
            if cleaned.startswith(word + " "):
                app_name = cleaned.replace(word + " ", "", 1).strip()
                if app_name and len(app_name) > 2:  # Avoid very short names
                    return open_app_by_name(app_name)

    return None


def _execute_autonomous_workflow(user_command: str) -> str:
    """Plan and execute multi-step workflow for advanced assistant commands."""
    global _LAST_WORKFLOW_SUMMARY, _LAST_WORKFLOW_STEPS

    steps = plan_workflow(user_command)
    if not steps:
        return "I could not plan any workflow steps for that request."

    context = {
        "notes_text": "",
        "notes_path": "",
        "report_path": "",
    }

    agent = WorkflowAgent()

    def action_browser_search(params):
        query = params.get("query") or params.get("topic") or user_command
        return browser_search(query)

    def action_generate_notes(params):
        topic = params.get("topic") or user_command
        saved_path = generate_and_save_notes(topic)
        context["notes_path"] = saved_path

        try:
            with open(saved_path, "r", encoding="utf-8") as file:
                context["notes_text"] = file.read()
        except OSError:
            context["notes_text"] = ""

        return f"Generated notes and saved to {saved_path}."

    def action_save_report(params):
        topic = params.get("topic") or user_command
        report_body = context["notes_text"] or f"Report topic: {topic}"
        path = save_report(topic, report_body)
        context["report_path"] = path
        return f"Saved report to {path}."

    def action_speak(params):
        text = params.get("text", "Workflow step completed.")
        return text

    agent.register_action("browser_search", action_browser_search)
    agent.register_action("generate_notes", action_generate_notes)
    agent.register_action("save_report", action_save_report)
    agent.register_action("speak", action_speak)

    result = agent.execute(steps)
    _LAST_WORKFLOW_SUMMARY = result.summary
    _LAST_WORKFLOW_STEPS = result.step_logs[:]

    log_preview = " | ".join(result.step_logs)
    if result.success:
        return f"{result.summary} {log_preview}"

    return f"{result.summary} {log_preview}"


def get_last_workflow_report() -> str:
    """Return summary of the most recently executed autonomous workflow."""
    if not _LAST_WORKFLOW_STEPS:
        return _LAST_WORKFLOW_SUMMARY

    steps_text = " | ".join(_LAST_WORKFLOW_STEPS)
    return f"Last workflow: {_LAST_WORKFLOW_SUMMARY} {steps_text}"


def handle_last_workflow_command(command: str):
    """Handle commands that ask for previous workflow details."""
    normalized = command.lower().strip()
    if normalized in {
        "show last workflow",
        "last workflow",
        "what was last workflow",
        "show previous workflow",
    }:
        return get_last_workflow_report()

    return None


def handle_phase8_workflow_command(command: str):
    """Handle Phase-8 autonomous workflow commands."""
    normalized = command.lower().strip()

    if normalized.startswith("prepare notes "):
        return _execute_autonomous_workflow(command)
    if normalized.startswith("research "):
        return _execute_autonomous_workflow(command)
    if normalized.startswith("prepare report "):
        return _execute_autonomous_workflow(command)

    return None


def open_chrome() -> str:
    """Open Google Chrome on Windows."""
    possible_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]

    for chrome_path in possible_paths:
        if os.path.exists(chrome_path):
            os.startfile(chrome_path)
            return "Opening Chrome."

    # Fallback: try opening with system command if Chrome is in PATH.
    if os.system("start chrome") == 0:
        return "Trying to open Chrome."

    webbrowser.open("https://www.google.com")
    return "Chrome was not found. Opened your default browser instead."


def open_firefox() -> str:
    """Open Mozilla Firefox on Windows."""
    possible_paths = [
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
        r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
    ]

    for firefox_path in possible_paths:
        if os.path.exists(firefox_path):
            os.startfile(firefox_path)
            return "Opening Firefox."

    if os.system("start firefox") == 0:
        return "Trying to open Firefox."

    return "Firefox was not found. Please install Firefox or use another browser."


def open_edge() -> str:
    """Open Microsoft Edge on Windows."""
    possible_paths = [
        os.path.join(
            os.environ.get("LOCALAPPDATA", ""),
            "Microsoft",
            "Edge",
            "Application",
            "msedge.exe",
        ),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]

    for edge_path in possible_paths:
        if os.path.exists(edge_path):
            os.startfile(edge_path)
            return "Opening Microsoft Edge."

    if os.system("start msedge") == 0:
        return "Trying to open Edge."

    return "Microsoft Edge was not found."


def open_github_desktop() -> str:
    """Open GitHub Desktop application."""
    possible_paths = [
        os.path.join(
            os.environ.get("LOCALAPPDATA", ""),
            "GitHub Desktop",
            "GitHubDesktop.exe",
        ),
        r"C:\Users\{username}\AppData\Local\GitHub Desktop\GitHubDesktop.exe",
    ]
    
    # Expand username
    possible_paths = [p.replace("{username}", os.environ.get("USERNAME", "")) for p in possible_paths]

    for gh_path in possible_paths:
        if os.path.exists(gh_path):
            os.startfile(gh_path)
            return "Opening GitHub Desktop."

    return "GitHub Desktop was not found. Please ensure it is installed."


def open_youtube() -> str:
    """Open YouTube in the default browser."""
    os.startfile("https://www.youtube.com")
    return "Opening YouTube."


def open_notepad() -> str:
    """Open Windows Notepad."""
    os.system("start notepad")
    return "Opening Notepad."


def take_screenshot() -> str:
    """Take a screenshot and save it with a timestamped filename."""
    if not os.path.exists(SCREENSHOT_DIR):
        os.makedirs(SCREENSHOT_DIR)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"screenshot_{timestamp}.png"
    file_path = os.path.join(SCREENSHOT_DIR, filename)

    screenshot = pyautogui.screenshot()
    screenshot.save(file_path)

    return f"Screenshot saved as {file_path}."


def shutdown_pc() -> str:
    """Shutdown the PC after a short delay."""
    os.system("shutdown /s /t 5")
    return "Shutting down your PC in 5 seconds."


def is_wake_word(text: str) -> bool:
    """Check whether recognized text contains the wake word."""
    if not text:
        return False
    return WAKE_WORD in text.lower().strip()


def listen_for_wake_word(timeout: int = 5, phrase_time_limit: int = 4) -> bool:
    """Listen from microphone and return True if wake word is detected.

    Uses offline PocketSphinx recognition through SpeechRecognition.
    Returns False if audio is not available.
    """
    recognizer = sr.Recognizer()

    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(
                source,
                timeout=timeout,
                phrase_time_limit=phrase_time_limit,
            )

        heard_text = recognizer.recognize_sphinx(audio)
        return is_wake_word(heard_text)
    except AttributeError as e:
        # PyAudio not installed or microphone not available
        if "PyAudio" in str(e):
            return False
        raise
    except (sr.WaitTimeoutError, sr.UnknownValueError, sr.RequestError, OSError):
        return False


def get_time_response() -> str:
    """Return current local time in a friendly sentence."""
    current_time = datetime.now().strftime("%I:%M %p")
    return f"The current time is {current_time}."


def get_date_response() -> str:
    """Return today's date in a friendly sentence."""
    today = datetime.now().strftime("%A, %d %B %Y")
    return f"Today's date is {today}."


def _open_folder_with_fallback(primary_path: str, fallback_path: str = "") -> bool:
    """Open folder if it exists. Optionally try a second path."""
    if primary_path and os.path.exists(primary_path):
        os.startfile(primary_path)
        return True

    if fallback_path and os.path.exists(fallback_path):
        os.startfile(fallback_path)
        return True

    return False


def open_downloads() -> str:
    """Open user's Downloads folder."""
    user_home = os.path.expanduser("~")
    downloads_path = os.path.join(user_home, "Downloads")
    onedrive_downloads = os.path.join(user_home, "OneDrive", "Downloads")

    if _open_folder_with_fallback(downloads_path, onedrive_downloads):
        return "Opening Downloads folder."

    return "I could not find your Downloads folder."


def open_documents() -> str:
    """Open user's Documents folder."""
    user_home = os.path.expanduser("~")
    documents_path = os.path.join(user_home, "Documents")
    onedrive_documents = os.path.join(user_home, "OneDrive", "Documents")

    if _open_folder_with_fallback(documents_path, onedrive_documents):
        return "Opening Documents folder."

    return "I could not find your Documents folder."


def open_desktop() -> str:
    """Open user's Desktop folder."""
    user_home = os.path.expanduser("~")
    desktop_path = os.path.join(user_home, "Desktop")
    onedrive_desktop = os.path.join(user_home, "OneDrive", "Desktop")

    if _open_folder_with_fallback(desktop_path, onedrive_desktop):
        return "Opening Desktop folder."

    return "I could not find your Desktop folder."


def open_vscode() -> str:
    """Open Visual Studio Code."""
    common_paths = [
        os.path.join(
            os.environ.get("LOCALAPPDATA", ""),
            "Programs",
            "Microsoft VS Code",
            "Code.exe",
        ),
        r"C:\Program Files\Microsoft VS Code\Code.exe",
    ]

    for vscode_path in common_paths:
        if vscode_path and os.path.exists(vscode_path):
            os.startfile(vscode_path)
            return "Opening Visual Studio Code."

    # Fallback when 'code' command is available in PATH.
    exit_code = os.system("start code")
    if exit_code == 0:
        return "Opening Visual Studio Code."

    return "I could not open Visual Studio Code."


def open_project_folder() -> str:
    """Open the current project folder."""
    project_path = os.getcwd()
    if os.path.exists(project_path):
        os.startfile(project_path)
        return "Opening your project folder."

    return "I could not find your project folder."


def open_folder_by_name(folder_name: str) -> str:
    """Open a folder by common name or by searching user/profile paths."""
    cleaned = (folder_name or "").strip().lower()
    if not cleaned:
        return "Please tell me which folder to open."

    found_path = _find_folder_path(cleaned)
    if found_path:
        os.startfile(found_path)
        return f"Opening folder: {os.path.basename(found_path)}."

    return f"I could not find a folder named {folder_name}."


def _find_folder_path(cleaned_name: str):
    """Resolve folder path by common aliases or recursive search."""
    cleaned = (cleaned_name or "").strip().lower()
    if not cleaned:
        return None

    common_map = {
        "downloads": os.path.join(os.path.expanduser("~"), "Downloads"),
        "documents": os.path.join(os.path.expanduser("~"), "Documents"),
        "desktop": os.path.join(os.path.expanduser("~"), "Desktop"),
        "pictures": os.path.join(os.path.expanduser("~"), "Pictures"),
        "videos": os.path.join(os.path.expanduser("~"), "Videos"),
        "music": os.path.join(os.path.expanduser("~"), "Music"),
    }

    if cleaned in common_map and os.path.isdir(common_map[cleaned]):
        return common_map[cleaned]

    search_roots = _get_safe_search_roots()
    for root in search_roots:
        if not os.path.isdir(root):
            continue
        for current_root, dirs, _files in os.walk(root):
            for directory in dirs:
                if cleaned == directory.lower() or cleaned in directory.lower():
                    return os.path.join(current_root, directory)

    return None


def copy_file_to_folder(source_path: str, destination_folder: str) -> str:
    """Copy a file to a destination folder."""
    source = (source_path or "").strip().strip('"')
    destination = (destination_folder or "").strip().strip('"')

    if not source or not destination:
        return "Please provide both source file and destination folder."

    if not os.path.isfile(source):
        found = find_first_file(source, search_roots=_get_safe_search_roots())
        if found:
            source = found

    if not os.path.isfile(source):
        return f"I could not find source file: {source_path}."

    if not os.path.isdir(destination):
        found_folder = _find_folder_path(destination)
        if found_folder:
            destination = found_folder

    if not os.path.isdir(destination):
        return f"I could not find destination folder: {destination_folder}."

    try:
        shutil.copy2(source, destination)
        return f"Copied {os.path.basename(source)} to {destination}."
    except OSError:
        return "I could not copy the file. Please check file permissions and paths."


def open_dashboard() -> str:
    """Launch FRIDAY dashboard window as a separate process."""
    dashboard_path = os.path.join(os.path.dirname(__file__), "dashboard.py")
    if not os.path.exists(dashboard_path):
        return "I could not find dashboard.py."

    try:
        subprocess.Popen([sys.executable, dashboard_path], creationflags=0)
        return "Opening FRIDAY dashboard."
    except Exception:
        return "I could not open the dashboard."


def open_app_by_name(app_name: str) -> str:
    """Try to open any application by name using Windows search or PATH."""
    if not app_name or not app_name.strip():
        return "Please tell me which application to open."
    
    app_name = app_name.strip().lower()
    
    # Try using Windows 'start' command (searches PATH and Start Menu)
    try:
        exit_code = os.system(f'start "" "{app_name}"')
        if exit_code == 0:
            return f"Opening {app_name}."
    except Exception:
        pass
    
    return f"I could not find or open the application '{app_name}'. Please ensure it is installed."


def browser_search(query: str) -> str:
    """Search query in default browser."""
    cleaned_query = (query or "").strip()
    if not cleaned_query:
        return "Please tell me what to search for."

    encoded_query = urllib.parse.quote_plus(cleaned_query)
    search_url = f"https://www.google.com/search?q={encoded_query}"
    os.startfile(search_url)
    return f"Searching the web for {cleaned_query}."


def open_file_command(file_name: str) -> str:
    """Find and open file by name from common local locations."""
    search_roots = _get_safe_search_roots()
    opened, message = open_file_by_name(file_name, search_roots=search_roots)
    return message if opened else message


def _run_command_text(command_text: str) -> str:
    """Execute simple delayed command payload."""
    simple = command_text.lower().strip()

    if simple == "open chrome":
        return open_chrome()
    if simple == "open youtube":
        return open_youtube()
    if simple == "open notepad":
        return open_notepad()

    return "Scheduled command executed."


def schedule_delayed_command(command: str):
    """Handle: run after 10 seconds open notepad."""
    match = re.match(
        r"^run\s+after\s+(\d+)\s+(seconds|second|minutes|minute)\s+(.+)$",
        command,
        flags=re.IGNORECASE,
    )
    if not match:
        return None

    amount = int(match.group(1))
    unit = match.group(2).strip().lower()
    payload = match.group(3).strip()

    delay_seconds = amount
    if "minute" in unit:
        delay_seconds = amount * 60

    def delayed_job():
        result_text = _run_command_text(payload)
        _show_local_notification("FRIDAY Scheduler", result_text)

    job_id = _COMMAND_SCHEDULER.run_after_seconds(delay_seconds, delayed_job)
    return (
        f"Scheduled task #{job_id}. I will run '{payload}' "
        f"after {amount} {unit}."
    )


def handle_whatsapp_command(command: str):
    """Handle: send whatsapp message to <number> <message>."""
    match = re.match(
        r"^send\s+whatsapp\s+message\s+to\s+([+\d][\d\s-]{6,})\s+(.+)$",
        command,
        flags=re.IGNORECASE,
    )
    if not match:
        return None

    phone = match.group(1).strip()
    message = match.group(2).strip()
    return send_whatsapp_message(phone, message)


def handle_browser_search(command: str):
    """Handle: search <query>."""
    match = re.match(r"^search\s+(.+)$", command, flags=re.IGNORECASE)
    if not match:
        return None

    query = match.group(1).strip()
    return browser_search(query)


def handle_file_open(command: str):
    """Handle: open file <filename>."""
    match = re.match(r"^open\s+file\s+(.+)$", command, flags=re.IGNORECASE)
    if not match:
        return None

    file_name = match.group(1).strip()
    return open_file_command(file_name)


def handle_copy_paste_file(command: str):
    """Handle commands like: paste file a.txt to C:\\Temp."""
    match = re.match(
        r"^(?:copy|paste)\s+file\s+(.+?)\s+(?:to|into)\s+(.+)$",
        command,
        flags=re.IGNORECASE,
    )
    if match:
        source = match.group(1).strip()
        destination = match.group(2).strip()
        return copy_file_to_folder(source, destination)

    # More human phrasing: "copy resume.pdf to downloads"
    match = re.match(
        r"^(?:copy|paste)\s+(.+?)\s+(?:to|into)\s+(.+)$",
        command,
        flags=re.IGNORECASE,
    )
    if match:
        source = match.group(1).strip()
        destination = match.group(2).strip()
        return copy_file_to_folder(source, destination)

    return None


def _matches_any(normalized: str, candidates):
    """Return True when any candidate phrase exists in command text."""
    return any(phrase in normalized for phrase in candidates)


def _show_local_notification(title: str, message: str) -> None:
    """Show an offline local Windows popup notification."""
    try:
        ctypes.windll.user32.MessageBoxW(0, message, title, 0x40)
    except Exception:
        # Keep assistant stable even if notification fails.
        pass


def _parse_time_12h(time_text: str):
    """Parse times like '6 pm' or '6:30 pm'. Return datetime or None."""
    cleaned = time_text.strip().lower()
    formats = ["%I %p", "%I:%M %p"]

    for fmt in formats:
        try:
            parsed_time = datetime.strptime(cleaned, fmt)
            now = datetime.now()
            remind_at = now.replace(
                hour=parsed_time.hour,
                minute=parsed_time.minute,
                second=0,
                microsecond=0,
            )
            if remind_at <= now:
                # If time already passed today, schedule for tomorrow.
                from datetime import timedelta

                remind_at = remind_at + timedelta(days=1)
            return remind_at
        except ValueError:
            continue

    return None


def remember_user_info(command: str):
    """Handle commands like: remember my favorite language is python."""
    match = re.match(r"^remember\s+my\s+(.+?)\s+is\s+(.+)$", command, flags=re.IGNORECASE)
    if not match:
        return None

    key = match.group(1).strip()
    value = match.group(2).strip()

    if not key or not value:
        return "Please tell me what to remember in this format: remember my <thing> is <value>."

    save_memory(key, value)
    return f"Got it. I will remember your {key} is {value}."


def recall_user_info(command: str):
    """Handle commands like: what is my favorite language."""
    match = re.match(r"^what\s+is\s+my\s+(.+?)\??$", command, flags=re.IGNORECASE)
    if not match:
        return None

    key = match.group(1).strip()
    value = get_memory(key)

    if value:
        return f"Your {key} is {value}."

    return f"I do not have your {key} saved yet. You can say: remember my {key} is ..."


def create_reminder(command: str):
    """Handle commands like: remind me to study at 7 pm."""
    match = re.match(r"^remind\s+me\s+to\s+(.+?)\s+at\s+(.+)$", command, flags=re.IGNORECASE)
    if not match:
        return None

    task = match.group(1).strip()
    time_text = match.group(2).strip()
    remind_at = _parse_time_12h(time_text)

    if remind_at is None:
        return "Please use time like 6 pm or 6:30 pm."

    reminder_id = add_reminder(task, remind_at.isoformat())
    display_time = remind_at.strftime("%I:%M %p")
    return f"Reminder set. I will remind you to {task} at {display_time}. (ID: {reminder_id})"


def _reminder_service_loop() -> None:
    """Background loop that checks and triggers due reminders."""
    while True:
        try:
            now_iso = datetime.now().isoformat()
            due_items = get_due_reminders(now_iso)

            for reminder_id, task, _remind_at in due_items:
                _show_local_notification("FRIDAY Reminder", f"Time to {task}.")
                mark_reminder_triggered(reminder_id)
        except Exception:
            # Never crash the assistant because of reminder checks.
            pass

        time.sleep(REMINDER_CHECK_INTERVAL_SECONDS)


def ensure_reminder_service_started() -> None:
    """Start reminder loop once per app run."""
    global _REMINDER_SERVICE_STARTED
    if _REMINDER_SERVICE_STARTED:
        return

    _REMINDER_SERVICE_STARTED = True
    threading.Thread(target=_reminder_service_loop, daemon=True).start()


def ensure_file_indexing_started() -> None:
    """Start background file indexing if not already started."""
    global _FILE_INDEXING_STARTED
    if _FILE_INDEXING_STARTED:
        return

    _FILE_INDEXING_STARTED = True

    def on_index_complete(result):
        pass

    index_pc_files_async(callback=on_index_complete)


def handle_file_discovery(command: str):
    """Handle commands to find and access files across the entire PC."""
    normalized = command.lower().strip()

    # Ensure indexing is running
    ensure_file_indexing_started()
    indexer = get_file_indexer()

    # Get indexing statistics
    if _matches_any(normalized, ["show index stats", "file index stats", "how many files indexed"]):
        stats = indexer.get_index_stats()
        return (
            f"File index status: {stats['total_unique_files']} unique files indexed, "
            f"{stats['total_file_instances']} total instances across {stats['unique_extensions']} file types."
        )

    # Index all PC files
    if _matches_any(normalized, ["index all files", "build file index", "scan all files", "index pc files"]):
        return "Starting to index all files on your PC. This may take a few minutes. I will update you when complete."

    # Search for a specific file
    if normalized.startswith("find file ") or normalized.startswith("search for file ") or normalized.startswith("open "):
        # Extract filename from various command patterns
        if normalized.startswith("open "):
            search_term = normalized.replace("open ", "").strip().strip('"')
            # Don't treat app/folder names as file searches - comprehensive list
            app_names = [
                # Browsers
                "chrome", "firefox", "edge", "safari", "opera", "brave", "whatsapp",
                # Editors & Development
                "vscode", "visual studio code", "notepad", "sublime", "atom", "github", "github desktop",
                # Productivity
                "word", "excel", "powerpoint", "outlook", "teams", "slack", "telegram", "discord",
                # Media
                "youtube", "spotify", "vlc", "netflix", "steam",
                # System
                "notepad", "calculator", "paint", "settings", "control panel", "task manager",
                # Folders
                "downloads", "documents", "desktop", "pictures", "videos", "music",
                "project folder", "my project", "dashboard", "folder", "my folder",
                # Custom apps (from your desktop)
                "flutter", "banner", "qa", "system", "canva", "powered", "smart", "insights",
                # Generic app names
                "application", "app", "program"
            ]
            if search_term.lower() in app_names or any(app in search_term.lower() for app in app_names):
                return None
        else:
            search_term = normalized.replace("find file ", "").replace("search for file ", "").strip()
        
        if search_term:
            # First try indexed search
            results = indexer.search_file(search_term)
            if not results:
                results = indexer.search_by_keyword(search_term, max_results=10)
            
            # If still no results, do a live filesystem search (slower but comprehensive)
            if not results:
                results = search_file_everywhere(search_term, max_results=20)

            if results:
                # If this was an "open" command, open the first result
                if normalized.startswith("open "):
                    try:
                        os.startfile(results[0])
                        return f"Opening: {os.path.basename(results[0])}"
                    except OSError:
                        return f"Found file but could not open it: {results[0]}"
                
                # Otherwise, show the results
                result_text = "\n".join([f"• {os.path.basename(p)} - {p}" for p in results[:5]])
                count_msg = f" (showing first 5 of {len(results)})" if len(results) > 5 else ""
                return f"Found {len(results)} file(s){count_msg}:\n{result_text}"
            else:
                return f"I could not find any files matching '{search_term}' on your PC. Please check the filename."

    # Search by file extension
    if normalized.startswith("find all ") and normalized.endswith(" files"):
        ext = normalized.replace("find all ", "").replace(" files", "").strip()
        if ext:
            results = indexer.search_by_extension(ext)
            if results:
                result_text = "\n".join([f"• {os.path.basename(p)}" for p in results[:10]])
                count_msg = f" (showing first 10 of {len(results)})" if len(results) > 10 else ""
                return f"Found {len(results)} {ext} file(s){count_msg}:\n{result_text}"
            else:
                return f"I did not find any .{ext} files in the index."

    # List folder contents
    if normalized.startswith("list folder ") or normalized.startswith("show contents of "):
        folder_path = (
            normalized.replace("list folder ", "")
            .replace("show contents of ", "")
            .strip()
            .strip('"')
        )
        if folder_path:
            contents = indexer.get_folder_contents(folder_path)
            if contents["total"] == 0:
                return f"Folder '{folder_path}' not found or is empty."

            files_str = ", ".join(contents["files"][:5])
            if len(contents["files"]) > 5:
                files_str += f" (+{len(contents['files']) - 5} more)"
            folders_str = ", ".join(contents["folders"][:5])
            if len(contents["folders"]) > 5:
                folders_str += f" (+{len(contents['folders']) - 5} more)"

            return (
                f"Folder '{folder_path}':\n"
                f"Files: {files_str}\n"
                f"Subfolders: {folders_str}\n"
                f"Total: {contents['total']} items"
            )

    # Show all accessible drives
    if _matches_any(normalized, ["show drives", "list all drives", "available drives"]):
        indexer_instance = get_file_indexer()
        drives = indexer_instance._get_drive_letters()
        if drives:
            drives_str = ", ".join(drives)
            return f"Available drives: {drives_str}"
        return "Could not detect any drives."

    return None


def handle_automation(command: str, ai_fallback=None):
    """Run automation commands and return (handled, response).

    If command is unknown and ai_fallback is provided, route the command
    to AI and treat it as handled.
    """
    ensure_reminder_service_started()
    ensure_file_indexing_started()
    raw_command = command.strip()
    normalized = raw_command.lower()

    # Handle file discovery commands
    file_discovery_response = handle_file_discovery(raw_command)
    if file_discovery_response is not None:
        return True, file_discovery_response

    remember_response = remember_user_info(raw_command)
    if remember_response is not None:
        return True, remember_response

    recall_response = recall_user_info(raw_command)
    if recall_response is not None:
        return True, recall_response

    reminder_response = create_reminder(raw_command)
    if reminder_response is not None:
        return True, reminder_response

    delayed_response = schedule_delayed_command(raw_command)
    if delayed_response is not None:
        return True, delayed_response

    whatsapp_response = handle_whatsapp_command(raw_command)
    if whatsapp_response is not None:
        return True, whatsapp_response

    search_response = handle_browser_search(raw_command)
    if search_response is not None:
        return True, search_response

    file_open_response = handle_file_open(raw_command)
    if file_open_response is not None:
        return True, file_open_response

    copy_response = handle_copy_paste_file(raw_command)
    if copy_response is not None:
        return True, copy_response

    phase8_response = handle_phase8_workflow_command(raw_command)
    if phase8_response is not None:
        return True, phase8_response

    last_workflow_response = handle_last_workflow_command(raw_command)
    if last_workflow_response is not None:
        return True, last_workflow_response

    if _matches_any(normalized, ["open chrome", "launch chrome", "start chrome"]):
        return True, open_chrome()
    if _matches_any(normalized, ["open youtube", "launch youtube", "start youtube"]):
        return True, open_youtube()
    if _matches_any(normalized, ["open notepad", "launch notepad", "start notepad"]):
        return True, open_notepad()
    if _matches_any(normalized, ["take screenshot", "take screen shot", "screenshot", "screen shot"]):
        return True, take_screenshot()
    if _matches_any(normalized, ["shutdown pc", "shut down pc", "shutdown computer"]):
        return True, shutdown_pc()
    if normalized == WAKE_WORD:
        return True, "I am listening. How can I help you?"
    if normalized == "what time is it":
        return True, get_time_response()
    if normalized in {"what is today's date", "what is todays date"}:
        return True, get_date_response()
    if _matches_any(normalized, ["open downloads", "open download folder"]):
        return True, open_downloads()
    if _matches_any(normalized, ["open documents", "open document folder"]):
        return True, open_documents()
    if _matches_any(normalized, ["open desktop", "open desktop folder"]):
        return True, open_desktop()
    if _matches_any(normalized, ["open vscode", "open vs code", "open visual studio code"]):
        return True, open_vscode()
    if normalized == "open my project folder":
        return True, open_project_folder()
    if normalized == "open dashboard":
        return True, open_dashboard()
    if normalized in {
        "show search folders",
        "what folders can you search",
        "where can you search files",
        "search folders",
    }:
        return True, get_safe_search_roots_response()

    natural_response = _natural_language_automation(raw_command)
    if natural_response is not None:
        return True, natural_response

    folder_match = re.match(r"^open\s+(?:folder\s+)?(.+)$", normalized)
    if folder_match:
        folder_target = folder_match.group(1).strip()
        blocked_terms = {
            "chrome",
            "youtube",
            "notepad",
            "vscode",
            "vs code",
            "dashboard",
            "my project folder",
            "file",
        }
        if folder_target and folder_target not in blocked_terms and not folder_target.startswith("file "):
            return True, open_folder_by_name(folder_target)

    if callable(ai_fallback):
        return True, ai_fallback(raw_command)

    return False, ""
