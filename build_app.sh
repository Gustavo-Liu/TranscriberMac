#!/usr/bin/env bash
# build_app.sh — Creates LocalTranscribe.app bundle in the current directory.
# Run once from the project root: bash build_app.sh
# After that, double-click LocalTranscribe.app from Finder.

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
APP_NAME="LocalTranscribe"
APP_DIR="$PROJECT_ROOT/$APP_NAME.app"
CONTENTS="$APP_DIR/Contents"
MACOS="$CONTENTS/MacOS"
RESOURCES="$CONTENTS/Resources"

echo "==> Building $APP_NAME.app in $PROJECT_ROOT"

# ── 1. Scaffold directory structure ──────────────────────────────────────────
rm -rf "$APP_DIR"
mkdir -p "$MACOS" "$RESOURCES"

# ── 2. Bake in project path (allows app to work from /Applications too) ──────
echo "$PROJECT_ROOT" > "$RESOURCES/project_root.txt"

# ── 3. Shell launcher ─────────────────────────────────────────────────────────
cat > "$MACOS/$APP_NAME" << 'LAUNCHER'
#!/usr/bin/env bash
# LocalTranscribe launcher — runs the Python app from the baked-in project dir.

# Resolve project root from sidecar file (works even after moving .app)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT_FILE="$SCRIPT_DIR/../Resources/project_root.txt"

if [[ ! -f "$PROJECT_ROOT_FILE" ]]; then
    osascript -e 'display alert "LocalTranscribe" message "project_root.txt not found inside the app bundle. Please re-run build_app.sh." as critical'
    exit 1
fi

PROJECT_ROOT="$(cat "$PROJECT_ROOT_FILE")"

if [[ ! -d "$PROJECT_ROOT" ]]; then
    osascript -e "display alert \"LocalTranscribe\" message \"Project directory not found:\\n$PROJECT_ROOT\\n\\nIf you moved the project, re-run build_app.sh from the new location.\" as critical"
    exit 1
fi

# ── Discover Python interpreter (priority order) ─────────────────────────────
PYTHON=""

# 1. venv inside project
for VENV in venv .venv; do
    CANDIDATE="$PROJECT_ROOT/$VENV/bin/python3"
    if [[ -x "$CANDIDATE" ]]; then
        PYTHON="$CANDIDATE"
        break
    fi
done

# 2. Python.org framework (most common for macOS users who installed from python.org)
if [[ -z "$PYTHON" ]]; then
    for FRAMEWORK_PY in \
        /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 \
        /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 \
        /Library/Frameworks/Python.framework/Versions/3.11/bin/python3 \
        /Library/Frameworks/Python.framework/Versions/3.10/bin/python3; do
        if [[ -x "$FRAMEWORK_PY" ]]; then
            PYTHON="$FRAMEWORK_PY"
            break
        fi
    done
fi

# 3. Homebrew python
if [[ -z "$PYTHON" ]]; then
    for BREW_PY in \
        /opt/homebrew/bin/python3 \
        /usr/local/bin/python3; do
        if [[ -x "$BREW_PY" ]]; then
            PYTHON="$BREW_PY"
            break
        fi
    done
fi

# 4. PATH fallback
if [[ -z "$PYTHON" ]]; then
    PYTHON="$(command -v python3 2>/dev/null || true)"
fi

if [[ -z "$PYTHON" ]]; then
    osascript -e 'display alert "LocalTranscribe" message "Python 3 not found. Install Python from python.org or via Homebrew." as critical'
    exit 1
fi

# ── Verify rumps is importable ────────────────────────────────────────────────
if ! "$PYTHON" -c "import rumps" 2>/dev/null; then
    osascript -e "display alert \"LocalTranscribe\" message \"Required Python packages are not installed for:\\n$PYTHON\\n\\nOpen Terminal and run:\\n  pip3 install rumps pynput sounddevice numpy soundfile openai\" as critical"
    exit 1
fi

# ── Redirect output to log file ───────────────────────────────────────────────
LOG_DIR="$HOME/Library/Logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/LocalTranscribe.log"
exec >> "$LOG_FILE" 2>&1
echo "──────────────────────────────────────────"
echo "$(date '+%Y-%m-%d %H:%M:%S') LocalTranscribe starting"
echo "Python: $PYTHON"
echo "Project: $PROJECT_ROOT"

