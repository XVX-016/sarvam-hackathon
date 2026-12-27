"use client";

import { useEffect, useState } from "react";

export default function TaskResult({ id, items }: { id: string; items: string[] }) {
  const [checked, setChecked] = useState<number[]>([]);
  const [notice, setNotice] = useState("");
  const key = "unstuck:progress:" + id;

  useEffect(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(key) || "[]");
      if (Array.isArray(saved)) setChecked(items.map((_, i) => i).filter(i => saved.includes(i)));
    } catch { setNotice("Progress is available only until you leave this page."); }
  }, [key, items]);

  function toggle(index: number) {
    const next = checked.includes(index) ? checked.filter(i => i !== index) : [...checked, index];
    setChecked(next);
    try { localStorage.setItem(key, JSON.stringify(next)); }
    catch { setNotice("Could not save progress on this device."); }
  }

  const text = items.length === 1 ? items[0] :
    items.map((item, i) => (checked.includes(i) ? "[x] " : "[ ] ") + item).join("\n");

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setNotice("Copied to clipboard.");
    } catch { setNotice("Clipboard unavailable. Download the text instead."); }
  }

  return <div className="output">
    <div className="step-heading">
      <h2>{items.length === 1 ? "Result" : "Your checklist"}</h2>
      {items.length > 1 && <small>{checked.length} of {items.length} checked on this device</small>}
    </div>
    {items.length === 1 ? <pre>{text}</pre> :
      <ol className="checks">{items.map((item, i) => <li key={i}>
        <label><input type="checkbox" checked={checked.includes(i)} onChange={() => toggle(i)} />
          <span>{item}</span></label>
      </li>)}</ol>}
    <div className="attachments">
      <button onClick={copy}>Copy result</button>
      <a download="unstuck-result.txt" href={"data:text/plain;charset=utf-8," + encodeURIComponent(text)}>Download text</a>
      <small role="status">{notice}</small>
    </div>
  </div>;
}
