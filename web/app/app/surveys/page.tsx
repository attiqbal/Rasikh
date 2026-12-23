"use client";

// Anonymous school surveys for parents and pupils (B5). Answers are counted straight away and
// never kept with a name. A parent also decides here whether a child in grade 7 or below may answer.

import { useState } from "react";
import { Button, Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, useWhen } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { surveysApi, type SurveyForm } from "@/lib/family";
import { schoolsApi } from "@/lib/schools";
import { useLoad } from "@/lib/use-load";

export default function Surveys() {
  const t = useT();
  const { data, error, act } = useLoad(async () => {
    const [forms, me] = await Promise.all([surveysApi.mine(), schoolsApi.me()]);
    return { forms, children: me.children };
  }, []);
  const [thanks, setThanks] = useState(false);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.surveys.title")} intro={t("b5.surveys.intro")} />
      <ErrorNote message={error} />
      {thanks && <p role="status">{t("b5.surveys.thanks")}</p>}
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          {data.forms.length === 0 && <p className="text-muted-foreground">{t("b5.surveys.none")}</p>}
          {data.forms.map((f) => <Form key={f.id} f={f} onSend={async (a) => setThanks(await act(() => surveysApi.answer(f.id, a)))} />)}
          {data.children.map((c) => <ChildConsent key={c.id} id={c.id} name={c.display_name} />)}
        </>
      )}
    </div>
  );
}

function Form({ f, onSend }: { f: SurveyForm; onSend: (a: Record<string, number>) => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const when = useWhen();
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const text = (x: { ar: string; en: string }) => (locale === "ar" ? x.ar : x.en);
  return (
    <Card>
      <form className="flex flex-col gap-6" onSubmit={(e) => { e.preventDefault(); void onSend(answers); }}>
        <p className="text-sm text-muted-foreground">{t("b5.surveys.closes", { when: when(f.closes_at) })}</p>
        {f.items.map((q) => (
          <fieldset key={q.key} className="flex flex-col gap-1">
            <legend className="mb-1 font-semibold text-heading">{text(q)}</legend>
            {f.scale.map((s) => (
              <label key={s.value} className="flex min-h-11 items-center gap-3">
                <input type="radio" name={`${f.id}-${q.key}`} checked={answers[q.key] === s.value} onChange={() => setAnswers((a) => ({ ...a, [q.key]: s.value }))} className="size-5 accent-[var(--primary)]" />
                {text(s)}
              </label>
            ))}
          </fieldset>
        ))}
        <p className="text-sm text-muted-foreground">{t("b5.surveys.skip")}</p>
        <Button type="submit" className="w-fit" disabled={Object.keys(answers).length === 0}>{t("b5.surveys.send")}</Button>
      </form>
    </Card>
  );
}

function ChildConsent({ id, name }: { id: string; name: string }) {
  const t = useT();
  const { data, error, act } = useLoad(() => surveysApi.consentState(id), [id]);
  if (!data?.needed) return <ErrorNote message={error} />;
  const given = data.consent === "give";
  return (
    <Card>
      <h2 className="mb-2 font-semibold text-heading">{t("b5.surveys.childTitle", { name })}</h2>
      <p className="mb-3 text-muted-foreground">{t(given ? "b5.surveys.childYes" : "b5.surveys.childNo")}</p>
      <Btn tone={given ? "outline" : "primary"} onClick={() => act(() => surveysApi.consent(id, !given))}>{t(given ? "b5.surveys.stop" : "b5.surveys.allow")}</Btn>
      <ErrorNote message={error} />
    </Card>
  );
}
