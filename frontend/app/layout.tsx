import "./workspace.css";
import type { ReactNode } from "react";
import DemoBadge from "./demo-badge";

export const metadata = { title: "Unstuck" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body><header className="masthead"><a href="/">unstuck.</a><span>Task workspace</span><DemoBadge /></header>{children}</body>
    </html>
  );
}