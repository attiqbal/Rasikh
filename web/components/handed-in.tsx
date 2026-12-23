"use client";

// What a pupil handed in and what the teacher sent back, opened from short-lived links (Rasikh B3):
// photos and files, handwriting pages, the teacher's voice note and pen marks. Opening a pupil's
// file is recorded for the family's privacy page. A machine reading of a photo helps the teacher
// read it; it is never a mark.

import { useEffect, useState } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { InkCanvas } from "@/components/ui/ink-canvas";
import { useWords } from "@/components/rubrics";
import { useT } from "@/components/i18n-provider";
import { useSubjectName } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import { b3Api, type ChildFeedback, type Criterion, type Feedback, type Reading, type Submission } from "@/lib/assignments";
import { parseInk, type InkDocument } from "@/lib/ink";

async function inkFrom(url: string): Promise<InkDocument> {
  const res = await fetch(url);
  if (!res.ok) throw new Error("ink");
  return parseInk(await res.text());
}

export function OpenFile({ assignmentId, pupil, file, n }: { assignmentId: string; pupil: string; file: string; n: number }) {
  const t = useT();
  const [failed, setFailed] = useState(false);
  return (
    <span>
      <button type="button" className="min-h-11 underline" onClick={async () => {
        setFailed(false);
        const w = window.open("", "_blank"); // opened inside the tap, or browsers block it
        if (w) w.opener = null;
        try { const url = await b3Api.fileUrl(assignmentId, pupil, file); if (w) w.location.href = url; else window.location.href = url; }
        catch { w?.close(); setFailed(true); }
      }}>{t("handed.openFile", { n })}</button>
      {failed && <span role="alert" className="ms-2 text-sm text-danger">{t("handed.failed")}</span>}
    </span>
  );
}

export function HandedIn({ assignmentId, pupil, name, submission }: { assignmentId: string; pupil: string; name: string; submission: Submission & { transcripts: Record<string, Reading> } }) {
  const t = useT();
  const [readings, setReadings] = useState(submission.transcripts);
  const [error, setError] = useState<string | null>(null);
  return (
    <div className="my-2 flex flex-col gap-2">
      {submission.file_ids.map((f, i) => (
        <div key={f}>
          <span className="flex flex-wrap items-center gap-x-4">
            <OpenFile assignmentId={assignmentId} pupil={pupil} file={f} n={i + 1} />
            {!readings[f] && <button type="button" className="min-h-11 text-sm underline" onClick={async () => {
              setError(null);
              try { const r = await b3Api.readFile(assignmentId, pupil, f); setReadings((x) => ({ ...x, [f]: r })); }
              catch (e) { setError(e instanceof ApiError ? e.message : t("handed.failed")); }
            }}>{t("handed.read")}</button>}
          </span>
          {readings[f] && <blockquote className="border-s-2 border-hairline ps-3 text-sm"><p className="text-muted-foreground">{t("handed.machine")}</p><p dir="auto" className="whitespace-pre-wrap">{readings[f].text}</p></blockquote>}
        </div>
      ))}
      {submission.ink_ids.map((f, i) => <InkPage key={f} label={t("handed.inkOf", { name, n: i + 1 })} open={t("handed.openInk", { n: i + 1 })} load={async () => inkFrom(await b3Api.fileUrl(assignmentId, pupil, f))} />)}
      <ErrorNote message={error} />
    </div>
  );
}

function InkPage({ label, open, load }: { label: string; open: string; load: () => Promise<InkDocument> }) {
  const t = useT();
  const [doc, setDoc] = useState<InkDocument | null>(null);
  const [failed, setFailed] = useState(false);
  return (
    <div className="flex flex-col gap-2">
      <button type="button" className="min-h-11 w-fit underline" aria-expanded={!!doc} onClick={() => { if (doc) { setDoc(null); return; } setFailed(false); load().then(setDoc, () => setFailed(true)); }}>{open}</button>
      {failed && <p role="alert" className="text-sm text-danger">{t("handed.failed")}</p>}
      {doc && <InkCanvas value={doc} onChange={() => {}} readOnly height={360} label={label} />}
    </div>
  );
}

