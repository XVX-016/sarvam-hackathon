import os, base64
if os.getenv("UNSTUCK_LIVE_TESTS") != "true":
    import pytest
    pytest.skip("live Sarvam tests disabled by default", allow_module_level=True)
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

out = Path(__file__).resolve().parent / "bulbul_sample.wav"


def test_bulbul():
    audio = client.text_to_speech.convert(
        text="Namaste, this is a test summary from Unstuck.",
        language_code="en-IN",
        model="bulbul:v4-flash",
        speaker="simran_en_customer",
    )
    # audio.audios is list of base64
    data = base64.b64decode("".join(audio.audios))
    out.write_bytes(data)
    print("Bulbul wrote", out, len(data), "bytes")
    assert len(data) > 100


if __name__ == "__main__":
    test_bulbul()
    print("OK Bulbul")
