import os
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv(Path(__file__).resolve().parents[3] / ".env")
_client = None


def client():
    global _client
    if _client is None:
        _client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"], timeout=30)
    return _client


def chat(messages, tools=None, tool_choice=None, model="sarvam-105b", max_tokens=4096, response_format=None):
    kwargs = {"model": model, "messages": messages, "max_tokens": max_tokens}
    if response_format is not None:
        kwargs["response_format"] = response_format
    if tools:
        kwargs["tools"] = tools
    if tool_choice:
        kwargs["tool_choice"] = tool_choice
    r = client().chat.completions_v2(**kwargs)
    return r.choices[0].message
