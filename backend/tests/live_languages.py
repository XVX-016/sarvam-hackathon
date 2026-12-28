"""Opt-in check of the deployed demo. Uses five synthetic tasks with at most one format correction each."""
import http.cookiejar
import json
import sys
import urllib.parse
import urllib.request

BASE = "https://unstuck-beta.vercel.app/api/backend"
CASES = [
    ("Hindi", "कल की टीम प्रस्तुति की तैयारी के लिए तीन कदम हिंदी में लिखें।", 0x0900),
    ("Tamil", "நாளைய குழு விளக்கக்காட்சிக்குத் தயாராக மூன்று படிகளை தமிழில் எழுதுங்கள்.", 0x0B80),
    ("Telugu", "రేపటి బృంద ప్రదర్శనకు సిద్ధం కావడానికి మూడు దశలను తెలుగులో రాయండి.", 0x0C00),
    ("Kannada", "ನಾಳೆಯ ತಂಡದ ಪ್ರಸ್ತುತಿಗೆ ತಯಾರಾಗಲು ಮೂರು ಹಂತಗಳನ್ನು ಕನ್ನಡದಲ್ಲಿ ಬರೆಯಿರಿ.", 0x0C80),
    ("Malayalam", "നാളത്തെ ടീം അവതരണത്തിന് തയ്യാറാകാൻ മൂന്ന് ഘട്ടങ്ങൾ മലയാളത്തിൽ എഴുതുക.", 0x0D00),
]


def main():
    browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def post(path, **fields):
        with browser.open(BASE + path, urllib.parse.urlencode(fields).encode(), timeout=75) as response:
            return json.load(response)

    post("/session")
    failed = []
    for language, text, start in CASES:
        task = post("/tasks", text=text)
        if [step["tool"] for step in task["steps"]] != ["compose_result"]:
            sys.exit("Unexpected action plan. Stopping before execution.")
        path = "/tasks/" + task["task_id"]
        post(path + "/run")
        with browser.open(BASE + path, timeout=30) as response:
            saved = json.load(response)
        result = saved["steps"][0]["result"] or {}
        items = result.get("items", [])
        passed = (saved["status"] == "done" and result.get("source") == "sarvam"
                  and len(items) == 3 and len(set(items)) == 3
                  and all(any(start <= ord(c) < start + 128 for c in item) for item in items))
        print(language, "PASS" if passed else "FAIL", len(items), "items", flush=True)
        if not passed:
            print("Task status:", saved["status"], "Step status:", saved["steps"][0]["status"],
                  "Reason:", result.get("error", "Saved result did not match language or count checks."))
            failed.append(language)
    if failed:
        sys.exit("Failed: " + ", ".join(failed))


if __name__ == "__main__":
    main()
