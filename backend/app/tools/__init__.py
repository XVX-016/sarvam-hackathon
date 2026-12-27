import os
from pathlib import Path
from app.db import store
from app.sarvam import vision, stt, prism, tts
from app.tools import gmail, calendar, resume, github, mock_store
from app.agent import policy


def _demo():
    return os.environ.get("DEMO_MODE", "true").lower() == "true"


def execute(tool, args, ctx):
    args = args or {}
    task_id = ctx.get("task_id")
    step_id = ctx.get("step_id")

    if tool == "compose_result":
        from app.agent.deliverable import compose
        documents = [r["text"] for r in ctx["results"].values() if r.get("text")]
        return compose(args["original_text"], documents)

    if tool == "parse_document":
        path = args.get("path") or ctx.get("file_path")
        from app.agent.ingest import ingest_file
        return ingest_file(path)

    if tool == "transcribe_audio":
        path = args.get("path") or ctx.get("audio_path")
        transcript = stt.transcribe(path)
        return {"transcript": transcript}

    if tool == "get_facts":
        return {"facts": store.get_facts(ctx.get("user_id"))}

    if tool == "save_fact":
        store.save_fact(args["key"], args["value"], args.get("source", "user reply"), ctx.get("user_id"))
        return {"saved": args["key"]}

    if tool == "classify_blocker" and policy.offline_demo():
        return {"blocker_type": "missing_info", "source": "offline_demo"}

    if tool == "classify_blocker":
        state = args.get("state") or ctx.get("state", "")
        questions = {
            "blocker_type": {
                "type": "choice",
                "instructions": "What is the main blocker for this task?",
                "criteria": {
                    "missing_info": "Information needed from the user",
                    "needs_decision": "A decision needed from the user",
                    "needs_approval": "Needs explicit user approval",
                    "missing_access": "Missing access or credentials",
                    "dependency": "Waiting on an external dependency",
                    "unclear_goal": "Goal is unclear",
                    "too_large": "Task is too large",
                    "none": "No blocker",
                },
            }
        }
        answers = prism.decide(state, questions)
        bt = answers["blocker_type"]
        top = bt.choice
        prob = bt.probabilities.get(top, 0)
        # threshold: if top prob < 0.75, treat as unclear (ask)
        if prob < policy.PRISM_THRESHOLD:
            top = "unclear_goal"
        return {"blocker_type": top, "probability": prob, "all": {k: v.probabilities for k, v in answers.items()}}

    if tool == "tailor_resume" and policy.offline_demo():
        replies = [result["answer"] for result in ctx["results"].values() if result.get("answer")]
        return {"resume_text": "# Application evidence\n\n" + "\n".join(replies), "source": "offline_demo"}

    if tool == "tailor_resume":
        job_text = args.get("job_text") or ctx.get("ingested_text", "")
        r = resume.tailor(job_text, role=args.get("role"), requirements=args.get("requirements"),
                          replies=[result["answer"] for result in ctx["results"].values() if result.get("answer")],
                          user_id=ctx.get("user_id"))
        return r

    if tool == "create_gmail_draft":
        res = gmail.create_draft(
            to=args.get("to", ""),
            subject=args.get("subject", "Application"),
            body=args.get("body", ""),
            attachment_path=args.get("attachment_path"),
        )
        return res

    if tool == "create_calendar_event":
        res = calendar.create_event(
            title=args.get("title", "Reminder"),
            start=args.get("start", ""),
            description=args.get("description", ""),
            end=args.get("end"),
        )
        return res

    if tool == "create_github_repo":
        return github.create_repo(
            name=args.get("name", ""),
            description=args.get("description", ""),
            private=args.get("private", False),
        )

    if tool == "create_github_issues":
        return github.create_issues(
            repo=args.get("repo", ""),
            issues=args.get("issues", []),
        )

    if tool == "ask_user":
        q = args.get("question", "What is missing?")
        bid = store.add_blocker(task_id, ctx.get("user_id"), step_id, args.get("blocker_type", "missing_info"), q)
        return {"blocker_id": bid, "question": q}

    if tool == "verify":
        # verify a gmail draft, calendar event, GitHub repo, or GitHub issue exists
        draft_id = args.get("draft_id")
        event_id = args.get("event_id")
        repo = args.get("repo")
        issue_number = args.get("issue_number")
        if draft_id is not None:
            d = gmail.get_draft(draft_id)
            ok = d is not None
            store.log_action(step_id, {"verify": "gmail_draft", "id": draft_id}, {"exists": ok}, verified=ok)
            return {"verified": ok, "type": "gmail_draft", "id": draft_id}
        if event_id is not None:
            ev = calendar.get_event(event_id)
            ok = ev is not None
            store.log_action(step_id, {"verify": "calendar_event", "id": event_id}, {"exists": ok}, verified=ok)
            return {"verified": ok, "type": "calendar_event", "id": event_id}
        if repo is not None and issue_number is not None:
            issue = github.get_issue(repo, issue_number)
            ok = issue is not None
            store.log_action(step_id, {"verify": "github_issue", "repo": repo, "number": issue_number}, {"exists": ok}, verified=ok)
            return {"verified": ok, "type": "github_issue", "repo": repo, "number": issue_number}
        if repo is not None:
            repository = github.get_repo(repo)
            ok = repository is not None
            store.log_action(step_id, {"verify": "github_repo", "repo": repo}, {"exists": ok}, verified=ok)
            return {"verified": ok, "type": "github_repo", "repo": repo}
        return {"verified": False, "reason": "nothing to verify"}

    if tool == "speak_summary" and policy.offline_demo():
        calendar_verified = any(r.get("verified") and r.get("type") == "calendar_event" for r in ctx["results"].values())
        summary = "Mock draft and calendar event verified." if calendar_verified else "Mock email draft verified."
        return {"summary": summary + " No email was sent.", "source": "offline_demo"}

    if tool == "speak_summary":
        text = args.get("text", "")
        audio = tts.speak(text)
        out_dir = Path(__file__).resolve().parents[2] / "data" / "audio"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"summary_{task_id or 'x'}.wav"
        out_path.write_bytes(audio)
        return {"audio_path": str(out_path), "bytes": len(audio)}

    raise ValueError(f"Unknown tool: {tool}")
