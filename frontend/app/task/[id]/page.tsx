"use client";
import TaskResult from "../../task-result";
import { use, useEffect, useState } from "react";
import { getTask, answerBlocker, runTask, approveStep, taskOutputUrl } from "../../../lib/api";

const stepTitles: Record<string, string> = {
  compose_result: "Prepare result", get_facts: "Load saved details", parse_document: "Read document", transcribe_audio: "Transcribe voice note",
  classify_blocker: "Identify blocker", tailor_resume: "Prepare application material", ask_user: "Ask for details",
  create_gmail_draft: "Prepare email draft", create_calendar_event: "Prepare calendar event",
  verify: "Verify result", speak_summary: "Prepare completion briefing",
};

const approvalFields = ["title", "start", "end", "to", "subject", "body", "description"];

type ConversationEntry = { type: string; id: string; question: string; answer?: string; resolved_at?: string };

export default function TaskView({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [task, setTask] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [answer, setAnswer] = useState("");
  const [sendingReply, setSendingReply] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function act(action: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await action();
      await refresh();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "The action failed.");
    } finally {
      setBusy(false);
    }
  }

  async function refresh() {
    setTask(await getTask(id));
    setLoading(false);
  }

  async function load() {
    setLoading(true);
    setError("");
    try {
      await refresh();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not load the task.");
      setLoading(false);
    }
  }

  useEffect(() => { void load(); }, [id]);

  useEffect(() => {
    if (busy || !task || !["planned", "running"].includes(task.status)) return;
    let active = true;
    const timer = setTimeout(async () => {
      try {
        const updated = await getTask(id);
        if (active) setTask(updated);
      } catch {
        if (active) setError("Connection lost. Reload to check progress.");
      }
    }, 2000);
    return () => { active = false; clearTimeout(timer); };
  }, [task, id, busy]);

  if (!task) {
    return (
      <main className="workspace task"><section className="panel">
        <a className="back-link" href="/">New task</a>
        {loading && <p role="status">Loading task...</p>}
        {error && <><p role="alert" className="error">{error}</p><button onClick={() => void load()}>Try again</button></>}
      </section></main>
    );
  }

  const conversation: ConversationEntry[] = task.blockers ?? [];
  const blocker = conversation.find(entry => !entry.resolved_at);
  const meeting = blocker?.type === "event_time";
  const finished = task.steps.filter((step: any) => ["done", "skipped"].includes(step.status)).length;
  const hasPendingApproval = task.steps.some((step: any) => step.status === "awaiting_approval");

  async function onAnswer() {
    if (!blocker) return;
    setSendingReply(true);
    try {
      const value = meeting ? new Date(answer).toISOString() : answer.trim();
      await answerBlocker(blocker.id, value);
      setAnswer("");
    } finally {
      setSendingReply(false);
    }
  }

  async function onResume() {
    await runTask(id);
  }

  return (
    <main className="workspace task"><section className="panel">
      <a className="back-link" href="/">New task</a>
      <h1>{task.goal}</h1>
      {task.status === "running" && !error && <p role="status">You can leave this page and return through Task history.</p>}
      <p className="task-meta"><span className="status" data-status={task.status}>{task.status.replaceAll("_", " ")}</span>
        {task.deadline && <span>Deadline {task.deadline}</span>}
        {!error && ["planned", "running"].includes(task.status) && <span role="status">Live · refreshing</span>}
        {busy && <span role="status">Working...</span>}
      </p>
      {error && <p role="alert" className="error">{error}</p>}
      {hasPendingApproval && <p role="status" className="notice">An action needs your approval before it can run.</p>}
      {conversation.length > 0 && (
        <section className="conversation" aria-label="Task conversation">
          <h2>Task conversation</h2>
          {conversation.filter(entry => entry.resolved_at).map(entry => (
            <div className="chat-turn" key={entry.id}>
              <p className="message"><b>Unstuck</b><br />{entry.question}</p>
              {entry.answer && <p className="message message-reply"><b>You</b><br />{entry.answer}</p>}
            </div>
          ))}
          {blocker && (
            <section className="blocker-card" aria-label="Blocker question">
              <h3>One answer needed</h3>
              <p className="blocker-question">{meeting ? "Confirm the meeting time in your local timezone." : blocker.question}</p>
              <form onSubmit={event => { event.preventDefault(); void act(onAnswer); }}>
                {meeting ? <label>Meeting time ({Intl.DateTimeFormat().resolvedOptions().timeZone})
                  <input type="datetime-local" required disabled={busy} value={answer} onChange={e => setAnswer(e.target.value)} />
                </label> : <textarea aria-label="Information needed to continue" value={answer} maxLength={4000} disabled={busy}
                  placeholder="Type the missing detail..." onChange={event => setAnswer(event.target.value)} />}
                <button className="primary" disabled={busy || !answer.trim()}>{sendingReply ? "Resuming task..." : "Answer & resume"}</button>
              </form>
            </section>
          )}
        </section>
      )}
      {task.steps.filter((step: any) => step.tool === "compose_result").map((step: any) => (
        <section key={step.id} aria-label="Task result">
          <details><summary>Original request</summary><pre>{step.args.original_text}</pre></details>
          {step.status === "done" && step.result?.items && <TaskResult key={step.id} id={id} items={step.result.items} />}
        </section>
      ))}
      <h2 className="plan-title">Execution plan <small>{finished} of {task.steps.length} complete</small></h2>
      <progress aria-label="Plan progress" max={task.steps.length || 1} value={finished} />
      <ol className="execution-plan" aria-label="Step timeline">
        {task.steps.map((s: any) => (
          <li key={s.id} data-status={s.status}>
            <div className="step-heading"><strong>{stepTitles[s.tool] ?? s.tool.replaceAll("_", " ")}</strong>
              <span className="status" data-status={s.status}>{s.status.replaceAll("_", " ")}</span></div>
            {s.result?.verified && (
              <p className="receipt">Verified receipt <code>{s.result.id}</code>{" "}
                {s.result.type === "gmail_draft" && task.steps.some((step: any) =>
                  step.tool === "create_gmail_draft" && step.result?.draft_id === s.result.id && step.args?.body
                ) && <a href={taskOutputUrl(id, "draft")}>Download email draft</a>}
              </p>
            )}
            {s.tool === "create_gmail_draft" && s.status === "done" && (
              <details className="result-card" open>
                <summary>Gmail draft result</summary>
                {s.args?.to && <p><strong>To</strong> {s.args.to}</p>}
                {s.args?.subject && <p><strong>Subject</strong> {s.args.subject}</p>}
                {s.args?.body && <pre>{s.args.body}</pre>}
                {s.result?.draft_id && <p className="receipt">Draft id <code>{s.result.draft_id}</code> · {s.result.status}</p>}
              </details>
            )}
            {s.tool === "create_calendar_event" && s.status === "done" && (
              <details className="result-card" open>
                <summary>Calendar event result</summary>
                {s.args?.title && <p><strong>Title</strong> {s.args.title}</p>}
                {s.args?.start && <p><strong>Start</strong> {s.args.start.endsWith("Z") ? new Date(s.args.start).toLocaleString() : s.args.start}</p>}
                {s.args?.end && <p><strong>End</strong> {s.args.end}</p>}
                {s.args?.description && <p><strong>Description</strong> {s.args.description}</p>}
                {s.result?.event_id && <p className="receipt">Event id <code>{s.result.event_id}</code> · {s.result.status}</p>}
              </details>
            )}
            {s.result?.audio_path && (
              <div className="result-card">
                <p><strong>Completion voice briefing</strong></p>
                <audio aria-label="Completion voice briefing" controls preload="none" src={taskOutputUrl(id, "summary")} />
              </div>
            )}
            {s.result?.source === "offline_demo" && <small>Local demo</small>}
            {s.result?.error && <p role="alert" className="error">{s.result.error}</p>}
            {s.result?.summary && <p className="result-card">{s.result.summary}</p>}
            {s.result?.text && <details open={s.result.source === "sarvam_vision"}>
              <summary>{s.result.source === "sarvam_vision" ? "Document extracted by Sarvam Vision" : "Extracted document"}</summary>
              <pre>{s.result.text}</pre>
            </details>}
            {s.result?.transcript && <details><summary>Voice transcript</summary><pre>{s.result.transcript}</pre></details>}
            {s.result?.resume_text && <details><summary>Review prepared material</summary><pre>{s.result.resume_text}</pre></details>}
            {s.status === "awaiting_approval" && (
              <section className="approval" aria-label="Review pending action">
                <h3>Needs your approval</h3>
                {approvalFields.map(key =>
                  s.args?.[key] && <p key={key}><strong>{key}</strong> {String(s.args[key])}</p>
                )}
                <div className="actions">
                  <button className="primary" disabled={busy} onClick={() => act(() => approveStep(s.id, true))}>Approve action</button>
                  <button disabled={busy} onClick={() => act(() => approveStep(s.id, false))}>Reject action</button>
                </div>
              </section>
            )}
          </li>
        ))}
      </ol>
      {task.status === "blocked" && !blocker && <p className="notice">This task stopped. Review the step above before starting another task to avoid repeating an action.</p>}
      {task.status === "planned" && !blocker && (
        <button disabled={busy} onClick={() => act(onResume)} style={{ marginTop: 16 }}>Resume</button>
      )}
    </section></main>
  );
}
