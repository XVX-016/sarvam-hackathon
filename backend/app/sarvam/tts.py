import os, base64
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv(Path(__file__).resolve().parents[3] / ".env")
_client = None


def client():
    global _client
    if _client is None:
        _client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
    return _client


def speak(text, language_code="en-IN", model="bulbul:v4-flash", speaker="simran_en_customer"):
    audio = client().text_to_speech.convert(text=text, language_code=language_code, model=model, speaker=speaker)
    return base64.b64decode("".join(audio.audios))
