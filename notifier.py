"""macOS system notifications via rumps."""

import rumps

from config import UIConfig

APP_NAME = "LocalTranscribe"


def notify_ready(text: str, config: UIConfig) -> None:
    """Send a success notification with a preview of the transcribed text."""
    if not config.show_preview_notification:
        return

    preview = text
    if len(text) > config.preview_truncate_chars:
        preview = text[: config.preview_truncate_chars] + "..."

    rumps.notification(
        title=APP_NAME,
        subtitle="Transcription copied to clipboard",
        message=preview,
        sound=True,
    )


def notify_error(message: str) -> None:
    """Send an error notification."""
    rumps.notification(
        title=APP_NAME,
        subtitle="Error",
        message=message,
        sound=False,
    )


def notify_info(subtitle: str, message: str = "") -> None:
    """Send an informational notification."""
    rumps.notification(
        title=APP_NAME,
        subtitle=subtitle,
        message=message,
        sound=False,
    )
