"""macOS system notifications via osascript."""

import subprocess

from config import UIConfig

APP_NAME = "LocalTranscribe"


def _osascript_notify(title: str, subtitle: str, message: str) -> None:
    safe_msg = message.replace('"', '\\"').replace("'", "\\'")
    safe_sub = subtitle.replace('"', '\\"')
    script = f'display notification "{safe_msg}" with title "{title}" subtitle "{safe_sub}"'
    subprocess.run(["osascript", "-e", script], capture_output=True)


def notify_ready(text: str, config: UIConfig) -> None:
    """Send a success notification with a preview of the transcribed text."""
    if not config.show_preview_notification:
        return

    preview = text
    if len(text) > config.preview_truncate_chars:
        preview = text[: config.preview_truncate_chars] + "..."

    _osascript_notify(APP_NAME, "Transcription copied to clipboard", preview)


def notify_error(message: str) -> None:
    """Send an error notification."""
    _osascript_notify(APP_NAME, "Error", message)


def notify_info(subtitle: str, message: str = "") -> None:
    """Send an informational notification."""
    _osascript_notify(APP_NAME, subtitle, message)
