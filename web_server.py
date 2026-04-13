"""FastAPI web server for LocalTranscribe — browser-based transcription."""

import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from config import load_api_key, load_config
from refiner import LLMRefiner
from transcriber import WhisperTranscriber

app = FastAPI(title="LocalTranscribe Web")

TEMPLATES_DIR = Path(__file__).parent / "templates"


# ---------------------------------------------------------------------------
# Startup: build shared clients once
# ---------------------------------------------------------------------------

_cfg = load_config()
_api_key = load_api_key()
_transcriber: WhisperTranscriber | None = None
_refiner: LLMRefiner | None = None

if _api_key:
    _transcriber = WhisperTranscriber(_api_key, _cfg.whisper)
    _refiner = LLMRefiner(_api_key, _cfg.refinement)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def index():
    html_path = TEMPLATES_DIR / "index.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="index.html not found")
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.get("/api/config")
async def get_config():
    """Return non-sensitive config so the UI can reflect current settings."""
    return {
        "refinement_enabled": _cfg.refinement.enabled,
        "whisper_model": _cfg.whisper.model,
        "language": _cfg.whisper.language,
        "has_api_key": bool(_api_key),
    }


@app.post("/api/transcribe")
async def transcribe(file: UploadFile = File(...)):
    """Accept an audio upload, return transcription (+ optional LLM refinement)."""
    if not _transcriber:
        raise HTTPException(
            status_code=503,
            detail="No API key configured. Add your OpenAI key to the 'api' file.",
        )

    # Preserve the original extension so Whisper recognises the format
    suffix = Path(file.filename or "audio.webm").suffix or ".webm"

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp_path = tmp.name
        content = await file.read()
        tmp.write(content)

    try:
        raw_text = _transcriber.transcribe(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {e}")
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

    if not raw_text:
        raise HTTPException(status_code=422, detail="Transcription returned empty result.")

    refined_text = raw_text
    if _refiner and _cfg.refinement.enabled:
        try:
            result = _refiner.refine(raw_text)
            if result:
                refined_text = result
        except Exception:
            pass  # fall back to raw on refinement failure

    return JSONResponse({
        "raw": raw_text,
        "text": refined_text,
        "refined": refined_text != raw_text,
    })


# ---------------------------------------------------------------------------
# Dev entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("web_server:app", host="0.0.0.0", port=8080, reload=True)
