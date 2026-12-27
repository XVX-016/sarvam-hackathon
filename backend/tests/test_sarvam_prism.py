import os
if os.getenv("UNSTUCK_LIVE_TESTS") != "true":
    import pytest
    pytest.skip("live Sarvam tests disabled by default", allow_module_level=True)
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])


def test_prism():
    r = client.decisions.create(
        model="sarvam-prism",
        state="User uploaded an internship screenshot. Role: Backend Intern. Deadline missing. Availability unknown.",
        questions={
            "blocker_type": {
                "type": "choice",
                "instructions": "What is the main blocker?",
                "criteria": {
                    "missing_info": "Information needed from the user",
                    "needs_approval": "Needs user approval",
                    "none": "No blocker",
                },
            },
            "urgent": {
                "type": "noul",
                "instructions": "Is this urgent?",
            },
        },
    )
    print("Prism:", r.answers)


if __name__ == "__main__":
    test_prism()
    print("OK Prism")
