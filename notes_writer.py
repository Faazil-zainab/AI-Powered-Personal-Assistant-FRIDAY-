"""notes_writer.py
Offline notes generator and writer for FRIDAY.
"""

import os
from datetime import datetime

import ollama


MODEL_NAME = "llama3"


def _ensure_dir(directory: str) -> None:
    """Create directory when missing."""
    if not os.path.exists(directory):
        os.makedirs(directory)


def write_note(text: str, notes_dir: str = "notes") -> str:
    """Write a note to a timestamped text file and return path."""
    content = (text or "").strip()
    if not content:
        raise ValueError("Note text cannot be empty")

    _ensure_dir(notes_dir)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    file_path = os.path.join(notes_dir, f"note_{timestamp}.txt")

    with open(file_path, "w", encoding="utf-8") as file:
        file.write(content)

    return file_path


def append_note(file_path: str, text: str) -> bool:
    """Append text to an existing note file."""
    if not os.path.exists(file_path):
        return False

    with open(file_path, "a", encoding="utf-8") as file:
        file.write("\n" + text.strip())

    return True


def generate_study_notes(topic: str) -> str:
    """Generate beginner-friendly study notes for a topic using local model."""
    cleaned_topic = (topic or "").strip()
    if not cleaned_topic:
        return "Please provide a topic for notes."

    prompt = (
        "Create concise beginner-friendly study notes with headings, key points, "
        "and one short practice task for this topic: "
        f"{cleaned_topic}"
    )

    try:
        response = ollama.chat(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": "You are an offline study-note assistant. Keep output clear and practical.",
                },
                {"role": "user", "content": prompt},
            ],
            options={"temperature": 0.3},
        )
        return response.get("message", {}).get("content", "").strip()
    except Exception:
        return (
            f"Study Notes: {cleaned_topic}\n"
            "- Overview\n"
            "- Key concepts\n"
            "- Practical examples\n"
            "- One practice exercise"
        )


def generate_and_save_notes(topic: str, notes_dir: str = "notes") -> str:
    """Generate notes and save them to local storage."""
    notes_text = generate_study_notes(topic)
    file_path = write_note(notes_text, notes_dir=notes_dir)
    return file_path


def save_report(topic: str, report_body: str, reports_dir: str = "reports") -> str:
    """Save report text to a timestamped report file."""
    cleaned_topic = (topic or "report").strip().replace(" ", "_")
    _ensure_dir(reports_dir)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    file_path = os.path.join(reports_dir, f"report_{cleaned_topic}_{timestamp}.txt")

    with open(file_path, "w", encoding="utf-8") as file:
        file.write(report_body.strip())

    return file_path
