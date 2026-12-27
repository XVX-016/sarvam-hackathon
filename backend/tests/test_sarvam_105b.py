import os
if os.getenv("UNSTUCK_LIVE_TESTS") != "true":
    import pytest
    pytest.skip("live Sarvam tests disabled by default", allow_module_level=True)
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
key = os.environ["SARVAM_API_KEY"]
client = SarvamAI(api_subscription_key=key)


def test_chat_basic():
    r = client.chat.completions_v2(
        model="sarvam-105b",
        messages=[{"role": "user", "content": "Reply with one word: hello"}],
    )
    print("105B basic:", r.choices[0].message.content)


def test_chat_tool_calling():
    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_facts",
                "description": "Return stored facts about the user.",
                "parameters": {"type": "object", "properties": {}, "required": []},
            },
        }
    ]
    r = client.chat.completions_v2(
        model="sarvam-105b",
        messages=[{"role": "user", "content": "Call get_facts to fetch my facts."}],
        tools=tools,
        tool_choice="auto",
    )
    msg = r.choices[0].message
    print("105B tool_calls:", getattr(msg, "tool_calls", None))
    print("105B content:", msg.content)


if __name__ == "__main__":
    test_chat_basic()
    test_chat_tool_calling()
    print("OK 105B")
