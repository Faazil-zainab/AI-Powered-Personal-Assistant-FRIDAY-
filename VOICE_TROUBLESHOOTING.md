# FRIDAY Voice Commands - Troubleshooting & Solutions

## Current Status: Voice Not Available ❌

Your FRIDAY assistant is fully functional with **text commands**, but voice features are currently disabled due to missing audio dependencies.

---

## What's Missing?

Two critical packages are required for voice commands:

1. **PyAudio** - Enables microphone access
2. **Pocketsphinx** - Enables offline speech recognition

Without these, the voice features will not respond.

---

## Quick Check

Run this command to see your voice dependency status:

```bash
python voice_check.py
```

This will show exactly what's installed and what's missing.

---

## Solution Options

### Option 1: Use Text Commands (Recommended - No Setup Needed)
✅ **No Installation Required**

All file discovery and automation commands work perfectly with text:
- Type your commands in the input box
- Click "Send" button
- Example: `find file report.pdf` or `open document`

**This is fully functional and recommended!**

---

### Option 2: Install Voice Support

If you want voice commands working, you need:

#### Step 1: Install Pocketsphinx (Easier)
```bash
pip install pocketsphinx
```

#### Step 2: Install PyAudio

**Windows (Recommended approach):**

```bash
pip install pipwin
pipwin install pyaudio
```

**Alternative (may require Visual C++ Build Tools):**
```bash
pip install pyaudio
```

**If you get an error:** 
- Download and install [Microsoft Visual C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)
- Then retry: `pip install pyaudio`

---

## Why Is Voice Unresponsive?

**Root Causes:**
1. ❌ PyAudio not installed → Can't access microphone
2. ❌ Pocketsphinx not installed → Can't recognize speech
3. ❌ Microphone not working → No audio input
4. ❌ Timeout errors → Waiting for input that never comes

**Once installed:**
- Restart FRIDAY application
- Voice button will say "Voice Command" (not "Voice (Unavailable)")
- Voice features will be fully responsive

---

## After Installation

1. **Verify Installation:**
   ```bash
   python voice_check.py
   ```
   
   Should show: ✓ INSTALLED for all packages

2. **Restart FRIDAY:**
   - Close the FRIDAY window
   - Run: `python main.py`
   - Voice button should now be enabled

3. **Test Voice:**
   - Click "Voice Command" button
   - Say a command (e.g., "what time is it")
   - Should respond immediately

---

## Recommended Workflow

Since voice is currently unavailable, use this workflow:

### File Discovery (Text)
```
Type:  find file vacation.pdf
Type:  open report.xlsx
Type:  find all pdf files
Type:  index all files
```

### Automation (Text)
```
Type:  take screenshot
Type:  open chrome
Type:  what time is it
Type:  reminder me to study at 7 pm
```

### AI Chat (Text)
```
Type:  what is machine learning
Type:  help me with productivity
Type:  I'm feeling stressed
```

---

## Checking Microphone Access

Even with packages installed, your microphone might be:
- Disabled in Windows Settings
- Muted in audio mixer
- Not set as default device
- Blocked by antivirus/firewall

**Check Windows Microphone:**
1. Settings → Privacy & Security → Microphone
2. Ensure microphone access is **ON**
3. Ensure FRIDAY has permission

---

## Still Having Issues?

1. **Run diagnostic:**
   ```bash
   python voice_check.py
   ```

2. **Check Windows audio:**
   - Volume mixer
   - Microphone enabled
   - Default audio device set

3. **Test microphone:**
   - Try Windows Voice Recorder
   - Or use `python -c "import pyaudio; print('PyAudio OK')"`

4. **Reinstall if needed:**
   ```bash
   pip uninstall pyaudio pocketsphinx -y
   pip install pocketsphinx pyaudio
   ```

---

## Summary

| Feature | Status | Action |
|---------|--------|--------|
| Text Commands | ✅ Working | Use input box |
| File Discovery | ✅ Working | Type commands |
| Automation | ✅ Working | Type commands |
| Voice Input | ❌ Not Available | Install PyAudio + Pocketsphinx |
| Text-to-Speech | ⚠️ Available | Works when PyAudio installed |

**Recommendation:** Start with text commands. They're fully functional and don't require any additional setup!

---

For more help, run: `python voice_check.py`
