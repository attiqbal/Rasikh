"use client";

import { ArrowRight } from "lucide-react";
import { useSignedIn } from "@/components/returning-visitor";
import { examName } from "@/lib/catalogue";
import { useT } from "@/components/i18n-provider";

/**
 * Signed in: the courses this account's students already have (packages, vouchers and family access
 * all end up as enrolments), each opening that student's study area. Signed out, or with no
 * courses yet, it renders nothing and the course list below is the whole page.
 */
export function MyCourses() {
  const me = useSignedIn();
  const t = useT();
  const rows = (me?.students ?? [])
    .filter((s) => s.consents.guardian_consent)
    .flatMap((s) => (s.exams.length ? s.exams : ["sat"]).map((exam) => ({ student: s, exam })));
  if (!me || rows.length === 0) return null;
  const many = new Set(rows.map((r) => r.student.id)).size > 1;
  return (
    <div className="mb-14" data-testid="my-courses">
      <p className="eyebrow text-muted-foreground">{t("myCourses.yours")}</p>
      <h2 className="mt-2 font-display text-3xl uppercase leading-[0.9] text-heading md:text-5xl">{t("myCourses.title")}</h2>
      <ul className="mt-6 grid gap-3 md:grid-cols-2">
        {rows.map(({ student, exam }) => (
          <li key={`${student.id}-${exam}`}>
            <a
              href={`/app/s/${student.id}?course=${exam}`}
              className="group flex min-h-16 items-center justify-between gap-3 rounded-[var(--radius-lg)] bg-card p-5 ring-2 ring-transparent transition hover:ring-primary"
            >
              <span className="flex flex-col">
                <span className="font-display text-2xl uppercase text-heading">{examName(exam)}</span>
                {many && <span className="text-sm text-muted-foreground">{student.nickname}</span>}
              </span>
              <span className="inline-flex items-center gap-1.5 text-sm font-medium text-heading">
                {t("lesson.continue")} <ArrowRight aria-hidden className="size-4 transition group-hover:translate-x-1 rtl:group-hover:-translate-x-1" />
              </span>
            </a>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-sm text-muted-foreground">{t("myCourses.another")}</p>
    </div>
  );
}
