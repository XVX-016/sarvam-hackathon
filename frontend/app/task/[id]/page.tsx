"use client";
import { useEffect, useState } from "react";
import { getTask, answerBlocker, runTask, approveStep, taskOutputUrl } from "../../../lib/api";

import { use } from "react";

type ConversationEntry = { id: string; question: string; answer?: string; resolved_at?: string };

export default function TaskView({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [task, setTask] = useState<any>(null);
  const [answer, setAnswer] = useState("");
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
  }
  useEffect(() => { refresh().catch(() => setError("Could not load the task.")); }, [id]);

  if (!task) return <main style={{ padding: 24 }}>{error || "Loading..."}</main>;

  const conversation: ConversationEntry[] = task.blockers ?? [];
  const blocker = conversation.find(entry => !entry.resolved_at);

  async function onAnswer() {
    if (!blocker) return;
    await answerBlocker(blocker.id, answer);
    setAnswer("");
  }

  async function onResume() {
    await runTask(id);
  }

  return (
    <main className="workspace"><section className="panel">
      <a href="/">← Back</a>
      <h1>{task.goal}</h1>
      <p>Status: <b>{task.status}</b> {task.deadline ? `· Deadline: ${task.deadline}` : ""}</p>
      {error && <p role="alert">{error}</p>}
      {conversation.length > 0 && (
        <section className="conversation" aria-label="Task conversation">
          <h2>Task conversation</h2>
          {conversation.map(entry => (
            <div key={entry.id}>
              <p><b>Unstuck</b><br />{entry.question}</p>
              {entry.answer && <p><b>You</b><br />{entry.answer}</p>}
            </div>
          ))}
          {blocker && <form onSubmit={event => { event.preventDefault(); void act(onAnswer); }}>
            <textarea aria-label="Information needed to continue" value={answer} maxLength={4000}
              onChange={event => setAnswer(event.target.value)} />
            <button className="primary" disabled={busy || !answer.trim()}>Answer & resume</button>
          </form>}
        </section>
      )}
      <h2>Execution plan</h2>
      <ol>
        {task.steps.map((s: any) => (
          <li key={s.id} style={{ marginBottom: 6 }}>
            {s.tool.replaceAll("_", " ")} <b>{s.status.replaceAll("_", " ")}</b>
            {s.result?.verified && (
              <p>Verified receipt <code>{s.result.id}</code>{" "}
                {s.result.type === "gmail_draft" && task.steps.some((step: any) =>
                  step.tool === "create_gmail_draft" && step.result?.draft_id === s.result.id && step.args?.body
                ) && <a href={taskOutputUrl(id, "draft")}>Download email draft</a>}
              </p>
            )}
            {s.result?.audio_path && (
              <audio aria-label="Completion voice briefing" controls preload="none" src={taskOutputUrl(id, "summary")} />
            )}
            {s.result?.source === "offline_demo" && <small>Local demo</small>}
            {s.result?.error && <p role="alert">{s.result.error}</p>}
            {s.result?.summary && <p>{s.result.summary}</p>}
            {s.result?.text && <details open={s.result.source === "sarvam_vision"}>
              <summary>{s.result.source === "sarvam_vision" ? "Document extracted by Sarvam Vision" : "Extracted document"}</summary>
              <pre>{s.result.text}</pre>
            </details>}
            {s.result?.transcript && <details><summary>Voice transcript</summary><pre>{s.result.transcript}</pre></details>}
            {s.result?.resume_text && <details><summary>Review prepared material</summary><pre>{s.result.resume_text}</pre></details>}
            {s.status === "awaiting_approval" && (
              <section aria-label="Review pending action">
                {["title", "start", "end", "to", "subject", "body", "description"].map(key =>
                  s.args?.[key] && <p key={key}><strong>{key}</strong> {String(s.args[key])}</p>
                )}
                <button disabled={busy} onClick={() => act(() => approveStep(s.id, true))}>Approve action</button>{" "}
                <button disabled={busy} onClick={() => act(() => approveStep(s.id, false))}>Reject action</button>
              </section>
            )}
          </li>
        ))}
      </ol>
      {["planned", "blocked"].includes(task.status) && !blocker && (
        <button disabled={busy} onClick={() => act(onResume)} style={{ marginTop: 16 }}>Resume</button>
      )}
    </section></main>
  );
}
