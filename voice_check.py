"""voice_check.py
Diagnostic tool to check voice dependencies and provide installation guidance.
"""

import subprocess
import sys


def check_dependency(package_name: str, import_name: str = None) -> bool:
    """Check if a package is installed."""
    if import_name is None:
        import_name = package_name
    
    try:
        __import__(import_name)
        return True
    except ImportError:
        return False


def get_missing_voice_dependencies() -> dict:
    """Check all voice-related dependencies."""
    status = {
        "pyaudio": check_dependency("pyaudio", "pyaudio"),
        "pocketsphinx": check_dependency("pocketsphinx", "pocketsphinx"),
        "pyttsx3": check_dependency("pyttsx3", "pyttsx3"),
        "speech_recognition": check_dependency("SpeechRecognition", "speech_recognition"),
    }
    return status


def print_voice_status():
    """Print detailed voice dependency status."""
    deps = get_missing_voice_dependencies()
    
    print("\n" + "="*60)
    print("FRIDAY Voice Command Dependency Status")
    print("="*60)
    
    for package, installed in deps.items():
        status = "✓ INSTALLED" if installed else "✗ MISSING"
        print(f"{package:20} {status}")
    
    print("="*60)
    
    missing = [p for p, installed in deps.items() if not installed]
    
    if not missing:
        print("\n✓ All voice dependencies are installed!")
        print("Voice commands should work properly.\n")
        return True
    
    print(f"\n✗ Missing {len(missing)} dependency/dependencies:")
    for package in missing:
        print(f"  - {package}")
    
    print("\n" + "-"*60)
    print("INSTALLATION INSTRUCTIONS:")
    print("-"*60)
    
    if "pyaudio" in missing:
        print("\n1. PyAudio (for microphone access):")
        print("   Option A: Install Visual C++ Build Tools first, then:")
        print("   pip install pipwin")
        print("   pipwin install pyaudio")
        print("\n   Option B: Use pre-built wheel:")
        print("   pip install --upgrade pyaudio")
    
    if "pocketsphinx" in missing:
        print("\n2. Pocketsphinx (for offline speech recognition):")
        print("   pip install pocketsphinx")
        print("   pip install pyaudio  # Required dependency")
    
    print("\n" + "-"*60)
    print("ALTERNATIVE SOLUTIONS:")
    print("-"*60)
    print("• Use TEXT commands instead (fully functional)")
    print("• Use the Send button in the GUI")
    print("• Type your commands directly\n")
    
    return False


if __name__ == "__main__":
    voice_ready = print_voice_status()
    sys.exit(0 if voice_ready else 1)
