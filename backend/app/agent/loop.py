import json
from pathlib import Path
from app.db import store
from app.tools import execute
from app.agent import policy
from app.agent.deliverable import InvalidDeliverable

MAX_TURNS = policy.MAX_TURNS


def _load(task_id, user_id):
    return store.get_task(task_id, user_id)


def _ready_indices(steps):
    done_ids = {s["id"] for s in steps if s["status"] in ("done", "skipped")}
    # map index -> step
    ready = []
    for i, s in enumerate(steps):
        if s["status"] not in ("pending", "approved"):
            continue
        deps = s.get("depends_on") or []
        # depends_on are indices
        dep_ok = True
        for d in deps:
            if isinstance(d, int):
                if d >= len(steps) or steps[d]["status"] not in ("done", "skipped"):
                    dep_ok = False
                    break
            else:
                # treat as step id
                if d not in done_ids:
                    dep_ok = False
                    break
        if dep_ok:
            ready.append(i)
    return ready


def _build_ctx(task, steps, results, ingested_text, extracted):
    return {
        "task_id": task["id"],
        "user_id": task.get("user_id"),
        "steps": steps,
        "results": results,
        "ingested_text": ingested_text,
        "extracted": extracted,
        "file_path": task.get("source_file"),
    }


def run_task(task_id, user_id):
    task = _load(task_id, user_id)
    if not task:
        return {"error": "not found"}

    if task["status"] == "done":
        return task

    context = next((step["args"] for step in task["steps"]
                    if step["tool"] == "classify_blocker"), {})
    evidence = [
        (step["result"] or {}).get("text") or (step["result"] or {}).get("transcript")
        for step in task["steps"] if step["tool"] in {"parse_document", "transcribe_audio"}
    ]
    ingested_text = "\n\n".join(part for part in [context.get("original_text"), *evidence] if part)
    extracted = context.get("extracted") or {"goal": task["goal"]}

    store.update_task_status(task_id, user_id, "running")
    task = _load(task_id, user_id)

    steps = task["steps"]
    results = {}  # index -> result dict
    # preload any existing results
    for i, s in enumerate(steps):
        if s.get("result"):
            results[i] = s["result"]

    for turn in range(MAX_TURNS):
        task = _load(task_id, user_id)
        steps = task["steps"]
        ready = _ready_indices(steps)
        if not ready:
            statuses = {step["status"] for step in steps}
            if "awaiting_approval" in statuses:
                store.update_task_status(task_id, user_id, "awaiting_approval")
            elif statuses & {"blocked", "failed", "rejected"}:
                store.update_task_status(task_id, user_id, "blocked")
            break

        # if task already awaiting_approval/blocked from previous, stop
        if task["status"] in ("awaiting_approval", "blocked"):
            # but still try independent ready steps if blocked (rule 9): continue if not approval
            if task["status"] == "awaiting_approval":
                break

        progressed = False
        for i in ready:
            step = steps[i]
            sid = step["id"]
            tool = step["tool"]
            args = dict(step.get("args") or {})
            risk = policy.risk_for(tool)
            if step.get("risk") == "high":
                risk = "high"

            ctx = _build_ctx(task, steps, results, ingested_text, extracted)
            ctx["step_id"] = sid
            ctx["state"] = ingested_text or task["goal"]

            # derived args
            if tool == "tailor_resume":
                if not args.get("job_text"):
                    args["job_text"] = ingested_text or task["goal"]
                if not args.get("role"):
                    args["role"] = extracted.get("role")
                if not args.get("requirements"):
                    args["requirements"] = extracted.get("requirements")

            if tool == "create_calendar_event":
                if not args.get("title"):
                    args["title"] = f"Apply: {extracted.get('role') or task['goal']}"
                if "time_step" in args:
                    args["start"] = results[args["time_step"]]["answer"].strip()
                if not args.get("start"):
                    args["start"] = task.get("deadline") or ""
                if not args.get("description"):
                    args["description"] = task["goal"]

            if tool == "create_gmail_draft":
                # gather resume text from tailor_resume result
                resume_text = ""
                for j, st in enumerate(steps):
                    if st["tool"] == "tailor_resume" and results.get(j):
                        resume_text = results[j].get("resume_text", "")
                facts = store.get_facts(user_id)
                user_email = ""
                for k, v in facts.items():
                    if "email" in k.lower():
                        user_email = v.get("value", "")
                if not args.get("to"):
                    args["to"] = user_email or ("recipient@example.com" if policy.offline_demo() else "")
                if not args.get("subject"):
                    args["subject"] = f"Application: {extracted.get('role') or task['goal']}"
                if not args.get("body"):
                    role = extracted.get("role")
                    opening = f"I would like to apply for the following role: {role}." if role else "I would like to apply for this opportunity."
                    evidence = resume_text.removeprefix("# Application evidence\n\n")
                    args["body"] = (
                        f"Dear hiring team,\n\n{opening}\n\n{evidence}\n\n"
                        "Thank you for considering my application."
                    )
                if not args.get("attachment_path"):
                    # save resume to file
                    out_dir = Path(__file__).resolve().parents[2] / "data" / "resumes"
                    out_dir.mkdir(parents=True, exist_ok=True)
                    rpath = out_dir / f"resume_{task_id}.md"
                    rpath.write_text(resume_text, encoding="utf-8")
                    args["attachment_path"] = str(rpath)

            if tool == "verify":
                if "draft_id" not in args and "event_id" not in args:
                    for dependency in step.get("depends_on", []):
                        result = results.get(dependency, {})
                        for receipt in ("draft_id", "event_id"):
                            if result.get(receipt):
                                args[receipt] = result[receipt]

            if tool == "speak_summary":
                if not args.get("text"):
                    done = [st["tool"] for st in steps if st["status"] == "done"]
                    blocked = [st["tool"] for st in steps if st["status"] == "blocked"]
                    failed = [st["tool"] for st in steps if st["status"] == "failed"]
                    args["text"] = f"Done: {', '.join(done)}. Waiting: {', '.join(blocked)}. Failed: {', '.join(failed)}."

            # approval gate
            if risk == "high" and step["status"] != "approved":
                if not store.transition_step(sid, "pending", "awaiting_approval", user_id=user_id, args=args):
                    continue
                store.update_task_status(task_id, user_id, "awaiting_approval")
                # stop loop; wait for approval
                return _load(task_id, user_id)

            # classify_blocker result -> skip ask_user if no blocker
            if tool == "classify_blocker":
                try:
                    res = execute(tool, args, ctx)
                except Exception:
                    res = {"blocker_type": "unclear_goal", "error": "Could not classify the blocker."}
                results[i] = res
                store.update_step(sid, status="done", result=res, attempts=step.get("attempts", 0) + 1)
                progressed = True
                continue

            # ask_user -> blocker (skip if classify says none)
            if tool == "ask_user":
                cb_result = None
                for j, st in enumerate(steps):
                    if st["tool"] == "classify_blocker" and results.get(j):
                        cb_result = results[j]
                if (cb_result or {}).get("blocker_type") == "none" and not extracted.get("missing"):
                    store.update_step(sid, status="skipped", result={"skipped": True})
                    progressed = True
                    continue
                missing = extracted.get("missing") or []
                if missing and (not args.get("question") or args.get("question") == "What is missing?"):
                    args["question"] = f"What is the {missing[0]}?"
                if args.get("question") == "What is missing?" or (policy.offline_demo() and missing):
                    args["question"] = "Which project should the application highlight? Describe what you built and who it helped."
                args["blocker_type"] = (cb_result or {}).get("blocker_type", args.get("blocker_type", "missing_info"))
                res = execute(tool, args, ctx)
                results[i] = res
                store.update_step(sid, status="blocked", result=res, attempts=step.get("attempts", 0) + 1)
                store.update_task_status(task_id, user_id, "blocked")
                progressed = True
                continue

            # execute
            attempts = step.get("attempts", 0)
            if not store.transition_step(sid, step["status"], "running", user_id=user_id):
                continue
            try:
                res = execute(tool, args, ctx)
                if tool == "verify" and not res.get("verified"):
                    raise RuntimeError("External result could not be verified")
                results[i] = res
                store.update_step(sid, status="done", args=args, result=res, attempts=attempts + 1)
                store.log_action(sid, args, res, verified=False)
                progressed = True
            except Exception as e:
                attempts += 1
                if tool == "speak_summary":
                    store.update_step(sid, status="skipped", result={"error": "Voice briefing unavailable."}, attempts=attempts)
                    progressed = True
                    continue
                if risk == "low" and tool != "compose_result" and attempts < 3:
                    store.update_step(sid, status="pending", attempts=attempts)
                    progressed = True
                else:
                    # block with explanation
                    res = {"error": ("Could not produce the requested result. Check the request and Sarvam configuration."
                                     if tool == "compose_result" and not isinstance(e, InvalidDeliverable) else str(e))}
                    results[i] = res
                    store.update_step(sid, status="blocked", result=res, attempts=attempts)
                    store.update_task_status(task_id, user_id, "blocked")
                    progressed = True

        if not progressed:
            break

        # check completion
        task = _load(task_id, user_id)
        steps = task["steps"]
        if all(s["status"] in ("done", "blocked", "failed", "skipped", "rejected") for s in steps):
            if any(s["status"] in ("blocked", "failed", "rejected") for s in steps):
                store.update_task_status(task_id, user_id, "blocked")
            else:
                store.update_task_status(task_id, user_id, "done")
            break
        if any(s["status"] == "awaiting_approval" for s in steps):
            store.update_task_status(task_id, user_id, "awaiting_approval")
            break

    return _load(task_id, user_id)
