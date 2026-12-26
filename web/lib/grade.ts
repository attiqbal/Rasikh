// How a class's grade is said on screen. Grade 0 is kindergarten: "KG", never "Grade 0".
import type { T } from "@/lib/i18n";

export function gradeName(t: T, grade: number): string {
  return grade === 0 ? t("school.kg") : t("school.gradeShort", { grade });
}

/** "Grade 5 · 2026-2027", or "KG · 2026-2027". */
export function gradeYear(t: T, grade: number, year: string): string {
  return grade === 0 ? `${t("school.kg")} · ${year}` : t("school.gradeYear", { grade, year });
}
