"use client";

// The questions a school or authority has written: what is waiting for a second person, each
// question with its answer, and how many each standard has. Questions from the authority above
// show here too, and cannot be changed.

import Link from "next/link";
import { use, useState } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { Select, TextArea } from "@/components/ui/page";
import { PlaceFrame, StandardText, SubjectGrade, Tags, useSay } from "@/components/questions/bits";
import { useT } from "@/components/i18n-provider";
import { LETTERS, placePath, questionsApi, STATUSES, type Counted, type Place, type SchoolQuestion } from "@/lib/questions";
import { camel } from "@/lib/rasikh";
import { useLoad } from "@/lib/use-load";

export default function Questions({ params }: { params: Promise<Place> }) {
  const place = use(params);
  const t = useT();
  const say = useSay();
  const [f, setF] = useState({ subject: "", grade: "", status: "" });
  const [refused, setRefused] = useState<string | null>(null);
  const { data, error, reload } = useLoad(async () => ({
    list: await questionsApi.list(place, f),
    counts: f.subject && f.grade ? await questionsApi.standards(place, f.subject, Number(f.grade)) : null,
  }), [place.scope, f]);
  const queue = data?.list.questions.filter((q) => q.can_review) ?? [];
  const rest = data?.list.questions.filter((q) => !q.can_review) ?? [];

  async function act(run: () => Promise<unknown>) {
    setRefused(null);
    try { await run(); await reload(); return true; } catch (e) { setRefused(say(e)); return false; }
  }

  return (
    <PlaceFrame place={place} tab="list" title={t("questions.title")} intro={t(place.level === "school" ? "questions.intro" : "questions.introAuthority")}>
      <Link href={`${placePath(place)}/new`} className="inline-flex min-h-11 w-fit items-center rounded-full bg-primary px-6 font-medium text-primary-foreground">{t("questions.write")}</Link>
      <div className="grid gap-4 sm:grid-cols-3">
        <SubjectGrade any subject={f.subject} grade={f.grade} onSubject={(v) => setF({ ...f, subject: v })} onGrade={(v) => setF({ ...f, grade: v })} />
        <Select label={t("questions.statusLabel")} value={f.status} onChange={(e) => setF({ ...f, status: e.target.value })}>
          <option value="">{t("questions.anyStatus")}</option>
          {STATUSES.map((s) => <option key={s} value={s}>{t(`questions.status.${camel(s)}`)}</option>)}
        </Select>
      </div>
      <ErrorNote message={error ?? refused} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          {data.counts && <Coverage rows={data.counts} />}
          {queue.length > 0 && <Queue key={queue.map((q) => q.id).join()} questions={queue} act={act} />}
          {data.list.questions.length === 0 && <Card><p>{t(f.subject || f.grade || f.status ? "questions.emptyFilter" : "questions.empty")}</p></Card>}
          {rest.length > 0 && (
            <section aria-labelledby="all" className="flex flex-col gap-3">
              <h2 id="all" className="text-xl font-semibold text-heading">{t("questions.all", { n: rest.length })}</h2>
              <ul className="flex flex-col gap-3">{rest.map((q) => <li key={q.id}><Item q={q} place={place} secondCheck={data.list.second_check} act={act} /></li>)}</ul>
            </section>
          )}
        </>
      )}
    </PlaceFrame>
  );
}

function Coverage({ rows }: { rows: Counted[] }) {
  const t = useT();
  const covered = rows.filter((r) => r.practice > 0).length;
  return (
    <details className="rounded-lg bg-card p-5">
      <summary className="min-h-11 cursor-pointer font-semibold text-heading">{t("questions.coverage", { n: covered, all: rows.length })}</summary>
      <div className="mt-3 overflow-x-auto" tabIndex={0} role="region" aria-label={t("questions.coverageTable")}>
        <table className="w-full min-w-md text-start text-sm">
          <thead><tr className="text-start"><th className="py-2 text-start">{t("questions.standard")}</th><th className="px-3 text-end">{t("questions.use.practice")}</th><th className="text-end">{t("questions.use.check")}</th></tr></thead>
          <tbody>{rows.map((r) => (
            <tr key={r.id} className="border-t border-border align-top"><td className="py-2"><StandardText s={r} /></td><td className="px-3 py-2 text-end">{r.practice}</td><td className="py-2 text-end">{r.check}</td></tr>
          ))}</tbody>
        </table>
      </div>
    </details>
  );
}

type Act = (run: () => Promise<unknown>) => Promise<boolean>;

