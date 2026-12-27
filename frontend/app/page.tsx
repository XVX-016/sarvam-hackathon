"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { createTask, runTask } from "../lib/api";

export default function Home() {
  const router = useRouter();
  const recorder = useRef<MediaRecorder | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [recording, setRecording] = useState(false);
  const [requestingMic, setRequestingMic] = useState(false);
  const [recorded, setRecorded] = useState<File>();
  const [previewUrl, setPreviewUrl] = useState("");
  useEffect(() => {
    if (!recorded) { setPreviewUrl(""); return; }
    const url = URL.createObjectURL(recorded);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [recorded]);
  const [attachment, setAttachment] = useState("");
  const [brief, setBrief] = useState("");

  function loadExample() {
    const deadline = new Date();
    deadline.setDate(deadline.getDate() + 7);
    setText("Help me apply for the Python internship at Northstar Labs. Draft a short email and add the deadline to my calendar.");
    setBrief([
      "Role: Python Engineering Intern at Northstar Labs",
      "Deadline: " + deadline.toLocaleDateString("sv-SE"),
      "Team: Developer tools. Build APIs that help researchers clean datasets.",
      "Application: Describe one Python project, what you built and who it helped.",
    ].join("\n"));
  }
  const [voice, setVoice] = useState("");
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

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
      setError(failure instanceof DOMException && failure.name === "NotAllowedError"
        ? "Microphone access is blocked. Allow it in site settings or upload audio."
        : failure instanceof Error ? failure.message : "Could not access the microphone.");
    } finally {
      setRequestingMic(false);
    }
  }

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const document = brief ? new File([brief], "northstar.md", { type: "text/markdown" }) : data.get("document");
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
      setAttachment("");
      setBrief("");
      setVoice("");
      setText("");
      setRecorded(undefined);
      router.push(`/task/${task.task_id}`);
    } catch (failure) {
      if (taskId) router.push(`/task/${taskId}`);
      else setError(failure instanceof Error ? failure.message : "Could not create task.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="workspace inbox">
      <section className="intake" aria-label="Task chat">
      <h1>Where are you stuck?</h1>
      <p className="subtitle">Tell me what you need to get done.</p>
      {error && <p role="alert" className="error">{error}</p>}
      <form onSubmit={onSubmit} aria-busy={loading}>
        <textarea aria-label="Task description" value={text} onChange={e => setText(e.target.value)} placeholder="Type a task or record a voice note..." disabled={loading}
          onKeyDown={event => {
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              if ((text.trim() || brief || attachment || voice || recorded) && !loading && !recording && !requestingMic) event.currentTarget.form?.requestSubmit();
            }
          }} className="task-input" />
        {brief && <section className="sample-brief" aria-label="Example attachment">
          <div className="step-heading"><strong>northstar.md &middot; Fictional job brief</strong>
            <button type="button" disabled={loading} onClick={() => setBrief("")}>Remove brief</button>
          </div>
          <pre>{brief}</pre>
        </section>}
        <div className="attachments">
          {!brief && <label className="upload">+ {attachment || "Attach file"}<input name="document" type="file" accept=".txt,.md,.pdf,.png,.jpg,.jpeg" disabled={loading} onChange={e => setAttachment(e.target.files?.[0]?.name ?? "")} /></label>}
          {!recorded && <label className="upload">{voice || "Upload audio"}<input name="audio" type="file" accept=".wav,.mp3,.m4a,.ogg,.webm,.flac" disabled={loading || recording || requestingMic} onChange={e => setVoice(e.target.files?.[0]?.name ?? "")} /></label>}
          {voice && <button type="button" disabled={loading} onClick={e => {
            const input = e.currentTarget.form?.elements.namedItem("audio");
            if (input instanceof HTMLInputElement) input.value = "";
            setVoice("");
          }}>Remove audio</button>}
          {!voice && <div className="voice-controls">
          <button className="voice-button" aria-pressed={recording} type="button" disabled={loading || requestingMic} onClick={recordVoice}>{recording ? "Stop recording" : "Record voice note"}</button>{" "}
          {recording && <span className="recording-status" role="status">Recording, up to 25 seconds</span>}
          {recorded && !recording && <><span role="status">Recording attached</span>{" "}
            <button type="button" onClick={() => setRecorded(undefined)}>Remove recording</button>
            {previewUrl && <audio controls preload="metadata" aria-label="Preview recording" src={previewUrl} />}</>}
        </div>}
        <button className="primary" aria-label="Start task" title="Start task" type="submit" disabled={loading || recording || requestingMic || !(text.trim() || brief || attachment || voice || recorded)}>
          {loading ? "..." : <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M12 20V4m-7 7 7-7 7 7" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" /></svg>}
        </button>
        </div>
        {(loading || requestingMic) && <p role="status" aria-live="polite">{requestingMic ? "Waiting for microphone..." : recorded || voice ? "Transcribing and preparing your task..." : "Preparing your task..."}</p>}
      </form>
      {!text && !brief && !recorded && !voice && !attachment && !recording && !requestingMic && (
        <div className="examples" role="group" aria-label="Try an example">
          <button type="button" onClick={loadExample} aria-label="Load internship example">Internship application</button>
          <button type="button" onClick={() => setText("Give me exactly three steps to prepare for a team demo. No external actions.")}>Demo checklist</button>
          <button type="button" onClick={() => setText("Plan my student assignment. Break the work into three steps. No external actions.")}>Assignment plan</button>
          <button type="button" onClick={() => setText("Draft a polite email requesting an assignment extension. Do not send it.")}>Extension email</button>
          <button type="button" onClick={() => setText("Schedule a project meeting tomorrow at 3 PM.")}>Project meeting</button>
        </div>
      )}
      <small className="privacy-note">Task history is shared. Use fictional details only.</small>
      </section>
    </main>
  );
}
