# LocalTranscribe

A macOS menu bar app that transcribes speech to text using OpenAI Whisper. Press a global hotkey to start recording, press again to stop. The transcription is automatically copied to your clipboard.

Optionally, an LLM refinement step cleans up grammar, punctuation, and filler words before copying.

## Features

- Menu bar app with status bar icon and spinner animation during recording
- Global hotkey to toggle recording (default: `Ctrl + Option + M`)
- Speech-to-text via OpenAI Whisper API
- Optional LLM refinement (GPT-4o-mini) to clean up transcriptions
- Supports both English and Chinese transcription
- macOS system notifications for status updates
- Configurable via `config.json`

## Requirements

- macOS 12.0+
- Python 3.9+
- OpenAI API key

## Installation

### 1. Clone and install dependencies

```bash
git clone https://github.com/Gustavo-Liu/TranscriberMac.git
cd TranscriberMac
bash setup.sh
```

The setup script will:
- Install Python dependencies from `requirements.txt`
- Generate menu bar icons
- Create a template `api` file for your API key

### 2. Add your OpenAI API key

Edit the `api` file in the project root:

```
OPEN_AI_API_KEY = sk-your-actual-api-key
```

### 3. Grant macOS permissions

The app needs two permissions:

- **Accessibility**: required for global hotkey detection. Go to System Settings > Privacy & Security > Accessibility, and add Terminal (or your Python interpreter).
- **Microphone**: required for audio recording. macOS will prompt you on first use.

## Usage

### Run from terminal

```bash
python3 main.py
```

### Run as a macOS app (recommended)

Build a double-clickable `.app` bundle:

```bash
bash build_app.sh
```

Then double-click `LocalTranscribe.app` to launch. The app runs as a menu bar icon (no Dock icon).

### Auto-start on login (optional)

1. Open System Settings > General > Login Items
2. Add `LocalTranscribe.app`

### Recording

1. Press the hotkey (default: `Ctrl + Option + M`) to start recording
2. Press the hotkey again to stop
3. The transcription is copied to your clipboard automatically
4. A macOS notification shows a preview of the result

### Menu bar options

Click the menu bar icon to access:

- **Hotkey display**: shows the current hotkey combination
- **Settings**: update your OpenAI API key
- **Enable/Disable LLM Refinement**: toggle the post-transcription cleanup step
- **Quit**: exit the app

## Configuration

Edit `config.json` to customize behavior:

```json
{
  "hotkey": {
    "modifiers": ["ctrl", "alt"],
    "key": "m"
  },
  "whisper": {
    "model": "whisper-1",
    "language": null
  },
  "refinement": {
    "enabled": true,
    "model": "gpt-4o-mini",
    "system_prompt": "Clean up this transcription. Fix grammar and punctuation, remove filler words. Output only the cleaned text."
  },
  "audio": {
    "sample_rate": 16000,
    "channels": 1,
    "temp_file": "/tmp/localtranscribe.wav"
  },
  "ui": {
    "show_preview_notification": true,
    "preview_truncate_chars": 80
  }
}
```

| Field | Description |
|---|---|
| `hotkey.modifiers` | Modifier keys: `alt`, `cmd`, `ctrl`, `shift` |
| `hotkey.key` | Trigger key (single character) |
| `whisper.language` | ISO language code (e.g. `"en"`, `"zh"`). `null` for auto-detect |
| `refinement.enabled` | Toggle LLM cleanup of transcriptions |
| `refinement.model` | OpenAI model for refinement |
| `refinement.system_prompt` | Custom instructions for the refinement step |
| `audio.sample_rate` | Recording sample rate in Hz |
| `ui.show_preview_notification` | Show macOS notification with transcription preview |
| `ui.preview_truncate_chars` | Max characters shown in the notification preview |

## Project Structure

```
├── main.py          # Entry point, dependency and permission checks
├── app.py           # Menu bar app (rumps), pipeline orchestration
├── recorder.py      # Audio recording via sounddevice
├── transcriber.py   # OpenAI Whisper API client
├── refiner.py       # Optional LLM refinement via GPT
├── clipboard.py     # Clipboard integration (pbcopy)
├── hotkey.py        # Global hotkey listener (pynput)
├── notifier.py      # macOS system notifications
├── overlay.py       # Floating GIF overlay during recording
├── spinner.py       # Status bar spinning animation
├── config.py        # Configuration management
├── config.json      # User configuration (git-ignored)
├── api              # API key file (git-ignored)
├── setup.sh         # One-click setup script
├── build_app.sh     # Build .app bundle
└── assets/          # Menu bar icons
```

## Troubleshooting

**Hotkey not working**: make sure Accessibility permission is granted to the correct app (Terminal, Python, or LocalTranscribe.app).

**No transcription result**: check that your OpenAI API key is valid and has Whisper API access.

**App logs**: when running as `.app`, logs are written to `~/Library/Logs/LocalTranscribe.log`.
