"""install_voice_support.py
Interactive installer for FRIDAY voice support dependencies.
"""

import subprocess
import sys
import os


def run_command(cmd: str, description: str) -> bool:
    """Run a command and return success status."""
    print(f"\n▶ {description}...")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"  ✓ Success!")
            return True
        else:
            print(f"  ✗ Failed")
            if result.stderr:
                print(f"  Error: {result.stderr[:200]}")
            return False
    except Exception as e:
        print(f"  ✗ Exception: {e}")
        return False


def main():
    print("\n" + "="*70)
    print("FRIDAY Voice Support - Dependency Installer")
    print("="*70)
    
    print("\nThis script will install the following packages:")
    print("  1. Pocketsphinx - Speech recognition")
    print("  2. PyAudio (via pipwin) - Microphone access")
    print("  3. pipwin - Helper for PyAudio installation")
    
    print("\n" + "-"*70)
    print("Prerequisites Check:")
    print("-"*70)
    
    # Check if pip is available
    print("\n▶ Checking Python pip...")
    result = subprocess.run("pip --version", shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"  ✓ {result.stdout.strip()}")
    else:
        print("  ✗ pip not found. Please install Python properly.")
        return False
    
    # Warn about Visual C++ if needed
    print("\n⚠ Note on Windows:")
    print("  If installation fails with 'Microsoft Visual C++ 14.0 required',")
    print("  Download: https://visualstudio.microsoft.com/visual-cpp-build-tools/")
    
    response = input("\nContinue with installation? (y/n): ").strip().lower()
    if response != 'y':
        print("\nInstallation cancelled.")
        return False
    
    print("\n" + "="*70)
    print("Starting Installation...")
    print("="*70)
    
    success = True
    
    # Step 1: Upgrade pip
    if not run_command("pip install --upgrade pip", "Upgrading pip"):
        print("  ⚠ pip upgrade failed, continuing anyway...")
    
    # Step 2: Install pocketsphinx
    if not run_command("pip install pocketsphinx", "Installing Pocketsphinx"):
        print("  ✗ Failed to install Pocketsphinx")
        success = False
    
    # Step 3: Install pipwin
    if not run_command("pip install pipwin", "Installing pipwin helper"):
        print("  ⚠ pipwin installation failed, trying direct PyAudio install...")
        
        # Fallback: Try direct PyAudio install
        if not run_command("pip install pyaudio", "Installing PyAudio (direct)"):
            print("  ✗ Both PyAudio methods failed")
            success = False
        else:
            print("  ✓ PyAudio installed successfully!")
    else:
        # Step 4: Install PyAudio via pipwin
        if not run_command("pipwin install pyaudio", "Installing PyAudio via pipwin"):
            print("  ✗ Failed to install PyAudio")
            success = False
        else:
            print("  ✓ PyAudio installed successfully!")
    
    print("\n" + "="*70)
    
    if success:
        print("✓ Installation Complete!")
        print("="*70)
        print("\nVoice support has been installed successfully.")
        print("\nNext Steps:")
        print("  1. Restart FRIDAY: python main.py")
        print("  2. Click 'Voice Command' button")
        print("  3. Speak your command")
        
    else:
        print("⚠ Installation Incomplete")
        print("="*70)
        print("\nSome packages failed to install.")
        print("\nTroubleshooting:")
        print("  1. If you see 'Microsoft C++ Build Tools' error:")
        print("     → Download: https://visualstudio.microsoft.com/visual-cpp-build-tools/")
        print("     → Install it")
        print("     → Run this script again")
        print("\n  2. If pipwin fails:")
        print("     → Try: pip install --upgrade wheel")
        print("     → Then: pip install pyaudio")
        print("\n  3. Check voice status:")
        print("     → python voice_check.py")
        
    print("\n" + "="*70)
    
    # Verify installation
    print("\nVerifying installation...")
    result = subprocess.run(
        "python voice_check.py",
        shell=True,
        capture_output=True,
        text=True
    )
    print(result.stdout)
    
    return success


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nInstallation cancelled by user.")
        sys.exit(1)
