import os
from pathlib import Path
from app.sarvam import vision, stt

AUDIO_EXT = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".pdf", ".tiff"}


def ingest_file(path):
    p = Path(path)
    ext = p.suffix.lower()
    if ext in AUDIO_EXT:
        text = stt.transcribe(str(p))
        return {"type": "audio", "text": text}
    if ext in IMAGE_EXT:
        text = vision.parse_document(str(p))
        return {"type": "document", "text": text, "source": "sarvam_vision"}
    # fallback: read as text
    return {"type": "text", "text": p.read_text(encoding="utf-8", errors="ignore")}
