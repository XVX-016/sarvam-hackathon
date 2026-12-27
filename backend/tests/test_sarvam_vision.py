import os
if os.getenv("UNSTUCK_LIVE_TESTS") != "true":
    import pytest
    pytest.skip("live Sarvam tests disabled by default", allow_module_level=True)
from pathlib import Path
from dotenv import load_dotenv
from PIL import Image, ImageDraw
from sarvamai import SarvamAI

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

tmp = Path(__file__).resolve().parent / "vision_sample.png"


def make_sample():
    img = Image.new("RGB", (600, 200), "white")
    d = ImageDraw.Draw(img)
    d.text((20, 20), "Backend Intern at NovaStack Labs", fill="black")
    d.text((20, 60), "Apply by 15 March 2027 to careers@novastack.example", fill="black")
    d.text((20, 100), "Stipend 25000 INR per month", fill="black")
    img.save(tmp)


def test_vision():
    make_sample()
    with open(tmp, "rb") as f:
        job = client.doc_ai.parse(file=f, language="en-IN", output_format="md")
    print("Vision job_id:", job.job_id, "status:", job.status)
    # poll
    import time
    for _ in range(30):
        st = client.doc_ai.get_status(job.job_id)
        print("  status:", st.status)
        if st.status in ("completed", "partially_completed", "failed", "rejected"):
            break
        time.sleep(2)
    if st.status in ("completed", "partially_completed"):
        res = client.doc_ai.get_results(job.job_id)
        print("Vision result:", str(res)[:500])


if __name__ == "__main__":
    test_vision()
    print("OK Vision")
