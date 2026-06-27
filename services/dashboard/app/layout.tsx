import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Smart City Digital Twin",
  description: "Real-time digital twin of a smart city — IoT, analytics & operations.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
