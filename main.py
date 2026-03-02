"""Entry point for LocalTranscribe — checks dependencies and launches app."""

import subprocess
import sys


def check_dependencies() -> None:
    """Fail fast if required packages are missing."""
    required = {
        "rumps": "rumps",
        "pynput": "pynput",
        "sounddevice": "sounddevice",
        "numpy": "numpy",
        "soundfile": "soundfile",
        "openai": "openai",
    }
    missing = []
    for module_name, package_name in required.items():
        try:
            __import__(module_name)
        except ImportError:
            missing.append(package_name)

    if missing:
        print(f"Missing dependencies: {', '.join(missing)}")
        print(f"Run: pip install {' '.join(missing)}")
        sys.exit(1)


def check_accessibility_permission() -> bool:
    """Check if Accessibility permission is granted using osascript."""
    script = 'tell application "System Events" to return UI elements enabled'
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return result.stdout.strip().lower() == "true"
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return False


def prompt_accessibility() -> None:
    """Trigger the macOS Accessibility permission dialog."""
    script = 'tell application "System Events" to get UI elements'
    try:
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            timeout=5,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass


def main() -> None:
    check_dependencies()

    # Check Accessibility permission (required for pynput global hotkeys)
    if not check_accessibility_permission():
        print(
            "\n[LocalTranscribe] Accessibility permission not granted.\n"
            "Please enable it:\n"
            "  System Settings > Privacy & Security > Accessibility\n"
            "  Add Terminal (or python3) to the allowed list.\n"
        )
        # Trigger the dialog so macOS shows the permission prompt
        prompt_accessibility()
        # Continue anyway — hotkey may work even without explicit permission
        # on some macOS versions; user will see the system prompt.

    from app import LocalTranscribeApp

    app = LocalTranscribeApp()
    app.run()


if __name__ == "__main__":
    main()
