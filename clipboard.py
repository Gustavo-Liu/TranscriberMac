"""Write text to macOS clipboard."""

import subprocess


def copy_to_clipboard(text: str) -> None:
    """Copy text to clipboard using pbcopy (primary) or pyperclip (fallback)."""
    try:
        process = subprocess.Popen(
            ["pbcopy"],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        process.communicate(input=text.encode("utf-8"))
        if process.returncode == 0:
            return
    except (FileNotFoundError, OSError):
        pass

    # Fallback to pyperclip
    try:
        import pyperclip
        pyperclip.copy(text)
    except Exception as e:
        raise RuntimeError(f"Failed to copy to clipboard: {e}") from e
