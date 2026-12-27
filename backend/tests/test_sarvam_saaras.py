import os
if os.getenv("UNSTUCK_LIVE_TESTS") != "true":
    import pytest
    pytest.skip("live Sarvam tests disabled by default", allow_module_level=True)
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

audio_path = Path(__file__).resolve().parent / "bulbul_sample.wav"


def test_saaras():
    if not audio_path.exists():
        print("Run test_sarvam_bulbul.py first to create", audio_path)
        return
    with open(audio_path, "rb") as f:
        r = client.speech_to_text.transcribe(file=f, model="saaras:v4", mode="transcribe")
    print("Saaras transcript:", r.transcript)


if __name__ == "__main__":
    test_saaras()
    print("OK Saaras")
