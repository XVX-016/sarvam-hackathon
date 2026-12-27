"use client";

import { useRef, useState } from "react";
import { listTasks } from "../lib/api";

type Task = { id: string; goal: string; status: string };

export default function TaskHistory() {
  const drawer = useRef<HTMLDialogElement>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [message, setMessage] = useState("");

  const [query, setQuery] = useState("");
  const visible = tasks.filter(task => [task.goal, task.status.replaceAll("_", " ")]
    .some(value => value.toLowerCase().includes(query.trim().toLowerCase())));

  async function open() {
    setQuery("");
    drawer.current?.showModal();
    setMessage("Loading tasks...");
    try {
      const rows = await listTasks();
      setTasks(rows);
      setMessage(rows.length ? "" : "Your saved tasks will appear here.");
    } catch {
      setMessage("Could not load tasks. Reopen history to retry.");
    }
  }

  return <>
    <button onClick={open} aria-haspopup="dialog">Task history</button>
    <dialog id="history" ref={drawer} aria-labelledby="history-title"
      onClick={event => { if (event.target === event.currentTarget) drawer.current?.close(); }}>
      <div className="drawer-content">
        <header className="step-heading">
          <h2 id="history-title">Task history</h2>
          <button aria-label="Close history" onClick={() => drawer.current?.close()}>&times;</button>
        </header>
        <input type="search" aria-label="Search task history" placeholder="Search by task or status" value={query} onChange={event => setQuery(event.target.value)} />
        {!message && !visible.length && <p role="status">No matching tasks.</p>}
        {message ? <p role="status">{message}</p> : (
          <ul className="task-history">
            {visible.map(task => (
              <li key={task.id}>
                <a href={`/task/${task.id}`}>
                  <strong>{task.goal}</strong>
                  <span className="status" data-status={task.status}>{task.status.replaceAll("_", " ")}</span>
                </a>
              </li>
            ))}
          </ul>
        )}
      </div>
    </dialog>
  </>;
}
