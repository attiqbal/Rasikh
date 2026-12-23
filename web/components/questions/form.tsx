"use client";
// Write or change one question: its standards, the words, the choices or a typed number, and why
// the answer is right. Saved as a draft, then sent for a second person to check.

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { Select, TextArea } from "@/components/ui/page";
import { placeLoader, StandardChooser, SubjectGrade, useSay } from "@/components/questions/bits";
import { useLocale, useT } from "@/components/i18n-provider";
import { useFormSubject } from "@/components/subject-picker";
import { newKey } from "@/lib/api";
import { LETTERS, LEVELS, placePath, questionsApi, type Place, type QuestionIn, type SchoolQuestion, type Use } from "@/lib/questions";

export function QuestionForm({ place, q, secondCheck }: { place: Place; q?: SchoolQuestion; secondCheck: boolean }) {
  const t = useT();
  const locale = useLocale();
  const say = useSay();
  const router = useRouter();
  const [subject, setSubject] = useFormSubject(q?.subject, !q);
  const [grade, setGrade] = useState(String(q?.standards[0]?.grade ?? 1));
  const [standards, setStandards] = useState<string[]>(q?.standards.map((s) => s.id) ?? []);
  const [f, setF] = useState({
    kind: q && q.options.length === 0 ? "number" : "choice", stem: q?.stem ?? "", passage: q?.passage ?? "",
    options: q?.options.length ? q.options : ["", "", "", ""], right: q?.options.length ? q.answers[0] : "",
    numbers: q && !q.options.length ? q.answers.join(" | ") : "", explanation: q?.explanation ?? "",
    hint: q?.hints[0] ?? "", language: q?.language ?? locale, level: q?.level ?? "medium", use: q?.use ?? ("practice" as Use),
  });
  const [key] = useState(() => newKey("question"));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const set = (p: Partial<typeof f>) => setF((o) => ({ ...o, ...p }));
  const choice = f.kind === "choice";
  const fixed = !!q && (q.live || q.version > 1); // pupils may have seen it: subject and use stay
  const ready = standards.length > 0 && f.stem.trim() !== "" && (choice ? f.right !== "" : f.numbers.trim() !== "");
  const dir = f.language === "ar" ? "rtl" : "ltr";

  async function save(send: boolean) {
    setBusy(true); setError(null);
    const body: QuestionIn = {
      stem: f.stem, options: choice ? f.options : [], answers: choice ? [f.right] : f.numbers.split("|"),
      language: f.language as "ar" | "en", level: f.level, use: f.use, passage: f.passage.trim() || null,
      explanation: f.explanation.trim() || null, hints: f.hint.trim() ? [f.hint, ...(q?.hints.slice(1) ?? [])] : [], standard_ids: standards,
    };
    try {
      const saved = q ? await questionsApi.change(q.id, body) : await questionsApi.write(place, body, key);
      if (send) await questionsApi.submit(saved.id);
      router.push(placePath(place));
    } catch (e) { setError(say(e)); setBusy(false); }
  }

  return (
    <form className="flex flex-col gap-5" onSubmit={(e) => { e.preventDefault(); void save(true); }}>
      {q?.note && <Card><h2 className="font-semibold text-heading">{t("questions.changeAsked")}</h2><p dir="auto" className="mt-1 whitespace-pre-line">{q.note}</p></Card>}
      {q?.live && <p className="text-muted-foreground">{t("questions.newVersion")}</p>}
      <Card>
        <div className="flex flex-col gap-4">
          <h2 className="text-xl font-semibold text-heading">{t("questions.what")}</h2>
          {fixed ? <p>{t(`b7.subjects.${subject}`)}</p> : null}
          <div className="grid gap-4 sm:grid-cols-2">
            {fixed
              ? <Select label={t("school.grade")} value={grade} onChange={(e) => { setGrade(e.target.value); setStandards([]); }}>
                  {Array.from({ length: 13 }, (_, g) => <option key={g} value={g}>{g === 0 ? t("school.kg") : g}</option>)}
                </Select>
              : <SubjectGrade subject={subject} grade={grade} onSubject={(v) => { setSubject(v); setStandards([]); }} onGrade={(v) => { setGrade(v); setStandards([]); }} />}
          </div>
          <StandardChooser load={placeLoader(place, subject, grade)} deps={[place.scope, subject, grade]} chosen={standards} onChange={setStandards} max={5} />
        </div>
      </Card>
      <Card>
        <div className="flex flex-col gap-4">
          <h2 className="text-xl font-semibold text-heading">{t("questions.words")}</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label={t("questions.language")} value={f.language} onChange={(e) => set({ language: e.target.value as "ar" | "en" })}>
              <option value="ar">{t("screens.arabic")}</option><option value="en">{t("screens.english")}</option>
            </Select>
            <Select label={t("questions.answerType")} value={f.kind} onChange={(e) => set({ kind: e.target.value })}>
              <option value="choice">{t("questions.typeChoice")}</option><option value="number">{t("questions.typeNumber")}</option>
            </Select>
          </div>
          <TextArea label={t("questions.passage")} hint={t("questions.passageHint")} lang={f.language} dir={dir} rows={3} maxLength={8000} value={f.passage} onChange={(e) => set({ passage: e.target.value })} />
          <TextArea label={t("questions.stem")} required lang={f.language} dir={dir} rows={3} maxLength={2000} value={f.stem} onChange={(e) => set({ stem: e.target.value })} />
          {choice ? (
            <fieldset className="flex flex-col gap-3">
              <legend className="mb-1.5 text-sm font-medium text-heading">{t("questions.choices")}</legend>
              {f.options.map((o, i) => (
                <div key={i} className="flex items-center gap-3">
                  <label className="grid size-11 shrink-0 place-items-center">
                    <input type="radio" name="right" checked={f.right === LETTERS[i]} onChange={() => set({ right: LETTERS[i] })} aria-label={t("questions.rightOne", { letter: t(`rasikh.letter.${LETTERS[i].toLowerCase()}`) })} className="size-5 accent-[var(--primary)]" />
                  </label>
                  <input value={o} maxLength={500} lang={f.language} dir={dir} aria-label={t("questions.choice", { letter: t(`rasikh.letter.${LETTERS[i].toLowerCase()}`) })}
                    onChange={(e) => set({ options: f.options.map((x, j) => (j === i ? e.target.value : x)) })}
                    className="min-h-12 w-full min-w-0 rounded-sm border border-border bg-background px-3 text-heading" />
                </div>
              ))}
              <div className="flex flex-wrap gap-2">
                {f.options.length < 6 && <Btn tone="outline" onClick={() => set({ options: [...f.options, ""] })}>{t("questions.addChoice")}</Btn>}
                {f.options.length > 2 && <Btn tone="quiet" onClick={() => set({ options: f.options.slice(0, -1), right: f.right === LETTERS[f.options.length - 1] ? "" : f.right })}>{t("questions.dropChoice")}</Btn>}
              </div>
            </fieldset>
          ) : <Field label={t("questions.number")} hint={t("questions.numberHint")} dir="ltr" maxLength={80} value={f.numbers} onChange={(e) => set({ numbers: e.target.value })} />}
          <TextArea label={t("questions.explanation")} hint={t("questions.explanationHint")} lang={f.language} dir={dir} maxLength={2000} value={f.explanation} onChange={(e) => set({ explanation: e.target.value })} />
          <TextArea label={t("questions.hint")} rows={2} lang={f.language} dir={dir} maxLength={500} value={f.hint} onChange={(e) => set({ hint: e.target.value })} />
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label={t("questions.levelLabel")} value={f.level} onChange={(e) => set({ level: e.target.value as typeof f.level })}>
              {LEVELS.map((l) => <option key={l} value={l}>{t(`questions.level.${l}`)}</option>)}
            </Select>
            <Select label={t("questions.useLabel")} hint={t("questions.useHint")} disabled={fixed} value={f.use} onChange={(e) => set({ use: e.target.value as Use })}>
              <option value="practice">{t("questions.use.practice")}</option><option value="check">{t("questions.use.check")}</option>
            </Select>
          </div>
        </div>
      </Card>
      <ErrorNote message={error} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={busy || !ready}>{t(secondCheck ? "questions.sendForCheck" : "questions.publish")}</Button>
        <Button type="button" variant="ghost" disabled={busy || !ready} onClick={() => save(false)}>{t("questions.saveDraft")}</Button>
      </div>
    </form>
  );
}