function Queue({ questions, act }: { questions: SchoolQuestion[]; act: Act }) {
  const t = useT();
  const [picked, setPicked] = useState<string[]>([]);
  const [note, setNote] = useState("");
  const [asking, setAsking] = useState(false);
  return (
    <section aria-labelledby="queue" className="flex flex-col gap-3">
      <h2 id="queue" className="text-xl font-semibold text-heading">{t("questions.waiting", { n: questions.length })}</h2>
      <p className="text-muted-foreground">{t("questions.waitingHow")}</p>
      <ul className="flex flex-col gap-3">
        {questions.map((q) => (
          <li key={q.id}>
            <Card>
              <label className="mb-3 flex min-h-11 items-center gap-3 font-medium text-heading">
                <input type="checkbox" className="size-5 accent-[var(--primary)]" checked={picked.includes(q.id)} onChange={(e) => setPicked(e.target.checked ? [...picked, q.id] : picked.filter((x) => x !== q.id))} />
                {t("questions.iChecked")}
              </label>
              <Body q={q} />
            </Card>
          </li>
        ))}
      </ul>
      {asking && <TextArea label={t("questions.whatToChange")} maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} />}
      <div className="flex flex-wrap gap-3">
        {!asking && <Btn disabled={picked.length === 0} onClick={() => act(() => questionsApi.review(picked, true, null))}>{t("questions.accept", { n: picked.length })}</Btn>}
        {asking
          ? <Btn disabled={!note.trim() || picked.length === 0} onClick={() => act(() => questionsApi.review(picked, false, note))}>{t("questions.sendBack")}</Btn>
          : <Btn tone="outline" disabled={picked.length === 0} onClick={() => setAsking(true)}>{t("questions.askChange")}</Btn>}
        {asking && <Btn tone="quiet" onClick={() => setAsking(false)}>{t("screens.cancel")}</Btn>}
      </div>
    </section>
  );
}

function Body({ q }: { q: SchoolQuestion }) {
  const t = useT();
  return (
    <div className="flex flex-col gap-3">
      <div lang={q.language} dir={q.language === "ar" ? "rtl" : "ltr"} className="flex flex-col gap-2">
        {q.passage && <p className="whitespace-pre-line text-muted-foreground">{q.passage}</p>}
        <p className="whitespace-pre-line text-lg font-semibold text-heading">{q.stem}</p>
        {q.options.length > 0 && (
          <ul className="flex flex-col gap-1">
            {q.options.map((o, i) => {
              const right = q.answers[0] === LETTERS[i];
              return <li key={i} className={right ? "font-semibold text-heading" : ""}>{right ? "✓ " : "○ "}{o}{right && <span className="sr-only"> ({t("questions.right")})</span>}</li>;
            })}
          </ul>
        )}
      </div>
      {q.options.length === 0 && <p>{t("questions.answerIs")} <bdi dir="ltr" className="font-semibold text-heading">{q.answers.join(" / ")}</bdi></p>}
      {q.explanation && <p lang={q.language} dir="auto" className="whitespace-pre-line text-sm">{q.explanation}</p>}
      <Tags tags={q.standards} />
      <p className="text-sm text-muted-foreground">{[t(`questions.level.${q.level}`), t(`questions.use.${q.use}`)].join(" · ")}</p>
    </div>
  );
}

function Item({ q, place, secondCheck, act }: { q: SchoolQuestion; place: Place; secondCheck: boolean; act: Act }) {
  const t = useT();
  const [sure, setSure] = useState(false);
  const status = q.status === "published" && !q.live ? "retired" : q.status;
  return (
    <details className="rounded-lg bg-card p-5">
      <summary className="min-h-11 cursor-pointer">
        <span lang={q.language} dir="auto" className="font-semibold text-heading">{q.stem}</span>
        <span className="mt-1 flex flex-wrap gap-2 text-sm text-muted-foreground">
          <span className="rounded-full border border-border px-2">{t(`questions.status.${camel(status)}`)}</span>
          <span>{t(`b7.subjects.${q.subject}`)}</span>
          {q.standards[0] && <span>{t("school.gradeShort", { grade: q.standards[0].grade })}</span>}
          <span>{t(`questions.use.${q.use}`)}</span>
          {q.from_above && <span>{t("questions.fromAbove")}</span>}
        </span>
      </summary>
      <div className="mt-4 flex flex-col gap-4">
        <Body q={q} />
        {q.note && <p dir="auto" className="rounded-sm border border-border p-3"><span className="font-semibold text-heading">{t("questions.changeAsked")}</span> {q.note}</p>}
        {q.can_change && q.status !== "retired" && (
          <div className="flex flex-wrap items-center gap-3">
            <Link href={`${placePath(place)}/edit/${q.id}`} className="inline-flex min-h-11 items-center underline">{t("questions.change")}</Link>
            {q.status === "draft" && <Btn tone="outline" onClick={() => act(() => questionsApi.submit(q.id))}>{t(secondCheck ? "questions.sendForCheck" : "questions.publish")}</Btn>}
            {sure
              ? <Btn tone="danger" onClick={() => act(() => questionsApi.retire(q.id))}>{t("questions.retireSure")}</Btn>
              : <Btn tone="quiet" onClick={() => setSure(true)}>{t("questions.retire")}</Btn>}
          </div>
        )}
      </div>
    </details>
  );
}
