import type { ReactNode } from "react";

export const metadata = {
  title: "Examutor SAT",
  description: "Understand the student. Diagnose the gap. Build the path to a stronger score.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
