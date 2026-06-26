"""brain.py
Contains command understanding and response generation for FRIDAY.
"""

import ollama

from automation import handle_automation
from emotion import detect_emotion, get_supportive_response, get_tone_prefix


FRIENDLY_INTROS = [
    "Hello! I am FRIDAY, your offline assistant. How can I help you today?",
    "Hi there, I am FRIDAY. Ready when you are.",
]

SYSTEM_PERSONALITY = (
    "You are FRIDAY, a smart friendly desktop AI assistant helping Faazil "
    "with productivity, motivation, and PC tasks. "
    "Be warm, supportive, practical, and concise. "
    "If user feels stressed, respond with empathy and a simple action plan. "
    "For study/focus questions, give clear, actionable tips."
)

MODEL_NAME = "llama3"


def get_greeting() -> str:
    """Return a startup greeting."""
    return FRIENDLY_INTROS[0]


def ai_chat(command: str) -> str:
    """Send user command to local Ollama Llama3 model and return reply."""
    emotion = detect_emotion(command)
    emotion_hint = (
        f"User emotion seems: {emotion}. Adjust your tone kindly."
        if emotion in {"sad", "stressed", "happy"}
        else ""
    )

    try:
        result = ollama.chat(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": f"{SYSTEM_PERSONALITY} {emotion_hint}".strip(),
                },
                {"role": "user", "content": command},
            ],
            options={"temperature": 0.7},
        )

        message = result.get("message", {}).get("content", "").strip()
        if message:
            prefix = get_tone_prefix(command)
            return f"{prefix}{message}" if prefix else message

        return "I am here with you. Could you say that one more time?"
    except Exception:
        if emotion in {"sad", "stressed", "happy"}:
            return get_supportive_response(command)
        return (
            "I could not reach my offline AI brain right now. "
            "Please make sure Ollama is running and llama3 is installed."
        )


def process_command(command: str) -> str:
    """Process user command and return FRIDAY's response."""
    if not command or not command.strip():
        return "I did not catch that. Please type or say a command."

    raw_command = command.strip()
    normalized = raw_command.lower()

    if normalized in {"hello friday", "hi friday"}:
        return "Hello! Nice to hear from you. What would you like me to do?"
    if normalized == "hey friday":
        return "I am here for you. Tell me what you need."

    # Automation first. Unknown commands are automatically routed to AI.
    handled, response = handle_automation(raw_command, ai_fallback=ai_chat)
    if handled:
        prefix = get_tone_prefix(normalized)
        if prefix and normalized not in {"hey friday", "hello friday"}:
            return f"{prefix}{response}"
        return response

    return ai_chat(raw_command)
