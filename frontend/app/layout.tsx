import "./workspace.css";
import type { ReactNode } from "react";
import TaskHistory from "./task-history";
import DemoBadge from "./demo-badge";

export const metadata = { title: "Unstuck" };

// Alternating Dirichlet sums along the critical line, projected into the complex plane.
function CriticalLine() {
  const points = [];
  for (let j = 0; j <= 720; j++) {
    const t = 8 + j / 18;
    let x = -0.7, y = 0;
    for (let n = 1; n <= 32; n++) {
      const r = (n % 2 ? 1 : -1) / Math.sqrt(n);
      x += r * Math.cos(t * Math.log(n));
      y -= r * Math.sin(t * Math.log(n));
    }
    points.push(x.toFixed(3) + "," + y.toFixed(3));
  }
  return <svg className="orbit" viewBox="-3 -2 6 4" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <defs><polyline id="trace" points={points.join(" ")} /></defs>
    <g>
      {Array.from({ length: 16 }, (_, i) => (
        <use key={i} href="#trace" transform={`rotate(${i * 0.65}) scale(${1 + i * 0.006})`} />
      ))}
    </g>
  </svg>;
}

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body><CriticalLine /><header className="masthead"><a href="/" className="brand">un<span>stuck</span></a><TaskHistory /><DemoBadge /></header><p className="shared-warning" role="note">Demo workspace ? History stays with this browser session. Use fictional details only.</p>{children}</body>
    </html>
  );
}