/** The teacher writes on a copy of the pupil's page; the pupil's own page is never changed. */
export function MarkOnPage({ assignmentId, pupil, file, value, onChange }: { assignmentId: string; pupil: string; file: string; value: InkDocument | null; onChange: (d: InkDocument | null) => void }) {
  const t = useT();
  const [failed, setFailed] = useState(false);
  if (!value) {
    return (
      <span>
        <Btn tone="outline" onClick={() => { setFailed(false); b3Api.fileUrl(assignmentId, pupil, file).then(inkFrom).then((d) => onChange({ ...d, id: crypto.randomUUID() }), () => setFailed(true)); }}>{t("handed.markPage")}</Btn>
        {failed && <span role="alert" className="ms-2 text-sm text-danger">{t("handed.failed")}</span>}
      </span>
    );
  }
  return (
    <div className="flex flex-col gap-2">
      <InkCanvas value={value} onChange={onChange} height={360} label={t("handed.markPage")} />
      <Btn tone="quiet" className="self-start" onClick={() => onChange(null)}>{t("handed.dropMarks")}</Btn>
    </div>
  );
}

/** The teacher's voice note and pen marks on a piece of feedback. */
export function TeacherMedia({ feedback }: { feedback: Pick<Feedback, "id" | "has_voice" | "has_ink"> }) {
  const t = useT();
  const [src, setSrc] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  if (!feedback.has_voice && !feedback.has_ink) return null;
  return (
    <div className="flex flex-col gap-1">
      {feedback.has_voice && (src ? <audio controls autoPlay src={src} className="max-w-full" /> : (
        <button type="button" className="min-h-11 w-fit underline" onClick={() => { setFailed(false); b3Api.mediaUrl(feedback.id, "voice").then(setSrc, () => setFailed(true)); }}>{t("handed.listen")}</button>
      ))}
      {failed && <p role="alert" className="text-sm text-danger">{t("handed.failed")}</p>}
      {feedback.has_ink && <InkPage label={t("handed.seeMarks")} open={t("handed.seeMarks")} load={async () => inkFrom(await b3Api.mediaUrl(feedback.id, "ink"))} />}
    </div>
  );
}

/** One level for each criterion; the server adds the points. */
export function LevelPicker({ criteria, value, onChange }: { criteria: Criterion[]; value: Record<string, number>; onChange: (v: Record<string, number>) => void }) {
  const t = useT();
  const words = useWords();
  return (
    <div className="flex flex-col gap-3">
      {criteria.map((c) => (
        <fieldset key={c.code}>
          <legend className="mb-1 text-sm font-medium text-heading">{words(c)}</legend>
          <div className="flex flex-col">
            {c.levels.map((l) => (
              <label key={l.points} className="flex min-h-11 items-center gap-3">
                <input type="radio" className="size-5 shrink-0 accent-[var(--primary)]" checked={value[c.code] === l.points} onChange={() => onChange({ ...value, [c.code]: l.points })} />
                <span>{words(l)} <span className="text-sm text-muted-foreground">({t("rubric.points", { n: l.points })})</span></span>
              </label>
            ))}
          </div>
        </fieldset>
      ))}
    </div>
  );
}

/** A parent sees what the teacher wrote and what their child did about it. */
export function ChildFeedbackList({ classId, pupil }: { classId: string; pupil: string }) {
  const t = useT();
  const subjectName = useSubjectName();
  const [rows, setRows] = useState<ChildFeedback[]>([]);
  useEffect(() => { b3Api.childFeedback(classId, pupil).then(setRows, () => setRows([])); }, [classId, pupil]);
  if (rows.length === 0) return null;
  return (
    <Card>
      <h3 className="mb-2 font-semibold text-heading">{t("handed.childFeedback")}</h3>
      {rows.map((f) => (
        <details key={f.id} className="border-b border-hairline last:border-0">
          <summary className="min-h-11 cursor-pointer py-2">{f.title} <span className="text-sm text-muted-foreground">· {subjectName(f.subject)}</span></summary>
          <div className="flex flex-col gap-2 pb-3">
            {f.comment && <p dir="auto" className="whitespace-pre-wrap">{f.comment}</p>}
            <TeacherMedia feedback={f} />
            <p className="text-sm font-medium text-heading">{t("handed.nextSteps")}</p>
            <ol className="ms-5 list-decimal">
              {f.next_steps.map((s) => <li key={s.step} dir="auto">{s.text}<span className="block text-sm text-muted-foreground">{s.response ? t("b3.feedback.answer", { text: s.response }) : t("handed.notYet")}</span></li>)}
            </ol>
          </div>
        </details>
      ))}
    </Card>
  );
}
