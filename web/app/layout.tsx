import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Archivo_Black, Inter } from "next/font/google";
import "./globals.css";

// Archivo Black for chunky display type, Inter for UI and body.
const archivoBlack = Archivo_Black({ weight: "400", subsets: ["latin"], variable: "--font-archivo-black", display: "swap" });
const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });

export const metadata: Metadata = {
  title: "Examutor: online testing and tuition",
  description: "Practice tests, mock exams, lessons, videos and a personal tutor in one place. Starting with the Digital SAT.",
  appleWebApp: { capable: true, title: "Examutor", statusBarStyle: "black-translucent" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  // The app is dark-only (docs/product/DESIGN_SYSTEM.md section 4.1).
  colorScheme: "dark",
  themeColor: "#141414",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${archivoBlack.variable} ${inter.variable}`}>
      <body className="min-h-dvh">{children}</body>
    </html>
  );
}
