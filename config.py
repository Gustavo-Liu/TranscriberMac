"""Configuration management for LocalTranscribe."""

import json
import os
from dataclasses import dataclass, asdict, field
from typing import Optional

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")
API_FILE_PATH = os.path.join(os.path.dirname(__file__), "api")


@dataclass
class HotkeyConfig:
    modifiers: list = field(default_factory=lambda: ["alt", "cmd"])
    key: str = "r"


@dataclass
class WhisperConfig:
    model: str = "whisper-1"
    language: Optional[str] = None


@dataclass
class RefinementConfig:
    enabled: bool = False
    model: str = "gpt-4o-mini"
    system_prompt: str = (
        "Clean up this transcription. Fix grammar and punctuation, "
        "remove filler words. If the text is in Chinese, output in Simplified Chinese (简体中文) only. "
        "Output only the cleaned text."
    )


@dataclass
class AudioConfig:
    sample_rate: int = 16000
    channels: int = 1
    temp_file: str = "/tmp/localtranscribe.wav"


@dataclass
class UIConfig:
    show_preview_notification: bool = True
    preview_truncate_chars: int = 80


@dataclass
class AppConfig:
    hotkey: HotkeyConfig = field(default_factory=HotkeyConfig)
    whisper: WhisperConfig = field(default_factory=WhisperConfig)
    refinement: RefinementConfig = field(default_factory=RefinementConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    ui: UIConfig = field(default_factory=UIConfig)


def _dict_to_config(data: dict) -> AppConfig:
    """Safely convert a dict to AppConfig, handling missing fields."""
    hotkey_data = data.get("hotkey", {})
    whisper_data = data.get("whisper", {})
    refinement_data = data.get("refinement", {})
    audio_data = data.get("audio", {})
    ui_data = data.get("ui", {})

    hotkey = HotkeyConfig(
        modifiers=hotkey_data.get("modifiers", ["alt", "cmd"]),
        key=hotkey_data.get("key", "r"),
    )
    whisper = WhisperConfig(
        model=whisper_data.get("model", "whisper-1"),
        language=whisper_data.get("language", None),
    )
    refinement = RefinementConfig(
        enabled=refinement_data.get("enabled", False),
        model=refinement_data.get("model", "gpt-4o-mini"),
        system_prompt=refinement_data.get(
            "system_prompt",
            "Clean up this transcription. Fix grammar and punctuation, "
            "remove filler words. If the text is in Chinese, output in Simplified Chinese (简体中文) only. "
            "Output only the cleaned text.",
        ),
    )
    audio = AudioConfig(
        sample_rate=audio_data.get("sample_rate", 16000),
        channels=audio_data.get("channels", 1),
        temp_file=audio_data.get("temp_file", "/tmp/localtranscribe.wav"),
    )
    ui = UIConfig(
        show_preview_notification=ui_data.get("show_preview_notification", True),
        preview_truncate_chars=ui_data.get("preview_truncate_chars", 80),
    )

    return AppConfig(
        hotkey=hotkey,
        whisper=whisper,
        refinement=refinement,
        audio=audio,
        ui=ui,
    )


def load_config() -> AppConfig:
    """Load config from JSON file, creating defaults if not found."""
    if not os.path.exists(CONFIG_PATH):
        cfg = AppConfig()
        save_config(cfg)
        return cfg

    try:
        with open(CONFIG_PATH, "r") as f:
            data = json.load(f)
        return _dict_to_config(data)
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        print(f"Warning: Failed to parse config.json ({e}), using defaults.")
        cfg = AppConfig()
        save_config(cfg)
        return cfg


def save_config(cfg: AppConfig) -> None:
    """Serialize AppConfig to config.json."""
    data = asdict(cfg)
    with open(CONFIG_PATH, "w") as f:
        json.dump(data, f, indent=2)


def load_api_key() -> Optional[str]:
    """Parse OPEN_AI_API_KEY from the 'api' file in project directory."""
    if not os.path.exists(API_FILE_PATH):
        return None

    with open(API_FILE_PATH, "r") as f:
        for line in f:
            line = line.strip()
            if line.startswith("OPEN_AI_API_KEY"):
                parts = line.split("=", 1)
                if len(parts) == 2:
                    return parts[1].strip()
    return None
