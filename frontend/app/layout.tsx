import "./workspace.css";
import type { ReactNode } from "react";

export const metadata = { title: "Unstuck" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body><header className="masthead"><a href="/">unstuck.</a><span>Task workspace</span></header>{children}</body>
    </html>
  );
}