# ── Launch ────────────────────────────────────────────────────────────────────
cd "$PROJECT_ROOT"
exec "$PYTHON" main.py
LAUNCHER

chmod +x "$MACOS/$APP_NAME"

# ── 4. Info.plist ─────────────────────────────────────────────────────────────
cat > "$CONTENTS/Info.plist" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key>
    <string>LocalTranscribe</string>
    <key>CFBundleDisplayName</key>
    <string>LocalTranscribe</string>
    <key>CFBundleExecutable</key>
    <string>LocalTranscribe</string>
    <key>CFBundleIdentifier</key>
    <string>com.localuser.localtranscribe</string>
    <key>CFBundleVersion</key>
    <string>1.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleSignature</key>
    <string>????</string>
    <key>CFBundleIconFile</key>
    <string>AppIcon</string>
    <key>LSUIElement</key>
    <true/>
    <key>LSMinimumSystemVersion</key>
    <string>12.0</string>
    <key>NSMicrophoneUsageDescription</key>
    <string>LocalTranscribe needs microphone access to record audio for transcription.</string>
    <key>NSAccessibilityUsageDescription</key>
    <string>LocalTranscribe needs Accessibility access to listen for the global hotkey.</string>
    <key>NSAppleEventsUsageDescription</key>
    <string>LocalTranscribe uses AppleScript to check Accessibility permissions.</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
PLIST

# ── 5. Generate AppIcon.icns from assets/icon_idle.png ───────────────────────
ICON_SRC="$PROJECT_ROOT/assets/icon_idle.png"

if [[ -f "$ICON_SRC" ]]; then
    echo "==> Generating AppIcon.icns from $ICON_SRC"
    ICONSET_DIR="$(mktemp -d)/AppIcon.iconset"
    mkdir -p "$ICONSET_DIR"

    # Generate all required icon sizes using sips (built into macOS)
    declare -a SIZES=(16 32 64 128 256 512 1024)
    for SIZE in "${SIZES[@]}"; do
        sips -z "$SIZE" "$SIZE" "$ICON_SRC" --out "$ICONSET_DIR/icon_${SIZE}x${SIZE}.png" --setProperty format png > /dev/null 2>&1
    done

    # Create @2x variants (Retina)
    sips -z 32   32   "$ICON_SRC" --out "$ICONSET_DIR/icon_16x16@2x.png"   --setProperty format png > /dev/null 2>&1
    sips -z 64   64   "$ICON_SRC" --out "$ICONSET_DIR/icon_32x32@2x.png"   --setProperty format png > /dev/null 2>&1
    sips -z 256  256  "$ICON_SRC" --out "$ICONSET_DIR/icon_128x128@2x.png" --setProperty format png > /dev/null 2>&1
    sips -z 512  512  "$ICON_SRC" --out "$ICONSET_DIR/icon_256x256@2x.png" --setProperty format png > /dev/null 2>&1
    sips -z 1024 1024 "$ICON_SRC" --out "$ICONSET_DIR/icon_512x512@2x.png" --setProperty format png > /dev/null 2>&1

    iconutil -c icns "$ICONSET_DIR" -o "$RESOURCES/AppIcon.icns"
    rm -rf "$(dirname "$ICONSET_DIR")"
    echo "==> AppIcon.icns created"
else
    echo "==> Warning: $ICON_SRC not found, skipping icon generation"
fi

# ── 6. Ad-hoc code sign + clear quarantine (allows double-click without Gatekeeper block) ──
codesign --force --deep --sign - "$APP_DIR"
xattr -dr com.apple.quarantine "$APP_DIR" 2>/dev/null || true

echo ""
echo "✓ Done! $APP_NAME.app is ready."
echo ""
echo "Next steps:"
echo "  1. Double-click LocalTranscribe.app to launch"
echo "  2. Grant Accessibility permission when prompted:"
echo "     System Settings > Privacy & Security > Accessibility"
echo "  3. Check ~/Library/Logs/LocalTranscribe.log if something goes wrong"
echo ""
echo "Optional — install system-wide:"
echo "  cp -R \"$APP_DIR\" /Applications/"
