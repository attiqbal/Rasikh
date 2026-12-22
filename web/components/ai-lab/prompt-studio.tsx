"use client";

// The prompt studio (AI lab, B11): pupils from Grade 8, with their teacher's and parent's yes,
// write a prompt for a challenge and see what a real model writes. The checklist of what makes a
// prompt clear comes from code on the server, not from the model, and is never a score. Pupils
// keep their earlier tries on the side to compare how the wording changed the answer.

import { useEffect, useState } from "react";
import { Check, X } from "lucide-react";
import { ErrorNote } from "@/components/ui";
import { Btn, LiveStatus, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { promptStudioApi, type Run, type Studio } from "@/lib/ai-lab/prompts";

const camel = (s: string) => s.replace(/_(\w)/g, (_m, c: string) => c.toUpperCase());

function Checklist({ run, keys }: { run: Run; keys: Studio["checks"] }) {
  const t = useT();
  return (
    <ul className="flex flex-wrap gap-2" aria-label={t("b11.prompts.checklist")}>
      {keys.map((k) => {
        const on = !!run.checks[k];
        return (
          <li key={k} className={`flex items-center gap-1 rounded-full border px-3 py-1 text-sm ${on ? "border-primary text-heading" : "border-border text-muted-foreground"}`}>
            {on ? <Check aria-hidden className="size-4" /> : <X aria-hidden className="size-4" />}
            <span>{t(`b11.prompts.check.${k}`)}</span>
            <span className="sr-only">{on ? t("b11.prompts.has") : t("b11.prompts.missing")}</span>
          </li>
        );
      })}
    </ul>
  );
}

function RunView({ run, keys }: { run: Run; keys: Studio["checks"] }) {
  const t = useT();
  const shown = run.outcome === "served" || run.outcome === "refused_by_model" || run.outcome === "safety";
  return (
    <div className="flex flex-col gap-2">
      {run.prompt && <p dir="auto" className="whitespace-pre-wrap rounded-md bg-surface-2 p-3 text-sm">{run.prompt}</p>}
      {run.outcome !== "safety" && <Checklist run={run} keys={keys} />}
      {shown && run.reply ? (
        <div className="flex flex-col gap-1">
          <span className="text-xs text-muted-foreground">{t(run.outcome === "safety" ? "b11.prompts.safetyLabel" : "b11.prompts.replyLabel")}</span>
          <p dir="auto" lang={run.language} className="whitespace-pre-wrap leading-relaxed">{run.reply}</p>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">{t(`b11.prompts.outcome.${camel(run.outcome)}`)}</p>
      )}
    </div>
  );
}

export function PromptStudio({ classId }: { classId: string }) {
  const t = useT();
  const locale = useLocale();
  const [studio, setStudio] = useState<Studio | null>(null);
  const [chosen, setChosen] = useState<string>("");
  const [lang, setLang] = useState<"ar" | "en">(locale);
  const [prompt, setPrompt] = useState("");
  const [runs, setRuns] = useState<Run[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    promptStudioApi.studio(classId, locale).then((s) => { setStudio(s); setChosen((c) => c || s.challenges[0]?.id || ""); },
      (e) => setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed")));
    promptStudioApi.mine(classId).then(setRuns, () => setRuns([]));
  }, [classId, locale, t]);

  if (error && !studio) return <ErrorNote message={error} />;
  if (!studio) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  const challenge = studio.challenges.find((c) => c.id === chosen);
  const tries = runs.filter((r) => r.challenge === chosen);

  async function go() {
    setError(null);
    setBusy(true);
    try {
      const r = await promptStudioApi.run(classId, { challenge: chosen, prompt: prompt.trim(), language: lang });
      setRuns((rs) => [r, ...rs]);
    } catch (e) {
      setError(e instanceof ApiError && e.status === 422 ? t("b11.prompts.tooLong") : t("rasikh.saveFailed"));
    } finally { setBusy(false); }
  }

  return (
    <div className="flex flex-col gap-4">
      <p className="text-sm text-muted-foreground">{t("b11.prompts.about")}</p>
      {!studio.available && (
        <Surface className="rounded-2xl p-4">
          <p>{t(`b11.prompts.off.${camel(studio.reason ?? "notPermitted")}`, {})}</p>
        </Surface>
      )}
      <div className="flex flex-wrap gap-2" role="group" aria-label={t("b11.prompts.challenges")}>
        {studio.challenges.map((c) => (
          <Btn key={c.id} tone={c.id === chosen ? "primary" : "outline"} aria-pressed={c.id === chosen} onClick={() => setChosen(c.id)}>
            {c.title}
          </Btn>
        ))}
      </div>
      {challenge && (
        <Surface className="flex flex-col gap-3 rounded-2xl p-5">
          <h3 className="font-semibold text-heading">{challenge.title}</h3>
          <p>{challenge.goal}</p>
          {challenge.material && (
            <blockquote dir="auto" className="border-s-4 border-primary ps-3 text-sm leading-relaxed">{challenge.material}</blockquote>
          )}
          <label className="flex flex-col gap-1 text-sm">
            <span>{t("b11.prompts.yourPrompt")}</span>
            <textarea value={prompt} maxLength={1200} rows={5} dir="auto" onChange={(e) => setPrompt(e.target.value)}
              className="rounded-md border border-border bg-background p-3 text-base text-heading" />
          </label>
          <div className="flex flex-wrap items-center gap-3">
            <label className="flex items-center gap-2 text-sm">
              <span>{t("b11.prompts.answerIn")}</span>
              <select value={lang} onChange={(e) => setLang(e.target.value as "ar" | "en")} className="target rounded-md border px-3">
                <option value="ar">{t("b11.prompts.lang.ar")}</option>
                <option value="en">{t("b11.prompts.lang.en")}</option>
              </select>
            </label>
            <Btn onClick={go} disabled={busy || !prompt.trim() || !studio.available}>{busy ? t("b11.prompts.running") : t("b11.prompts.run")}</Btn>
            <span className="text-sm text-muted-foreground">{t("b11.prompts.perDay", { n: studio.runs_per_day })}</span>
          </div>
          <ErrorNote message={error} />
          <LiveStatus>{busy ? t("b11.prompts.running") : ""}</LiveStatus>
        </Surface>
      )}
      {tries.length > 0 && (
        <section aria-labelledby="prompt-tries" className="flex flex-col gap-3">
          <h3 id="prompt-tries" className="font-semibold text-heading">{t("b11.prompts.tries")}</h3>
          <p className="text-sm text-muted-foreground">{t("b11.prompts.compare")}</p>
          <ol className="grid gap-3 md:grid-cols-2">
            {tries.slice(0, 4).map((r, i) => (
              <li key={r.id}>
                <Surface className="flex h-full flex-col gap-2 rounded-2xl p-4">
                  <span className="text-xs text-muted-foreground">{t("b11.prompts.tryN", { n: tries.length - i })}</span>
                  <RunView run={r} keys={studio.checks} />
                </Surface>
              </li>
            ))}
          </ol>
        </section>
      )}
    </div>
  );
}

/** The teacher's view of what pupils in the class tried (newest first). */
export function PupilPromptRuns({ classId, names }: { classId: string; names: Map<string, string> }) {
  const t = useT();
  const [runs, setRuns] = useState<Run[] | null>(null);
  const [keys, setKeys] = useState<Studio["checks"]>([]);
  const locale = useLocale();
  useEffect(() => {
    promptStudioApi.pupilRuns(classId).then(setRuns, () => setRuns(null));
    promptStudioApi.studio(classId, locale).then((s) => setKeys(s.checks), () => {});
  }, [classId, locale]);
  if (!runs) return null;
  return (
    <section aria-labelledby="pupil-prompts" className="flex flex-col gap-3">
      <h2 id="pupil-prompts" className="text-2xl font-semibold text-heading">{t("b11.prompts.pupilsTitle")}</h2>
      <p className="text-sm text-muted-foreground">{t("b11.prompts.pupilsNote")}</p>
      {runs.length === 0 ? <p className="text-muted-foreground">{t("b11.prompts.none")}</p> : (
        <ul className="flex flex-col gap-3">
          {runs.map((r) => (
            <li key={r.id}>
              <Surface className="flex flex-col gap-2 rounded-2xl p-4">
                <span className="text-sm font-semibold text-heading">{(r.pupil_id && names.get(r.pupil_id)) || t("b2.ink.aPupil")}</span>
                <RunView run={r} keys={keys} />
              </Surface>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
