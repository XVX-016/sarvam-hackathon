import os, hashlib, json
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv(Path(__file__).resolve().parents[3] / ".env")
_client = None
CACHE_DIR = Path(__file__).resolve().parents[2] / "cache" / "stt"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def client():
    global _client
    if _client is None:
        _client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
    return _client


def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def transcribe(path, mode="transcribe", model="saaras:v4"):
    h = file_hash(path)
    cache_file = CACHE_DIR / (h + ".json")
    if cache_file.exists():
        return json.loads(cache_file.read_text())["transcript"]
    with open(path, "rb") as f:
        r = client().speech_to_text.transcribe(file=f, model=model, mode=mode)
    transcript = r.transcript
    cache_file.write_text(json.dumps({"transcript": transcript}))
    return transcript
