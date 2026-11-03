import { BookOpen, Flame, PenLine, Sigma, Timer, type LucideIcon } from "lucide-react";

// The five coloured tiles are the brand lockup (docs/product/DESIGN_SYSTEM.md section 4.5).
// Math, Reading, Writing, Timer, Streak. A fixed quintet: these colours appear nowhere else.
const TILES: { label: string; icon: LucideIcon; color: string }[] = [
  { label: "Math", icon: Sigma, color: "var(--color-iris-violet)" },
  { label: "Reading", icon: BookOpen, color: "var(--color-toxic-green)" },
  { label: "Writing", icon: PenLine, color: "var(--color-ember-orange)" },
  { label: "Timed mocks", icon: Timer, color: "var(--color-schoolbus-yellow)" },
  { label: "Streaks", icon: Flame, color: "var(--color-cobalt-blue)" },
];

export function IconTiles({ size = "lg", className = "" }: { size?: "sm" | "md" | "lg"; className?: string }) {
  const box = {
    sm: "size-11 rounded-[14px] [&>svg]:size-5",
    md: "size-14 rounded-[18px] [&>svg]:size-7 sm:size-16",
    lg: "size-[58px] rounded-[20px] [&>svg]:size-7 sm:size-24 sm:rounded-[25px] sm:[&>svg]:size-11 lg:size-28",
  }[size];
  return (
    <ul aria-label="Math, Reading, Writing, Timed mocks, Streaks" className={`flex items-center justify-center gap-2 sm:gap-4 ${className}`}>
      {TILES.map(({ label, icon: Icon, color }) => (
        <li key={label} title={label} className={`grid place-items-center text-[#141414] ${box}`} style={{ background: color }}>
          <Icon aria-hidden strokeWidth={2.75} />
        </li>
      ))}
    </ul>
  );
}
