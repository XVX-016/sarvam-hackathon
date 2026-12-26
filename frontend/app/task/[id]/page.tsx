"use client";
import { useEffect, useState } from "react";
import { getTask, answerBlocker, runTask, approveStep } from "../../../lib/api";

import { use } from "react";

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

  const blocker = (task.blockers || []).find((b: any) => !b.resolved_at);

  async function onAnswer() {
    if (!blocker) return;
    await answerBlocker(blocker.id, answer);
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
      <h2>Execution plan</h2>
      <ol>
        {task.steps.map((s: any) => (
          <li key={s.id} style={{ marginBottom: 6 }}>
            {s.tool} — <b>{s.status}</b> ({s.risk})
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
      {blocker && (
        <div style={{ border: "1px solid #ccc", padding: 12, marginTop: 16 }}>
          <h3>Blocked: {blocker.type}</h3>
          <p>{blocker.question}</p>
          <textarea aria-label="Information needed to continue" value={answer} onChange={e => setAnswer(e.target.value)} style={{ width: "100%", height: 80 }} />
          <button disabled={busy || !answer.trim()} onClick={() => act(onAnswer)} style={{ marginTop: 8 }}>Answer & resume</button>
        </div>
      )}
      {task.status === "blocked" && !blocker && (
        <button disabled={busy} onClick={() => act(onResume)} style={{ marginTop: 16 }}>Resume</button>
      )}
    </section></main>
  );
}
