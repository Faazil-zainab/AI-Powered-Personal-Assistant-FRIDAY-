"""voice.py
Handles text-to-speech and offline voice recognition for FRIDAY.
"""

import pyttsx3
import speech_recognition as sr


_engine = None
_audio_available = True  # Track if audio hardware is available
_voice_ready = False  # Track if all dependencies are available

# Check for critical dependencies at import time
try:
    import pyaudio
    _audio_available = True
except (ImportError, ModuleNotFoundError):
    _audio_available = False

try:
    import pocketsphinx
    _voice_ready = True and _audio_available
except (ImportError, ModuleNotFoundError):
    _voice_ready = False


def is_voice_available() -> bool:
    """Check if voice recognition is available."""
    return _voice_ready and _audio_available


def get_voice_status() -> dict:
    """Return detailed status of voice capabilities."""
    return {
        "voice_available": _voice_ready,
        "audio_available": _audio_available,
        "microphone_ready": _audio_available and _voice_ready,
    }


def _get_engine():
    """Create and cache the pyttsx3 engine."""
    global _engine
    if _engine is None:
        try:
            _engine = pyttsx3.init()
            _engine.setProperty("rate", 175)
        except Exception:
            _engine = None
    return _engine


def speak(text: str) -> None:
    """Speak text aloud using offline text-to-speech."""
    try:
        engine = _get_engine()
        if engine:
            engine.say(text)
            engine.runAndWait()
    except Exception:
        # Silently fail if text-to-speech is not available
        pass


def listen_command(timeout: int = 5, phrase_time_limit: int = 7):
    """Listen from microphone and return recognized command text.

    Uses SpeechRecognition with PocketSphinx for offline recognition.
    Returns None if audio is not available.
    """
    global _audio_available
    
    if not _voice_ready:
        return None
    
    if not _audio_available:
        return None

    recognizer = sr.Recognizer()

    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(
                source,
                timeout=timeout,
                phrase_time_limit=phrase_time_limit,
            )

        # Offline recognition path (requires pocketsphinx package).
        command = recognizer.recognize_sphinx(audio)
        return command.lower().strip()

    except AttributeError as e:
        # PyAudio not installed
        if "PyAudio" in str(e):
            _audio_available = False
            return None
        raise
    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return ""
    except sr.RequestError:
        return ""
    except OSError:
        # Microphone not available or inaccessible.
        return ""
