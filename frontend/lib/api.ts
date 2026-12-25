const BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function listTasks() {
  const r = await fetch(`${BASE}/tasks`);
  return r.json();
}

export async function getTask(id: string) {
  const r = await fetch(`${BASE}/tasks/${id}`);
  return r.json();
}

export async function createTask(text: string, file?: File, audio?: File) {
  const fd = new FormData();
  if (text) fd.append("text", text);
  if (file) fd.append("file", file);
  if (audio) fd.append("audio", audio);
  const r = await fetch(`${BASE}/tasks`, { method: "POST", body: fd });
  return r.json();
}

export async function runTask(id: string) {
  const r = await fetch(`${BASE}/tasks/${id}/run`, { method: "POST" });
  return r.json();
}

export async function answerBlocker(id: string, answer: string) {
  const fd = new FormData();
  fd.append("answer", answer);
  const r = await fetch(`${BASE}/blockers/${id}/answer`, { method: "POST", body: fd });
  return r.json();
}

export async function approveStep(id: string, approved: boolean) {
  const r = await fetch(`${BASE}/steps/${id}/approve?approved=${approved}`, { method: "POST" });
  return r.json();
}
