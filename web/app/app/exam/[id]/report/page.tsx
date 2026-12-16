"use client";

import { SECTION_NAMES } from "@/lib/sections";
import { use, useEffect, useState } from "react";
import { ApiError, get, type Report } from "@/lib/api";
import { Card, ErrorNote, useTabTitle } from "@/components/ui";
import { Crumbs } from "@/components/app-nav";
import { RichText } from "@/components/rich-text";
import { Bar } from "@/components/progress";
import { skillName } from "@/lib/catalogue";
import { useCurrentStudent } from "@/lib/current-student";
import { paceAdviceKey, span } from "@/lib/mock-pace";
import { SITE_NAME } from "@/lib/site";
import { MIN_SKILL_QUESTIONS, rankSkills } from "@/lib/report-skills";
import { ReviewAnswers } from "@/components/exam/review-answers";
import { useT } from "@/components/i18n-provider";

const NAMES = SECTION_NAMES;

export default function ReportPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [rep, setRep] = useState<Report | null>(null);
  useTabTitle(t("report.title"));
  const units = { s: t("report.s"), min: t("report.min") };
  const [error, setError] = useState<string | null>(null);
  const [only, setOnly] = useState<"all" | "wrong">("wrong");
  const student = useCurrentStudent();
  useEffect(() => {
    get<Report>(`/exams/${id}/report`)
      .then(setRep)
      .catch((e) => setError(e instanceof ApiError ? e.message : t("report.loadFailed")));
  }, [id]);
  if (error) return <ErrorNote message={error} />;
  if (!rep) return <p>{t("common.loading")}</p>;
  const rows = rep.review.filter((r) => r.counted && (only === "all" || !r.correct));
  const area = student ? `/app/s/${student.id}` : null;
  // Skills with enough questions to tell, most marks lost first; the rest are listed unranked.
  const { ranked, tooFew, toWork } = rankSkills(rep.counts.skills);
  const unit = rep.unit ?? t("exam.module");
  const incomplete = rep.counts.incomplete ?? [];
  return (
    <div className="flex flex-col gap-5">
      <Crumbs trail={[{ label: t("nav.mock"), href: area ? `${area}/mock` : "/app/exam" }, { label: t("report.results") }]} />
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("report.yourResults")}</h1>
      <p className="text-sm text-muted-foreground">{rep.label}</p>
      {rep.estimate ? (
        <Card>
          <p className="font-display text-2xl font-light">{t("report.estimate", { name: SITE_NAME, low: rep.estimate.low, high: rep.estimate.high })}</p>
        </Card>
      ) : (
        <Card>
          <p>{t("report.noEstimate", { name: SITE_NAME })}</p>
        </Card>
      )}
      {incomplete.length > 0 && (
        <Card className="border-2 border-warning">
          <p className="font-semibold">{t("report.incomplete")}</p>
          <p className="mt-1 text-sm">
            {t("report.incompleteBody", { sections: incomplete.map((s) => NAMES[s] ?? s).join(t("report.or")) })}
          </p>
        </Card>
      )}
      {(rep.repeated_questions ?? 0) > 0 && (
        <p className="text-sm text-muted-foreground">
          {t("report.repeated", { n: rep.repeated_questions ?? 0 })}
        </p>
      )}
      {Object.entries(rep.counts.sections).map(([sec, v]) => (
        <Card key={sec}>
          <h2 className="font-display text-2xl leading-[0.95]">{NAMES[sec] ?? sec}: {t("report.nOf", { n: v.correct, total: v.scored })}</h2>
          <ul className="mt-2 flex flex-col gap-1 text-sm">
            {Object.entries(v.modules).map(([n, m]) => (
              <li key={n} className="flex justify-between">
                <span>
                  {m.unreached !== undefined
                    ? t("report.notReached", { n: m.unreached })
                    : `${unit} ${n}${m.route ? ` ${t("report.route", { route: m.route })}` : ""}${m.band != null ? ` ${t("report.band", { band: m.band })}` : ""}`}
                </span>
                <span className="tabular-nums">{m.correct}/{m.scored}</span>
              </li>
            ))}
          </ul>
        </Card>
      ))}
      {rep.pacing.timed > 0 && (
        <Card className="flex flex-col gap-4">
          <div>
            <h2 className="font-display text-2xl leading-[0.95]">{t("report.timeWent")}</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {t("report.timeWentBody")}
            </p>
          </div>
          <ul className="flex flex-col gap-4">
            {Object.entries(rep.pacing.sections).filter(([, p]) => p.timed > 0 && p.median_seconds !== null).map(([sec, p]) => {
              const adv = paceAdviceKey(p);
              const advice = adv && t(`report.advice.${adv.key}`, { n: adv.n });
              return (
                <li key={sec} className="flex flex-col gap-2 rounded-md bg-muted px-4 py-3">
                  <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                    <span className="font-semibold text-heading">{NAMES[sec] ?? sec}</span>
                    <span className="text-sm tabular-nums">
                      {t("report.you", { time: span(p.median_seconds!, units) })}{p.target_seconds ? ` · ${t("report.allows", { time: span(p.target_seconds, units) })}` : ""}
                    </span>
                  </div>
                  <dl className="grid grid-cols-3 gap-2 text-center text-sm">
                    <Stat n={p.rushed_misses} label={t("report.rushedMisses")} />
                    <Stat n={p.slow_misses} label={t("report.slowMisses")} />
                    <Stat n={p.slow_correct} label={t("report.slowRight")} />
                  </dl>
                  {advice && <p className="text-sm">{advice}</p>}
                </li>
              );
            })}
          </ul>
        </Card>
      )}
      {area && toWork.length > 0 && (
        <Card className="flex flex-col gap-3 border-2 border-primary">
          <h2 className="font-display text-2xl leading-[0.95]">{t("report.workOn")}</h2>
          <p className="text-sm text-muted-foreground">{t("report.workOnBody")}</p>
          <ul className="flex flex-col gap-2">
            {toWork.map(([k, v]) => (
              <li key={k}>
                <a href={`${area}/lessons/LESSON-${k}`} className="flex min-h-12 items-center justify-between gap-3 rounded-md border border-border px-4 py-2 hover:border-primary">
                  <span className="font-medium text-heading">{skillName(k)}</span>
                  <span className="shrink-0 text-sm text-muted-foreground">{v.correct}/{v.scored} · {t("report.lesson")}</span>
                </a>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Card>
        <h2 className="mb-3 font-display text-2xl leading-[0.95]">{t("practice.bySkill")}</h2>
        <ul className="flex flex-col gap-3 text-sm">
          {ranked.map(([k, v]) => (
            <li key={k} className="flex flex-col gap-1">
              <div className="flex justify-between gap-3"><span>{skillName(k)}</span><span className="tabular-nums">{v.correct}/{v.scored}</span></div>
              <Bar value={v.correct} max={Math.max(v.scored, 1)} label={t("practice.skillCorrect", { skill: skillName(k) })} />
            </li>
          ))}
          {tooFew.map(([k, v]) => (
            <li key={k} className="flex justify-between gap-3 text-muted-foreground">
              <span>{skillName(k)}</span>
              <span className="tabular-nums">{v.correct}/{v.scored} · {t("report.tooFew")}</span>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-muted-foreground">
          {t("report.rankRule", { n: MIN_SKILL_QUESTIONS })}
        </p>
      </Card>
      <div className="flex items-center justify-between">
        <h2 className="font-display text-2xl leading-[0.95]">{t("report.reviewQuestions")}</h2>
        <button className="min-h-11 font-semibold text-primary underline" onClick={() => setOnly(only === "all" ? "wrong" : "all")}>
          {only === "all" ? t("report.onlyMisses") : t("practice.showAll")}
        </button>
      </div>
      {rows.length === 0 && <p>{t("report.nothing")}</p>}
      {rows.map((r) => (
        <Card key={`${r.section}-${r.module_no}-${r.position}`} className="flex flex-col gap-2">
          <p className="text-sm text-muted-foreground">{NAMES[r.section] ?? r.section}{r.number || r.section.startsWith("session_") ? "" : `, ${unit} ${r.module_no}`}, {t("report.question", { n: r.number ?? r.position })}</p>
          {r.question.stimulus && (
            <RichText text={r.question.stimulus} math={r.question.section === "math"} className="rounded-sm bg-muted p-3 text-sm" />
          )}
          <RichText text={r.question.stem} math={r.question.section === "math"} />
          <ReviewAnswers question={r.question} yours={r.your_answer} correct={r.feedback.correct_answer} />
          <p className="font-semibold">
            {r.correct ? t("report.correct") : t("report.incorrect")}
          </p>
          {r.seconds !== null && (
            <p className="text-sm text-muted-foreground">
              {t("report.time", { time: span(r.seconds, units) })}{r.pace ? ` · ${t(`report.pace.${r.pace}`)}` : ""}
            </p>
          )}
          {r.feedback.explanation && (
            <RichText text={r.feedback.explanation} math={r.question.section === "math"} className="text-sm" />
          )}
        </Card>
      ))}
      <div className="flex flex-wrap gap-x-5 gap-y-1">
        <a href={area ? `${area}/skills` : "/app/practice"} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("practice.skillMap")}</a>
        <a href={area ? `${area}/mock` : "/app/exam"} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("report.mockExams")}</a>
        <a href={area ?? "/app"} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("nav.home")}</a>
      </div>
    </div>
  );
}

function Stat({ n, label }: { n: number; label: string }) {
  const t = useT();
  return (
    <div className="flex flex-col-reverse rounded-md bg-card px-2 py-2">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="font-display text-2xl tabular-nums text-heading">{n}</dd>
    </div>
  );
}
