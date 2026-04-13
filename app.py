"""LocalTranscribeApp — rumps menu bar application."""

import os
import threading

import rumps

from clipboard import copy_to_clipboard
from config import AppConfig, load_api_key, load_config, save_config
from hotkey import GlobalHotkeyListener
from notifier import notify_error, notify_info, notify_ready
from recorder import AudioRecorder
from refiner import LLMRefiner
from spinner import StatusBarSpinner
from transcriber import WhisperTranscriber

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
ICON_IDLE = os.path.join(ASSETS_DIR, "icon_idle.png")


class LocalTranscribeApp(rumps.App):
    def __init__(self):
        # Load icon — fall back to no icon if assets missing
        icon_path = ICON_IDLE if os.path.exists(ICON_IDLE) else None
        super().__init__(
            name="LocalTranscribe",
            icon=icon_path,
            quit_button=None,
        )

        self._cfg: AppConfig = load_config()
        self._api_key: str | None = load_api_key()

        # Audio pipeline components
        self._recorder = AudioRecorder(self._cfg.audio)
        self._transcriber: WhisperTranscriber | None = None
        self._refiner: LLMRefiner | None = None
        self._pipeline_lock = threading.Lock()

        if self._api_key:
            self._init_api_clients()

        # Status bar spinner (NSStatusItem resolved lazily on first start())
        self._spinner = StatusBarSpinner(
            self, ICON_IDLE if os.path.exists(ICON_IDLE) else None
        )

        # Build menu once — never rebuilt, items updated in-place
        self._refinement_item = rumps.MenuItem(
            "Disable LLM Refinement" if self._cfg.refinement.enabled else "Enable LLM Refinement",
            callback=self.toggle_refinement,
        )
        self.menu = [
            rumps.MenuItem(f"Hotkey: {self._hotkey_display()}", callback=None),
            rumps.separator,
            rumps.MenuItem("Settings...", callback=self.open_settings),
            self._refinement_item,
            rumps.separator,
            rumps.MenuItem("Quit", callback=self.quit_app),
        ]

        # Start hotkey listener
        self._hotkey_listener = GlobalHotkeyListener(
            self._cfg.hotkey, self._on_hotkey_triggered
        )
        self._hotkey_listener.start()

    # ------------------------------------------------------------------
    # Initialization helpers
    # ------------------------------------------------------------------

    def _init_api_clients(self) -> None:
        self._transcriber = WhisperTranscriber(self._api_key, self._cfg.whisper)
        self._refiner = LLMRefiner(self._api_key, self._cfg.refinement)

    def _hotkey_display(self) -> str:
        # Map config modifier names to Mac symbols
        symbol_map = {
            "alt": "⌥",
            "cmd": "⌘",
            "ctrl": "⌃",
            "shift": "⇧",
        }
        mods = "".join(
            symbol_map.get(m.lower(), m.capitalize())
            for m in self._cfg.hotkey.modifiers
        )
        key = self._cfg.hotkey.key.upper()
        return f"{mods}{key}"

    # ------------------------------------------------------------------
    # Hotkey toggle logic
    # ------------------------------------------------------------------

    def _on_hotkey_triggered(self) -> None:
        """Called from hotkey listener daemon thread."""
        if self._recorder.is_recording:
            self._stop_and_process()
        else:
            self._start_recording()

    def _start_recording(self) -> None:
        """Acquire pipeline lock and start recording."""
        if not self._pipeline_lock.acquire(blocking=False):
            print("Pipeline busy, ignoring start request")
            return

        if not self._api_key or not self._transcriber:
            self._pipeline_lock.release()
            notify_error("No API key configured. Open Settings to add your OpenAI key.")
            return

        try:
            self._recorder.start()
            self._spinner.start()
        except Exception as e:
            self._pipeline_lock.release()
            self._spinner.stop()
            notify_error(f"Failed to start recording: {e}")

    def _stop_and_process(self) -> None:
        """Stop recording and kick off pipeline thread."""
        try:
            audio_path = self._recorder.stop()
        except Exception as e:
            self._pipeline_lock.release()
            notify_error(f"Failed to stop recording: {e}")
            return

        # Run pipeline in background thread (lock already held; spinner keeps running)
        t = threading.Thread(target=self._run_pipeline, args=(audio_path,), daemon=True)
        t.start()

    def _run_pipeline(self, audio_path: str) -> None:
        """Transcribe → refine → copy → notify. Runs in daemon thread."""
        try:
            # 1. Transcribe
            text = self._transcriber.transcribe(audio_path)
            if not text:
                notify_error("Transcription returned empty result.")
                return

            # 2. Copy raw transcription immediately so it's available ASAP
            copy_to_clipboard(text)

            # 3. Optionally refine — notify user while waiting
            if self._refiner and self._cfg.refinement.enabled:
                notify_info("Transcribed — refining with LLM...")
                refined = self._refiner.refine(text)
                if refined:
                    text = refined
                    copy_to_clipboard(text)

            # 4. Final notification
            notify_ready(text, self._cfg.ui)

        except Exception as e:
            notify_error(f"Pipeline error: {e}")
        finally:
            self._spinner.stop()
            self._pipeline_lock.release()
            # Clean up temp file
            try:
                if os.path.exists(audio_path):
                    os.remove(audio_path)
            except OSError:
                pass

    # ------------------------------------------------------------------
    # Menu callbacks
    # ------------------------------------------------------------------

    def toggle_refinement(self, sender) -> None:
        self._cfg.refinement.enabled = not self._cfg.refinement.enabled
        save_config(self._cfg)
        # Update the existing menu item title in-place — no menu rebuild needed
        sender.title = (
            "Disable LLM Refinement" if self._cfg.refinement.enabled else "Enable LLM Refinement"
        )
        status = "enabled" if self._cfg.refinement.enabled else "disabled"
        notify_info(f"LLM Refinement {status}")

    def open_settings(self, sender=None) -> None:
        """Open a dialog to update API key."""
        window = rumps.Window(
            message="Enter your OpenAI API Key:",
            title="LocalTranscribe Settings",
            default_text=self._api_key or "",
            ok="Save",
            cancel="Cancel",
            dimensions=(400, 24),
        )
        response = window.run()
        if response.clicked and response.text.strip():
            new_key = response.text.strip()
            # Write to api file
            api_file = os.path.join(os.path.dirname(__file__), "api")
            with open(api_file, "w") as f:
                f.write(f"OPEN_AI_API_KEY = {new_key}\n")
            self._api_key = new_key
            self._init_api_clients()
            notify_info("API key saved", "OpenAI client updated.")

    def quit_app(self, sender) -> None:
        self._hotkey_listener.stop()
        rumps.quit_application()
