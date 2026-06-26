"""ui.py
Defines the desktop interface for FRIDAY using CustomTkinter.
"""

import threading
import time

import customtkinter as ctk

from automation import listen_for_wake_word, ensure_file_indexing_started
from brain import get_greeting, process_command
from voice import listen_command, speak, is_voice_available


class FridayUI:
    """Main UI application class."""

    def __init__(self):
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.root = ctk.CTk()
        self.root.title("FRIDAY Assistant")
        self.root.geometry("760x520")
        self.root.minsize(640, 460)
        self.root.protocol("WM_DELETE_WINDOW", self._on_app_close)

        self.status_var = ctk.StringVar(value="FRIDAY Ready")
        self._stop_background = threading.Event()
        self._audio_busy = threading.Event()
        self._thinking_busy = threading.Event()

        self._build_layout()
        self._build_floating_panel()
        self._start_background_wake_listener()
        ensure_file_indexing_started()  # Start indexing in background
        self._greet_user()

    def _build_layout(self):
        """Create and place all UI widgets."""
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        main_frame = ctk.CTkFrame(self.root, corner_radius=14)
        main_frame.grid(row=0, column=0, padx=14, pady=14, sticky="nsew")
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            main_frame,
            text="FRIDAY Assistant",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title_label.grid(row=0, column=0, padx=12, pady=(10, 8), sticky="w")

        self.history_box = ctk.CTkTextbox(main_frame, wrap="word", corner_radius=10)
        self.history_box.grid(row=1, column=0, padx=12, pady=8, sticky="nsew")
        self.history_box.configure(state="disabled")

        bottom_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        bottom_frame.grid(row=2, column=0, padx=12, pady=(8, 10), sticky="ew")
        bottom_frame.grid_columnconfigure(0, weight=1)

        self.input_box = ctk.CTkEntry(
            bottom_frame,
            placeholder_text="Type your command here...",
            height=38,
        )
        self.input_box.grid(row=0, column=0, padx=(0, 8), pady=4, sticky="ew")
        self.input_box.bind("<Return>", self._handle_send_event)

        self.send_button = ctk.CTkButton(
            bottom_frame,
            text="Send",
            width=92,
            command=self._handle_send,
        )
        self.send_button.grid(row=0, column=1, padx=(0, 8), pady=4)

        self.voice_button = ctk.CTkButton(
            bottom_frame,
            text="Voice Command",
            width=140,
            command=self._handle_voice,
        )
        self.voice_button.grid(row=0, column=2, pady=4)
        
        # Disable voice button if dependencies are missing
        if not is_voice_available():
            self.voice_button.configure(state="disabled")
            self.voice_button.configure(text="Voice (Unavailable)")

    def _build_floating_panel(self):
        """Create always-on-top floating assistant orb panel."""
        self.mini_window = ctk.CTkToplevel(self.root)
        self.mini_window.title("FRIDAY Orb")
        self.mini_window.geometry("140x170+40+40")
        self.mini_window.resizable(False, False)
        self.mini_window.attributes("-topmost", True)

        orb_frame = ctk.CTkFrame(self.mini_window, corner_radius=18)
        orb_frame.pack(fill="both", expand=True, padx=8, pady=8)

        self.orb_button = ctk.CTkButton(
            orb_frame,
            text="FRIDAY",
            width=86,
            height=86,
            corner_radius=43,
            command=self._handle_voice,
        )
        self.orb_button.pack(pady=(10, 6))

        self.status_label = ctk.CTkLabel(
            orb_frame,
            textvariable=self.status_var,
            font=ctk.CTkFont(size=12),
            wraplength=120,
        )
        self.status_label.pack(pady=(0, 8))

        # Enable dragging the floating orb window.
        self._drag_offset_x = 0
        self._drag_offset_y = 0
        for widget in (self.mini_window, orb_frame, self.status_label):
            widget.bind("<ButtonPress-1>", self._start_orb_drag)
            widget.bind("<B1-Motion>", self._do_orb_drag)

    def _start_orb_drag(self, event):
        """Capture initial pointer offset for orb dragging."""
        self._drag_offset_x = event.x_root - self.mini_window.winfo_x()
        self._drag_offset_y = event.y_root - self.mini_window.winfo_y()

    def _do_orb_drag(self, event):
        """Move orb window while dragging."""
        x = event.x_root - self._drag_offset_x
        y = event.y_root - self._drag_offset_y
        self.mini_window.geometry(f"+{x}+{y}")

    def _set_status(self, text: str):
        """Update floating panel status text."""
        self.status_var.set(text)

    def _append_history(self, speaker: str, message: str):
        """Append one message to the conversation area."""
        self.history_box.configure(state="normal")
        self.history_box.insert("end", f"{speaker}: {message}\n\n")
        self.history_box.see("end")
        self.history_box.configure(state="disabled")

    def _assistant_reply(self, message: str):
        """Show and speak assistant reply."""
        self._append_history("FRIDAY", message)
        threading.Thread(target=speak, args=(message,), daemon=True).start()

    def _greet_user(self):
        greeting = get_greeting()
        self._assistant_reply(greeting)
        
        # Note: Voice warning message disabled - users can still use text commands
        # To show warning again, uncomment the code below:
        # if not is_voice_available():
        #     voice_msg = (
        #         "\n📝 Note: Voice features are disabled due to missing dependencies. "
        #         "You can still use text commands normally. "
        #         "To enable voice, run: python voice_check.py for instructions."
        #     )
        #     self._assistant_reply(voice_msg)

    def _process_and_respond(self, user_text: str):
        """Process command through brain and answer user."""
        self._append_history("You", user_text)
        reply = process_command(user_text)
        self._assistant_reply(reply)

    def _run_command_async(self, user_text: str):
        """Run command processing in background to keep UI responsive."""
        if self._thinking_busy.is_set():
            self._assistant_reply("I am still processing your previous command. Please wait a moment.")
            return

        self._append_history("You", user_text)
        self._thinking_busy.set()
        self._set_status("Processing...")
        self.send_button.configure(state="disabled")
        self.voice_button.configure(state="disabled", text="Busy...")

        def worker():
            try:
                reply = process_command(user_text)
                self.root.after(0, lambda: self._assistant_reply(reply))
            finally:
                self.root.after(0, lambda: self.send_button.configure(state="normal"))
                self.root.after(
                    0,
                    lambda: self.voice_button.configure(
                        state="normal",
                        text="Voice Command",
                    ),
                )
                self.root.after(0, lambda: self._set_status("FRIDAY Ready"))
                self._thinking_busy.clear()

        threading.Thread(target=worker, daemon=True).start()

    def _handle_send_event(self, _event):
        self._handle_send()

    def _handle_send(self):
        """Handle typed command from input box."""
        user_text = self.input_box.get().strip()
        if not user_text:
            return

        self.input_box.delete(0, "end")
        self._run_command_async(user_text)

    def _handle_voice(self):
        """Handle voice command with a background thread."""
        if not is_voice_available():
            self._assistant_reply(
                "Voice features are not available. Missing dependencies: PyAudio or Pocketsphinx. "
                "Please use text commands or type 'python voice_check.py' for installation instructions."
            )
            return

        if self._thinking_busy.is_set():
            self._assistant_reply("I am still processing your previous command.")
            return

        if self._audio_busy.is_set():
            self._assistant_reply("I am already listening right now.")
            return

        self._audio_busy.set()
        self._set_status("Listening...")
        self.voice_button.configure(state="disabled", text="Listening...")

        def run_voice_capture():
            try:
                command = listen_command()

                if command is None:
                    self.root.after(
                        0,
                        lambda: self._assistant_reply(
                            "I did not hear anything. Please try again."
                        ),
                    )
                elif not command:
                    self.root.after(
                        0,
                        lambda: self._assistant_reply(
                            "I could not understand that voice command."
                        ),
                    )
                else:
                    self.root.after(0, lambda: self._run_command_async(command))
            except AttributeError:
                self.root.after(
                    0,
                    lambda: self._assistant_reply(
                        "Voice features are not available. Please use text commands instead."
                    ),
                )
            except Exception as e:
                self.root.after(
                    0,
                    lambda: self._assistant_reply(
                        "Sorry, I encountered an error with voice capture."
                    ),
                )
            finally:
                self.root.after(
                    0,
                    lambda: self.voice_button.configure(
                        state="normal",
                        text="Voice Command",
                    ),
                )
                self.root.after(0, lambda: self._set_status("FRIDAY Ready"))
                self._audio_busy.clear()

        threading.Thread(target=run_voice_capture, daemon=True).start()


    def _handle_wake_word_command(self):
        """After wake word, listen for full command and process it."""
        try:
            self.root.after(0, lambda: self._set_status("Listening..."))
            command = listen_command(timeout=6, phrase_time_limit=8)

            if command is None:
                self.root.after(
                    0,
                    lambda: self._assistant_reply(
                        "I heard the wake word, but no command followed."
                    ),
                )
            elif not command:
                self.root.after(
                    0,
                    lambda: self._assistant_reply(
                        "I heard you, but I could not understand the command."
                    ),
                )
            else:
                self.root.after(0, lambda: self._run_command_async(command))
        finally:
            self.root.after(0, lambda: self._set_status("FRIDAY Ready"))
            self._audio_busy.clear()

    def _start_background_wake_listener(self):
        """Continuously listen for wake word in the background."""

        def wake_loop():
            while not self._stop_background.is_set():
                if self._audio_busy.is_set():
                    time.sleep(0.3)
                    continue

                try:
                    detected = listen_for_wake_word(timeout=2, phrase_time_limit=3)
                    if detected and not self._audio_busy.is_set():
                        self._audio_busy.set()
                        self.root.after(0, lambda: self._assistant_reply("Yes, I am here."))
                        threading.Thread(
                            target=self._handle_wake_word_command,
                            daemon=True,
                        ).start()
                except AttributeError:
                    # PyAudio not available, skip wake word listening
                    time.sleep(1)
                    continue
                except Exception:
                    # Other errors, continue trying
                    time.sleep(0.5)
                    continue

                time.sleep(0.1)

        threading.Thread(target=wake_loop, daemon=True).start()

    def _on_app_close(self):
        """Stop background workers and close the app."""
        self._stop_background.set()
        self.root.destroy()

    def run(self):
        """Start the Tkinter event loop."""
        self.root.mainloop()
