"use client";
import { useEffect, useState } from "react";
import { getTask, answerBlocker, runTask } from "../../../lib/api";

import { use } from "react";

export default function TaskView({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [task, setTask] = useState<any>(null);
  const [answer, setAnswer] = useState("");

  async function refresh() {
    setTask(await getTask(id));
  }
  useEffect(() => { refresh(); }, [id]);

  if (!task) return <main style={{ padding: 24 }}>Loading...</main>;

  const blocker = (task.blockers || []).find((b: any) => !b.resolved_at);

  async function onAnswer() {
    if (!blocker) return;
    await answerBlocker(blocker.id, answer);
    await refresh();
  }

  async function onResume() {
    await runTask(id);
    await refresh();
  }

  return (
    <main style={{ padding: 24, fontFamily: "sans-serif", maxWidth: 900, margin: "0 auto" }}>
      <a href="/">← Back</a>
      <h1>{task.goal}</h1>
      <p>Status: <b>{task.status}</b> {task.deadline ? `· Deadline: ${task.deadline}` : ""}</p>
      <h2>Steps</h2>
      <ol>
        {task.steps.map((s: any) => (
          <li key={s.id} style={{ marginBottom: 6 }}>
            {s.tool} — <b>{s.status}</b> ({s.risk})
          </li>
        ))}
      </ol>
      {blocker && (
        <div style={{ border: "1px solid #ccc", padding: 12, marginTop: 16 }}>
          <h3>Blocked: {blocker.type}</h3>
          <p>{blocker.question}</p>
          <textarea value={answer} onChange={e => setAnswer(e.target.value)} style={{ width: "100%", height: 80 }} />
          <button onClick={onAnswer} style={{ marginTop: 8 }}>Answer & resume</button>
        </div>
      )}
      {task.status === "blocked" && !blocker && (
        <button onClick={onResume} style={{ marginTop: 16 }}>Resume</button>
      )}
    </main>
  );
}
