import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Video2Docs",
  description: "Turn your project demo video into documentation, automatically.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen text-slate-900">{children}</body>
    </html>
  );
}
