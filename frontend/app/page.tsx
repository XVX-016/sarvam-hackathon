"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { listTasks, createTask, runTask } from "../lib/api";

export default function Home() {
  const router = useRouter();
  const recorder = useRef<MediaRecorder | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [recording, setRecording] = useState(false);
  const [requestingMic, setRequestingMic] = useState(false);
  const [recorded, setRecorded] = useState<File>();
  const [tasks, setTasks] = useState<any[]>([]);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function refresh() {
    setTasks(await listTasks());
  }
  useEffect(() => { refresh().catch(() => setError("Could not load tasks.")); }, []);

  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current);
    const active = recorder.current;
    if (active) {
      active.onstop = null;
      active.stream.getTracks().forEach(track => track.stop());
    }
  }, []);

  async function recordVoice() {
    if (recorder.current?.state === "recording") {
      recorder.current.stop();
      return;
    }
    setError("");
    setRequestingMic(true);
    let stream: MediaStream | undefined;
    try {
      const format = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus"]
        .find(type => typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported(type));
      if (!format || !navigator.mediaDevices?.getUserMedia) throw new Error("Recording is unavailable in this browser. Upload a voice note instead.");
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const capture = new MediaRecorder(stream, { mimeType: format });
      const chunks: Blob[] = [];
      recorder.current = capture;
      capture.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      capture.onstop = () => {
        if (timer.current) clearTimeout(timer.current);
        capture.stream.getTracks().forEach(track => track.stop());
        recorder.current = null;
        setRecording(false);
        const extension = format.includes("mp4") ? "m4a" : format.includes("ogg") ? "ogg" : "webm";
        const file = new File(chunks, `voice-note.${extension}`, { type: capture.mimeType });
        if (file.size) setRecorded(file);
        else setError("The recording was empty. Try again or upload a file.");
      };
      capture.start();
      setRecording(true);
      timer.current = setTimeout(() => { if (capture.state === "recording") capture.stop(); }, 25000);
    } catch (failure) {
      stream?.getTracks().forEach(track => track.stop());
      setError(failure instanceof Error ? failure.message : "Could not access the microphone.");
    } finally {
      setRequestingMic(false);
    }
  }

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const document = data.get("document");
    const audio = data.get("audio");
    let taskId: string | undefined;
    setLoading(true);
    setError("");
    try {
      const task = await createTask(text, document instanceof File && document.size ? document : undefined,
        recorded ?? (audio instanceof File && audio.size ? audio : undefined));
      taskId = task.task_id;
      await runTask(task.task_id);
      form.reset();
      setText("");
      setRecorded(undefined);
      router.push(`/task/${task.task_id}`);
    } catch (failure) {
      if (taskId) router.push(`/task/${taskId}`);
      else setError(failure instanceof Error ? failure.message : "Could not create task.");
    } finally {
      setLoading(false);
      await refresh().catch(() => setError("Could not refresh tasks."));
    }
  }

  return (
    <main className="workspace inbox">
      <section className="panel intake">
      <h1>What have you been putting off?</h1>
      {error && <p role="alert" className="error">{error}</p>}
      <form onSubmit={onSubmit} aria-busy={loading}>
        <textarea aria-label="Task description" value={text} onChange={e => setText(e.target.value)} placeholder="Paste a task or job post..." className="task-input" />
        <div className="attachments"><p><label>Screenshot, PDF or text file <input name="document" type="file" accept=".txt,.md,.pdf,.png,.jpg,.jpeg" /></label></p>
        <p><label>Voice note <input name="audio" type="file" accept=".wav,.mp3,.m4a,.ogg,.webm,.flac" /></label></p>
        <p>
          <button type="button" disabled={loading || requestingMic} onClick={recordVoice}>{recording ? "Stop recording" : "Record voice note"}</button>{" "}
          {recording && <span role="status">Recording, up to 25 seconds</span>}
          {recorded && !recording && <><span role="status">Recording attached</span>{" "}
            <button type="button" onClick={() => setRecorded(undefined)}>Remove recording</button></>}
        </p>
        </div>
        {(loading || requestingMic || recording) && <p role="status" aria-live="polite">{requestingMic ? "Waiting for microphone..." : recording ? "Recording..." : "Working..."}</p>}
        <div className="actions"><button type="button" disabled={loading} onClick={() => setText("Apply for a Python internship. The role asks for a Python project.")}>Load internship example</button>{" "}
        <button className="primary" type="submit" disabled={loading || recording || requestingMic} >
          {loading ? "Working..." : "Start task"}
        </button>
        </div>
      </form>
      </section>
      <aside className="panel"><h2>Task history</h2>
      {!tasks.length && <p>Your saved tasks will appear here.</p>}
      <ul className="task-history">
        {tasks.map((task: {id: string; goal: string; status: string}) => (
          <li key={task.id}>
            <a href={`/task/${task.id}`}><strong>{task.goal}</strong><span className="status">{task.status.replaceAll("_", " ")}</span></a>
          </li>
        ))}
      </ul></aside>
    </main>
  );
}
