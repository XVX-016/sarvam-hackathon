const BASE = process.env.NEXT_PUBLIC_API_URL || "/api/backend";
let session: Promise<Response> | undefined;

async function request(url: string, options?: RequestInit) {
  session ??= fetch(BASE + "/session", { method: "POST" });
  try {
    const response = await session;
    if (!response.ok) throw new Error("Could not open a demo session.");
  } catch (error) {
    session = undefined;
    throw error;
  }
  const response = await fetch(url, { ...options, cache: "no-store" });
  if (response.status === 401) session = undefined;
  return response;
}

async function readResponse(response: Response) {
  const result = await response.json();
  if (!response.ok || result?.error) {
    throw new Error(typeof result?.detail === "string" ? result.detail : result?.error || "Request failed.");
  }
  return result;
}

export async function getHealth() {
  const r = await fetch(`${BASE}/health`);
  return readResponse(r);
}

export async function listTasks() {
  const r = await request(`${BASE}/tasks`);
  return readResponse(r);
}

export async function getTask(id: string) {
  const r = await request(`${BASE}/tasks/${id}`);
  return readResponse(r);
}

export async function createTask(text: string, file?: File, audio?: File) {
  const fd = new FormData();
  if (text) fd.append("text", text);
  if (file) fd.append("file", file);
  if (audio) fd.append("audio", audio);
  const r = await request(`${BASE}/tasks`, { method: "POST", body: fd });
  return readResponse(r);
}

export async function runTask(id: string) {
  const r = await request(`${BASE}/tasks/${id}/run`, { method: "POST" });
  return readResponse(r);
}

export async function answerBlocker(id: string, answer: string) {
  const fd = new FormData();
  fd.append("answer", answer);
  const r = await request(`${BASE}/blockers/${id}/answer`, { method: "POST", body: fd });
  return readResponse(r);
}

export async function approveStep(id: string, approved: boolean) {
  const r = await request(`${BASE}/steps/${id}/approve?approved=${approved}`, { method: "POST" });
  return readResponse(r);
}

export function taskOutputUrl(id: string, output: "draft" | "summary") {
  return `${BASE}/tasks/${encodeURIComponent(id)}/${output}`;
}
