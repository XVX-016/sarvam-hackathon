"use client";
import { useEffect, useState } from "react";
import { listTasks, createTask, runTask } from "../lib/api";

export default function Home() {
  const [tasks, setTasks] = useState<any[]>([]);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function refresh() {
    setTasks(await listTasks());
  }
  useEffect(() => { refresh().catch(() => setError("Could not load tasks.")); }, []);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const document = data.get("document");
    const audio = data.get("audio");
    setLoading(true);
    setError("");
    try {
      const task = await createTask(text, document instanceof File && document.size ? document : undefined,
        audio instanceof File && audio.size ? audio : undefined);
      await runTask(task.task_id);
      form.reset();
      setText("");
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not run task.");
    } finally {
      setLoading(false);
      await refresh().catch(() => setError("Could not refresh tasks."));
    }
  }

  return (
    <main className="workspace inbox">
      <section className="panel">
      <h1>What have you been putting off?</h1>
      {error && <p role="alert">{error}</p>}
      <form onSubmit={onSubmit} style={{ marginBottom: 24 }}>
        <textarea aria-label="Task description" value={text} onChange={e => setText(e.target.value)} placeholder="Paste a task or job post..." style={{ width: "100%", height: 120 }} />
        <p><label>Document <input name="document" type="file" accept=".txt,.md,.pdf,.png,.jpg,.jpeg" /></label></p>
        <p><label>Voice note <input name="audio" type="file" accept=".wav,.mp3,.m4a,.ogg,.webm,.flac" /></label></p>
        <button type="button" onClick={() => setText("Apply for a Python internship. The role asks for a Python project.")}>Load internship example</button>{" "}
        <button className="primary" type="submit" disabled={loading} style={{ marginTop: 8 }}>
          {loading ? "Working..." : "Start task"}
        </button>
      </form>
      </section>
      <aside className="panel"><h2>Task history</h2>
      {!tasks.length && <p>Your saved tasks will appear here.</p>}
      <ul>
        {tasks.map((t: any) => (
          <li key={t.id} style={{ marginBottom: 8 }}>
            <a href={`/task/${t.id}`}>{t.goal}</a> — <b>{t.status}</b>
          </li>
        ))}
      </ul></aside>
    </main>
  );
}
