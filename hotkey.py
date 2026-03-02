"""Global hotkey listener using pynput."""

import threading
from typing import Callable, Set

from pynput import keyboard

from config import HotkeyConfig

# Map config modifier names to pynput Key objects
MODIFIER_MAP = {
    "alt": keyboard.Key.alt,
    "cmd": keyboard.Key.cmd,
    "ctrl": keyboard.Key.ctrl,
    "shift": keyboard.Key.shift,
    "alt_l": keyboard.Key.alt_l,
    "alt_r": keyboard.Key.alt_r,
    "cmd_l": keyboard.Key.cmd_l,
    "cmd_r": keyboard.Key.cmd_r,
    "ctrl_l": keyboard.Key.ctrl_l,
    "ctrl_r": keyboard.Key.ctrl_r,
    "shift_l": keyboard.Key.shift_l,
    "shift_r": keyboard.Key.shift_r,
}


class GlobalHotkeyListener:
    def __init__(self, hotkey_config: HotkeyConfig, callback: Callable[[], None]):
        self._config = hotkey_config
        self._callback = callback
        self._listener: keyboard.Listener | None = None
        self._pressed_keys: Set = set()
        self._lock = threading.Lock()

        # Build expected modifier set
        self._expected_modifiers: Set = set()
        for mod_name in hotkey_config.modifiers:
            mod_key = MODIFIER_MAP.get(mod_name.lower())
            if mod_key:
                self._expected_modifiers.add(mod_key)

    def _normalize_key(self, key):
        """Normalize modifier keys to their generic form (e.g. alt_l -> alt)."""
        modifier_aliases = {
            keyboard.Key.alt_l: keyboard.Key.alt,
            keyboard.Key.alt_r: keyboard.Key.alt,
            keyboard.Key.cmd_l: keyboard.Key.cmd,
            keyboard.Key.cmd_r: keyboard.Key.cmd,
            keyboard.Key.ctrl_l: keyboard.Key.ctrl,
            keyboard.Key.ctrl_r: keyboard.Key.ctrl,
            keyboard.Key.shift_l: keyboard.Key.shift,
            keyboard.Key.shift_r: keyboard.Key.shift,
        }
        return modifier_aliases.get(key, key)

    def _on_press(self, key):
        normalized = self._normalize_key(key)
        with self._lock:
            self._pressed_keys.add(normalized)
            self._check_hotkey(key)

    def _on_release(self, key):
        normalized = self._normalize_key(key)
        with self._lock:
            self._pressed_keys.discard(normalized)

    def _check_hotkey(self, trigger_key):
        """Check if the current pressed keys match the configured hotkey."""
        # Check modifiers are all pressed
        for mod in self._expected_modifiers:
            if mod not in self._pressed_keys:
                return

        # Check trigger key matches
        trigger_char = self._config.key.lower()
        try:
            if hasattr(trigger_key, "char") and trigger_key.char:
                if trigger_key.char.lower() == trigger_char:
                    # Fire callback in a separate daemon thread to avoid blocking pynput
                    t = threading.Thread(target=self._callback, daemon=True)
                    t.start()
        except AttributeError:
            pass

    def start(self) -> None:
        """Start the global hotkey listener."""
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        self._listener.start()

    def stop(self) -> None:
        """Stop the global hotkey listener."""
        if self._listener:
            self._listener.stop()
            self._listener = None
