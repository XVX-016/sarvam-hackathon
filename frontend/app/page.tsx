"use client";
import { useEffect, useState } from "react";
import { listTasks, createTask, runTask } from "../lib/api";

export default function Home() {
  const [tasks, setTasks] = useState<any[]>([]);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);

  async function refresh() {
    setTasks(await listTasks());
  }
  useEffect(() => { refresh(); }, []);

  async function onSubmit(e: any) {
    e.preventDefault();
    setLoading(true);
    const t = await createTask(text);
    await runTask(t.task_id);
    setText("");
    await refresh();
    setLoading(false);
  }

  return (
    <main style={{ padding: 24, fontFamily: "sans-serif", maxWidth: 800, margin: "0 auto" }}>
      <h1>Unstuck</h1>
      <form onSubmit={onSubmit} style={{ marginBottom: 24 }}>
        <textarea value={text} onChange={e => setText(e.target.value)} placeholder="Paste a task or job post..." style={{ width: "100%", height: 120 }} />
        <button type="submit" disabled={loading} style={{ marginTop: 8 }}>
          {loading ? "Working..." : "Unstuck it"}
        </button>
      </form>
      <h2>Tasks</h2>
      <ul>
        {tasks.map((t: any) => (
          <li key={t.id} style={{ marginBottom: 8 }}>
            <a href={`/task/${t.id}`}>{t.goal}</a> — <b>{t.status}</b>
          </li>
        ))}
      </ul>
    </main>
  );
}
