"use client";
import { useEffect, useState } from "react";
import { getHealth } from "../lib/api";

export default function DemoBadge() {
  const [demo, setDemo] = useState(false);

  useEffect(() => {
    let active = true;
    getHealth().then(health => { if (active) setDemo(Boolean(health?.demo_mode)); }).catch(() => {});
    return () => { active = false; };
  }, []);

  if (!demo) return null;
  return <span className="demo-badge" role="status">Demo mode</span>;
}
