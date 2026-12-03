import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "Stream TTS Lab",
  description: "Measure and explore low-latency streaming text-to-speech.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
