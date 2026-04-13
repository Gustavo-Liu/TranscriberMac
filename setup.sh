#!/usr/bin/env bash
# LocalTranscribe — one-click setup script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==> LocalTranscribe Setup"
echo ""

# --- Find a working Python 3 with SSL support ---

find_python() {
    # Prefer Homebrew Python (always has SSL), then system python3
    local candidates=(
        /opt/homebrew/bin/python3
        /usr/local/bin/python3
        python3
    )
    for py in "${candidates[@]}"; do
        if command -v "$py" &>/dev/null; then
            # Check SSL module
            if "$py" -c "import ssl" 2>/dev/null; then
                echo "$py"
                return 0
            fi
        fi
    done
    return 1
}

PYTHON=$(find_python) || {
    echo "ERROR: No Python 3 with SSL support found."
    echo ""
    echo "Your current python3 is missing the ssl module, which pip needs"
    echo "to download packages from PyPI."
    echo ""
    echo "Fix: install Python via Homebrew (includes SSL by default):"
    echo "  brew install python@3.10"
    echo ""
    echo "If you use pyenv, rebuild with OpenSSL linked:"
    echo "  brew install openssl"
    echo "  PYTHON_CONFIGURE_OPTS=\"--with-openssl=\$(brew --prefix openssl)\" pyenv install 3.10"
    exit 1
}

PYTHON_VERSION=$("$PYTHON" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "Python: $PYTHON (version $PYTHON_VERSION)"

# --- Create virtual environment ---

VENV_DIR="$SCRIPT_DIR/.venv"
if [ ! -d "$VENV_DIR" ]; then
    echo ""
    echo "==> Creating virtual environment..."
    "$PYTHON" -m venv "$VENV_DIR"
fi

# Activate venv
source "$VENV_DIR/bin/activate"
echo "Using venv: $VENV_DIR"

# --- Install dependencies ---

echo ""
echo "==> Installing Python dependencies..."
pip install --upgrade pip --quiet
pip install -r requirements.txt

echo ""
echo "==> Checking icon assets..."
mkdir -p assets

# Generate placeholder icons using Python if Pillow is available
python3 - <<'PYEOF'
import os

assets_dir = os.path.join(os.getcwd(), "assets")

try:
    from PIL import Image, ImageDraw

    def make_icon(path, color, dot_color=None):
        size = 44
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        body_x1, body_y1 = 14, 4
        body_x2, body_y2 = 30, 24
        draw.rounded_rectangle(
            [body_x1, body_y1, body_x2, body_y2], radius=8, fill=color
        )
        draw.arc([8, 16, 36, 36], start=0, end=180, fill=color, width=2)
        draw.line([22, 34, 22, 40], fill=color, width=2)
        draw.line([16, 40, 28, 40], fill=color, width=2)
        if dot_color:
            draw.ellipse([32, 2, 42, 12], fill=dot_color)
        img = img.resize((22, 22), Image.LANCZOS)
        img.save(path)
        print(f"  Created: {path}")

    idle_path = os.path.join(assets_dir, "icon_idle.png")
    rec_path = os.path.join(assets_dir, "icon_recording.png")
    if not os.path.exists(idle_path):
        make_icon(idle_path, color=(0, 0, 0, 220))
    if not os.path.exists(rec_path):
        make_icon(rec_path, color=(0, 0, 0, 220), dot_color=(220, 50, 50, 255))

except ImportError:
    print("  Pillow not available — creating minimal placeholder icons")
    import struct, zlib

    def minimal_png(path, r, g, b):
        def chunk(name, data):
            c = zlib.crc32(name + data) & 0xFFFFFFFF
            return struct.pack(">I", len(data)) + name + data + struct.pack(">I", c)
        w, h = 22, 22
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        raw = b""
        for _ in range(h):
            raw += b"\x00" + bytes([r, g, b] * w)
        compressed = zlib.compress(raw)
        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", ihdr)
        png += chunk(b"IDAT", compressed)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as f:
            f.write(png)
        print(f"  Created placeholder: {path}")

    idle_path = os.path.join(assets_dir, "icon_idle.png")
    rec_path = os.path.join(assets_dir, "icon_recording.png")
    if not os.path.exists(idle_path):
        minimal_png(idle_path, 50, 50, 50)
    if not os.path.exists(rec_path):
        minimal_png(rec_path, 200, 50, 50)

PYEOF

echo ""
echo "==> Checking api file..."
if [ ! -f "api" ]; then
    cat > api <<'EOF'
OPEN_AI_API_KEY = sk-your-openai-api-key-here
EOF
    echo "  Created api file template. Edit it with your actual OpenAI API key."
else
    echo "  api file found."
fi

echo ""
echo "==> Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Ensure your OpenAI API key is in the 'api' file:"
echo "     OPEN_AI_API_KEY = sk-..."
echo ""
echo "  2. Grant Accessibility permission to Terminal (or python3):"
echo "     System Settings > Privacy & Security > Accessibility"
echo ""
echo "  3. Run the app:"
echo "     source .venv/bin/activate && python3 main.py"
echo ""
echo "  4. Press Ctrl+Option+M to start/stop recording."
