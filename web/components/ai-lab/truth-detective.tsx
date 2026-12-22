"use client";

// AI lab, truth detective (B11): check a prepared "AI answer" claim by claim against source
// cards. No live AI, nothing sent or stored. See lib/ai-lab/truth.ts.

import { useState } from "react";
import { Btn, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { CASES, checkCase, VERDICTS, type Mark, type Verdict } from "@/lib/ai-lab/truth";

export function TruthDetective() {
  const t = useT();
  const locale = useLocale();
  const lang = locale === "ar" ? "ar" : "en";
  const [caseId, setCaseId] = useState(CASES[0].id);
  const [marks, setMarks] = useState<Record<string, Mark>>({});
  const [checked, setChecked] = useState(false);
  const c = CASES.find((x) => x.id === caseId) ?? CASES[0];
  const result = checked ? checkCase(c, marks) : null;
  const mark = (id: string, m: Partial<Mark>) => {
    setChecked(false);
    setMarks((all) => ({ ...all, [id]: { ...(all[id] ?? { verdict: null, card: null }), ...m } }));
  };
  const pick = (id: string) => { setCaseId(id); setMarks({}); setChecked(false); };
  const done = c.claims.every((cl) => marks[cl.id]?.verdict);
  const cardText = (id: string | null) => c.cards.find((k) => k.id === id);

  return (
    <Surface className="flex flex-col gap-4 p-6">
      <h2 className="text-2xl">{t("b11.truth.title")}</h2>
      <p className="text-muted-foreground">{t("b11.truth.how")}</p>
      <div className="flex flex-wrap gap-2" role="group" aria-label={t("b11.truth.pick")}>
        {CASES.map((x) => (
          <Btn key={x.id} tone={x.id === c.id ? "primary" : "outline"} aria-pressed={x.id === c.id} onClick={() => pick(x.id)}>
            {x.question[lang]} · {t("b11.truth.grade", { n: x.minGrade })}
          </Btn>
        ))}
      </div>
      <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
        <section aria-labelledby="b11-truth-answer" className="flex flex-col gap-3">
          <h3 id="b11-truth-answer" className="text-xl">{t("b11.truth.answer", { question: c.question[lang] })}</h3>
          <p className="text-sm text-muted-foreground">{t("b11.truth.prepared")}</p>
          <ol className="flex flex-col gap-4">
            {c.claims.map((cl, i) => {
              const m = marks[cl.id] ?? { verdict: null, card: null };
              const r = result?.results.find((x) => x.id === cl.id);
              return (
                <li key={cl.id}>
                  <fieldset className="flex flex-col gap-2 rounded-md border border-border p-3">
                    <legend className="px-1 font-semibold">{i + 1}. {cl.text[lang]}</legend>
                    <div className="flex flex-wrap gap-3">
                      {VERDICTS.map((v: Verdict) => (
                        <label key={v} className="flex min-h-11 items-center gap-2">
                          <input type="radio" name={`claim-${cl.id}`} className="size-5" checked={m.verdict === v} onChange={() => mark(cl.id, { verdict: v })} />
                          {t(`b11.truth.verdict.${v}`)}
                        </label>
                      ))}
                    </div>
                    {m.verdict && m.verdict !== "unsure" && (
                      <label className="flex flex-col gap-1 text-sm">
                        {t("b11.truth.whichCard")}
                        <select className="target w-fit rounded border px-2 py-1" value={m.card ?? ""} onChange={(e) => mark(cl.id, { card: e.target.value || null })}>
                          <option value="">{t("b11.truth.chooseCard")}</option>
                          {c.cards.map((k, j) => <option key={k.id} value={k.id}>{t("b11.truth.card", { n: j + 1 })}</option>)}
                        </select>
                      </label>
                    )}
                    {r && (
                      <p className={r.right ? "font-semibold" : "font-semibold text-danger"}>
                        {r.right ? t("b11.truth.right") : t("b11.truth.notYet", { verdict: t(`b11.truth.verdict.${cl.verdict}`) })}
                        {" "}
                        {cl.card ? t("b11.truth.because", { card: cardText(cl.card)?.text[lang] ?? "" }) : t("b11.truth.noCard")}
                      </p>
                    )}
                  </fieldset>
                </li>
              );
            })}
          </ol>
          <div className="flex flex-wrap gap-2">
            <Btn disabled={!done} onClick={() => setChecked(true)}>{t("b11.truth.check")}</Btn>
            <Btn tone="quiet" onClick={() => pick(c.id)}>{t("b11.truth.reset")}</Btn>
          </div>
          {result && <p aria-live="polite" className="text-lg">{t("b11.truth.score", { n: result.right, of: c.claims.length })}</p>}
          <p className="text-muted-foreground">{t("b11.truth.talk")}</p>
        </section>
        <section aria-labelledby="b11-truth-cards" className="flex flex-col gap-2">
          <h3 id="b11-truth-cards" className="text-xl">{t("b11.truth.cards")}</h3>
          <ol className="flex flex-col gap-2">
            {c.cards.map((k, j) => (
              <li key={k.id} className="rounded-md border border-border p-3">
                <p className="text-sm text-muted-foreground">{t("b11.truth.card", { n: j + 1 })} · {k.source[lang]}</p>
                <p>{k.text[lang]}</p>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </Surface>
  );
}
