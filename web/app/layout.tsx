import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Archivo, Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

// Archivo for display (light weights), Geist for UI and body, Geist Mono for small labels.
const archivo = Archivo({ subsets: ["latin"], variable: "--font-archivo", display: "swap" });
const geist = Geist({ subsets: ["latin"], variable: "--font-geist", display: "swap" });
const geistMono = Geist_Mono({ subsets: ["latin"], variable: "--font-geist-mono", display: "swap" });

export const metadata: Metadata = {
  title: "Examutor SAT",
  description: "Understand the student. Diagnose the gap. Build the path to a stronger score.",
  appleWebApp: { capable: true, title: "Examutor", statusBarStyle: "black-translucent" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  // The app is dark-only (docs/product/DESIGN_SYSTEM.md section 4.1).
  colorScheme: "dark",
  themeColor: "#1f1d01",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${archivo.variable} ${geist.variable} ${geistMono.variable}`}>
      <body className="min-h-dvh">{children}</body>
    </html>
  );
}
