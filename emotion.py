"""emotion.py
Simple rule-based emotion detection and supportive replies for FRIDAY.
"""


def detect_emotion(text: str) -> str:
    """Detect a rough emotion label from user text."""
    normalized = (text or "").lower()

    if any(word in normalized for word in ["stress", "stressed", "anxious", "overwhelmed", "worried"]):
        return "stressed"
    if any(word in normalized for word in ["sad", "down", "upset", "lonely"]):
        return "sad"
    if any(word in normalized for word in ["happy", "great", "awesome", "excited"]):
        return "happy"

    return "neutral"


def get_supportive_response(text: str) -> str:
    """Return a friendly helper response based on detected emotion."""
    emotion = detect_emotion(text)

    if emotion == "stressed":
        return (
            "I hear you. Let us slow down for one minute. "
            "Take 3 deep breaths, then pick one small task to start."
        )
    if emotion == "sad":
        return (
            "I am here with you. Start with one gentle win today, "
            "like a short walk or finishing one tiny task."
        )
    if emotion == "happy":
        return "That is great energy. Want to channel it into your next goal?"

    return "I am with you. Tell me what is on your mind, and we will solve it together."


def get_tone_prefix(text: str) -> str:
    """Return short tone-aware prefix to prepend to assistant replies."""
    emotion = detect_emotion(text)

    if emotion == "stressed":
        return "I am here with you. "
    if emotion == "sad":
        return "You are not alone. "
    if emotion == "happy":
        return "Love that energy. "

    return ""
