import re


def restricted(request):
    text = request.casefold()
    return re.search(r"\b(no|never|without|avoid|do not|don't|only|checklist|steps|summarize|summary)\b", text) is not None


def application_requested(request):
    text = request.casefold()
    # A pasted job or internship posting should run the application workflow even
    # when its text contains phrases such as "do not send attachments".
    if re.search(r"\b(?:intern|internship|job|position|role)\b", text) and re.search(
            r"\b(?:apply|application|resume|requirements|how to)\b", text):
        return True
    if restricted(text):
        return False
    return bool(re.search(
        r"\bapply\s+(?:for|to)\b.*\b(?:internship|job|position|role)\b|\b(?:internship|job) application\b|"
        r"\bprepare my application\b|\bintern(?:ship)?\b.*\bapply\b|^[a-z -]+ internship\b|"
        r"इंटर्नशिप.*आवेदन", text, re.S))


def plan(goal, extracted, facts, file_path=None, audio_path=None, *, request=None):
    request = goal if request is None else request
    if not application_requested(request):
        steps = []
        for tool, path in (("parse_document", file_path), ("transcribe_audio", audio_path)):
            if path:
                steps.append({"tool": tool, "args": {"path": path}, "depends_on": [], "risk": "low"})
        if not restricted(request) and re.match(r"(?i)^(?:please )?(?:schedule|book|arrange)\b.*\b(?:meeting|event|appointment)\b", request):
            start = len(steps)
            steps.extend([
                {"tool": "ask_user", "args": {"blocker_type": "event_time", "original_text": request,
                 "question": "Confirm the meeting date, time and UTC offset (for example 2027-01-12T15:00:00+05:30)."},
                 "depends_on": list(range(start)), "risk": "low"},
                {"tool": "create_calendar_event", "args": {"title": goal, "time_step": start},
                 "depends_on": [start], "risk": "medium"},
                {"tool": "verify", "args": {}, "depends_on": [start + 1], "risk": "low"},
            ])
            return steps
        steps.append({"tool": "compose_result", "args": {"original_text": request},
                      "depends_on": list(range(len(steps))), "risk": "low"})
        return steps
    steps = []
    # 0: get_facts
    steps.append({"tool": "get_facts", "args": {}, "depends_on": [], "risk": "low"})
    # parse document
    parse_idx = None
    if file_path:
        parse_idx = len(steps)
        steps.append({"tool": "parse_document", "args": {"path": file_path}, "depends_on": [], "risk": "low"})
    # transcribe audio
    transcribe_idx = None
    if audio_path:
        transcribe_idx = len(steps)
        steps.append({"tool": "transcribe_audio", "args": {"path": audio_path}, "depends_on": [], "risk": "low"})
    # classify blocker (depends on get_facts + parse/transcribe)
    classify_idx = len(steps)
    deps = [0]
    if parse_idx is not None:
        deps.append(parse_idx)
    if transcribe_idx is not None:
        deps.append(transcribe_idx)
    steps.append({"tool": "classify_blocker", "args": {}, "depends_on": deps, "risk": "low"})
    # tailor resume (depends on get_facts + parse)
    tailor_deps = [0, len(steps) + 1]
    if parse_idx is not None:
        tailor_deps.append(parse_idx)
    tailor_idx = len(steps)
    steps.append({"tool": "tailor_resume", "args": {}, "depends_on": tailor_deps, "risk": "low"})
    # ask_user (depends on classify_blocker)
    ask_idx = len(steps)
    steps.append({"tool": "ask_user", "args": {"question": "What is missing?", "blocker_type": "missing_info"},
                  "depends_on": [classify_idx], "risk": "low"})
    # create_gmail_draft (depends on tailor + ask_user)
    gmail_idx = len(steps)
    steps.append({"tool": "create_gmail_draft", "args": {}, "depends_on": [tailor_idx, ask_idx], "risk": "medium"})
    # verify (depends on gmail draft)
    verify_idx = len(steps)
    steps.append({"tool": "verify", "args": {}, "depends_on": [gmail_idx], "risk": "low"})
    summary_deps = [verify_idx]
    if extracted.get("deadline") and re.search(r"\b(calendar|schedule|reminder)\b", request.lower()):
        calendar_idx = len(steps)
        steps.append({"tool": "create_calendar_event", "args": {}, "depends_on": [], "risk": "medium"})
        summary_deps.append(len(steps))
        steps.append({"tool": "verify", "args": {}, "depends_on": [calendar_idx], "risk": "low"})
    steps.append({"tool": "speak_summary", "args": {}, "depends_on": summary_deps, "risk": "low"})
    return steps
