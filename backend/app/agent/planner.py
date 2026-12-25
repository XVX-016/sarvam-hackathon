import json


def plan(goal, extracted, facts, file_path=None, audio_path=None):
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
    tailor_deps = [0]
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
    # create_calendar_event (independent, run ASAP)
    cal_idx = len(steps)
    cal_deps = []
    if parse_idx is not None:
        pass
    steps.append({"tool": "create_calendar_event", "args": {}, "depends_on": cal_deps, "risk": "medium"})
    # speak_summary (depends on verify)
    steps.append({"tool": "speak_summary", "args": {}, "depends_on": [verify_idx], "risk": "low"})
    return steps
