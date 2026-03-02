#!/usr/bin/env bash
# LocalTranscribe — one-click setup script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==> LocalTranscribe Setup"
echo ""

# Check Python 3
if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 not found. Install Python 3.9+ from https://python.org"
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "Python version: $PYTHON_VERSION"

# Install/upgrade pip packages
echo ""
echo "==> Installing Python dependencies..."
python3 -m pip install --upgrade pip --quiet
python3 -m pip install -r requirements.txt

echo ""
echo "==> Checking icon assets..."
mkdir -p assets

# Generate placeholder icons using Python if Pillow is available
python3 - <<'PYEOF'
import os
import sys

assets_dir = os.path.join(os.path.dirname(os.path.abspath(".")), "assets")
# Resolve to current dir's assets
assets_dir = os.path.join(os.getcwd(), "assets")

try:
    from PIL import Image, ImageDraw
    print("  Pillow available — generating icons...")

    def make_icon(path, color, dot_color=None):
        size = 44
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Microphone body
        body_x1, body_y1 = 14, 4
        body_x2, body_y2 = 30, 24
        draw.rounded_rectangle(
            [body_x1, body_y1, body_x2, body_y2],
            radius=8,
            fill=color,
        )

        # Stand / arm
        draw.arc([8, 16, 36, 36], start=0, end=180, fill=color, width=2)
        draw.line([22, 34, 22, 40], fill=color, width=2)
        draw.line([16, 40, 28, 40], fill=color, width=2)

        # Red dot for recording state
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
    print("  Pillow not available — creating minimal 1x1 placeholder icons")
    # Write a tiny valid 22x22 PNG (white square with transparency)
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
    echo "  Creating api file template..."
    cat > api <<'EOF'
OPEN_AI_API_KEY = sk-your-openai-api-key-here
EOF
    echo "  Edit 'api' and replace with your actual OpenAI API key."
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
echo "     python3 main.py"
echo ""
echo "  4. Press Option+Cmd+R to start/stop recording."
