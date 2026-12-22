"use client";

// Who may need help (Rasikh 2031 B9): this week's explained early-warning flags for a class and
// the live class pulse. For the class's staff only; pupils and parents never see this. A flag
// lists plain reasons from learning signals (missed work, falling check-ins) and waits for a
// member of staff to say what they did. Flags are listed in roster order, never ranked.

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { Btn, LiveStatus } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { day, when } from "@/components/rasikh";
import { camelKey } from "@/lib/ai";
import { ApiError } from "@/lib/api";
import { useLiveRefresh } from "@/lib/live-refresh";
import {
  ewApi, FOLLOW_UPS, inRosterOrder, reasonText,
  type EwStatus, type Flag, type FollowUpAction, type Pulse, type PulseSource,
} from "@/lib/early-warning";

export function EarlyWarning({ classId, roster, names }: { classId: string; roster: string[]; names: Map<string, string> }) {
  const t = useT();
  const locale = useLocale();
  const [st, setSt] = useState<EwStatus | null>(null);
  const [flags, setFlags] = useState<Flag[] | null>(null);
  const [closed, setClosed] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const load = useCallback(() => {
    ewApi.status(classId).then(setSt, () => setError(t("rasikh.loadFailed")));
    ewApi.flags(classId, closed).then(setFlags, () => setError(t("rasikh.loadFailed")));
  }, [classId, closed, t]);
  useEffect(load, [load]);

  async function run() {
    setError(null);
    try { const out = await ewApi.run(classId); setFlags(out); setStatus(t("b9.ew.ran", { n: out.filter((f) => f.status === "open").length })); }
    catch (e) { setError(e instanceof ApiError && e.status === 422 ? t("b9.ew.off") : t("rasikh.saveFailed")); }
  }
  async function followUp(flag: string, action: FollowUpAction, note: string) {
    setError(null);
    try { await ewApi.followUp(flag, action, note); setStatus(t("b9.ew.recorded")); load(); }
    catch { setError(t("rasikh.saveFailed")); }
  }

  const name = (p: string) => names.get(p) ?? t("b9.ew.aPupil");
  return (
    <section aria-labelledby="ew" className="flex flex-col gap-3">
      <h2 id="ew" className="text-2xl font-semibold text-heading">{t("b9.ew.title")}</h2>
      <p className="text-sm text-muted-foreground">{t("b9.ew.intro")}</p>
      <ErrorNote message={error} />
      <LiveStatus>{status}</LiveStatus>
      {st && !st.enabled ? <Card><p>{t("b9.ew.off")}</p></Card> : (
        <>
          <div className="flex flex-wrap items-center gap-3">
            <Btn onClick={() => void run()}>{t("b9.ew.run")}</Btn>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={closed} onChange={(e) => setClosed(e.target.checked)} className="size-5" />
              {t("b9.ew.showClosed")}
            </label>
          </div>
          {!flags ? <p className="text-muted-foreground">{t("common.loading")}</p>
            : flags.length === 0 ? <p className="text-muted-foreground">{t("b9.ew.none")}</p> : (
              <ul className="flex flex-col gap-3">
                {inRosterOrder(flags, roster).map((f) => (
                  <li key={f.id}>
                    <Card>
                      <div className="flex flex-wrap items-baseline justify-between gap-2">
                        <p className="font-semibold text-heading">{name(f.pupil_id)}</p>
                        <p className="text-sm text-muted-foreground">{t("b9.ew.week", { day: day(f.week_start, locale) })}</p>
                      </div>
                      <ul className="mt-2 list-disc ps-6 text-sm">
                        {f.reasons.map((r, i) => { const x = reasonText(r); return <li key={i}>{t(x.key, x.values)}</li>; })}
                      </ul>
                      {f.follow_ups.length > 0 && (
                        <ul className="mt-2 text-sm text-muted-foreground">
                          {f.follow_ups.map((u, i) => (
                            <li key={i}>{t(`b9.ew.action.${camelKey(u.action)}`)} · {when(u.at, locale)}{u.note ? ` · ${u.note}` : ""}</li>
                          ))}
                        </ul>
                      )}
                      {f.status === "open" && <FollowUpForm name={name(f.pupil_id)} onSave={(a, n) => followUp(f.id, a, n)} />}
                    </Card>
                  </li>
                ))}
              </ul>
            )}
          {st && <p className="text-xs text-muted-foreground">{t("b9.ew.method", { version: st.rules_version })}</p>}
        </>
      )}
    </section>
  );
}

function FollowUpForm({ name, onSave }: { name: string; onSave: (a: FollowUpAction, note: string) => Promise<void> }) {
  const t = useT();
  const [action, setAction] = useState<FollowUpAction | "">("");
  const [note, setNote] = useState("");
  async function submit(e: FormEvent) {
    e.preventDefault();
    if (action) await onSave(action, note);
  }
  return (
    <form onSubmit={submit} className="mt-3 flex flex-wrap items-end gap-3 border-t border-border pt-3">
      <label className="flex flex-col gap-1.5">
        <span className="text-sm font-medium text-heading">{t("b9.ew.whatDid", { name })}</span>
        <select required value={action} onChange={(e) => setAction(e.target.value as FollowUpAction)}
          className="min-h-11 w-full min-w-0 rounded-sm border border-border bg-surface-1 px-3">
          <option value="">{t("b1.overview.choose")}</option>
          {FOLLOW_UPS.map((a) => <option key={a} value={a}>{t(`b9.ew.action.${camelKey(a)}`)}</option>)}
        </select>
      </label>
      <label className="flex min-w-48 flex-1 flex-col gap-1.5">
        <span className="text-sm font-medium text-heading">{t("b9.ew.note")}</span>
        <input maxLength={300} value={note} onChange={(e) => setNote(e.target.value)}
          className="min-h-11 rounded-sm border border-border bg-background px-3" />
      </label>
      <Btn type="submit" disabled={!action}>{t("b9.ew.save")}</Btn>
      {action === "referred_welfare" && <p className="w-full text-xs text-muted-foreground">{t("b9.ew.welfareNote")}</p>}
    </form>
  );
}

// ---- class pulse ----------------------------------------------------------------------------

export function ClassPulse({ classId, names }: { classId: string; names: Map<string, string> }) {
  const t = useT();
  const locale = useLocale();
  const [sources, setSources] = useState<PulseSource[] | null>(null);
  const [source, setSource] = useState("");
  const [minutes, setMinutes] = useState(90);
  const [pulse, setPulse] = useState<Pulse | null>(null);
  useEffect(() => {
    ewApi.sources(classId).then((s) => { setSources(s); if (s[0]) setSource((x) => x || s[0].id); }, () => setSources([]));
  }, [classId]);
  const load = useCallback(() => {
    if (!source) return;
    ewApi.pulse(classId, source, minutes, locale === "en" ? "en" : "ar").then(setPulse, () => setPulse(null));
  }, [classId, source, minutes, locale]);
  useEffect(load, [load]);
  useLiveRefresh(load, 20_000);
  const name = (p: string) => names.get(p) ?? t("b9.ew.aPupil");

  return (
    <section aria-labelledby="pulse" className="flex flex-col gap-3">
      <h2 id="pulse" className="text-2xl font-semibold text-heading">{t("b9.pulse.title")}</h2>
      <p className="text-sm text-muted-foreground">{t("b9.pulse.intro")}</p>
      {!sources ? <p className="text-muted-foreground">{t("common.loading")}</p>
        : sources.length === 0 ? <p className="text-muted-foreground">{t("b9.pulse.noSources")}</p> : (
          <>
            <div className="flex flex-wrap items-end gap-4">
              <label className="flex min-w-0 max-w-full flex-col gap-1.5">
                <span className="text-sm font-medium text-heading">{t("b9.pulse.source")}</span>
                <select value={source} onChange={(e) => setSource(e.target.value)} className="min-h-11 w-full min-w-0 rounded-sm border border-border bg-surface-1 px-3">
                  {sources.map((s) => (
                    <option key={s.id} value={s.id}>
                      {t(`b9.pulse.kind.${camelKey(s.kind)}`)} · {t(`b7.subjects.${camelKey(s.subject)}`)} · {when(s.opens_at, locale)}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex min-w-0 max-w-full flex-col gap-1.5">
                <span className="text-sm font-medium text-heading">{t("b9.pulse.window")}</span>
                <select value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} className="min-h-11 w-full min-w-0 rounded-sm border border-border bg-surface-1 px-3">
                  {[30, 60, 90, 240].map((m) => <option key={m} value={m}>{t("b9.pulse.minutes", { n: m })}</option>)}
                </select>
              </label>
              <Btn tone="outline" onClick={load}>{t("b9.pulse.refresh")}</Btn>
            </div>
            {pulse && (pulse.questions.length === 0 ? <p className="text-muted-foreground">{t("b9.pulse.noAnswers")}</p> : (
              <>
                {pulse.reteach_count > 0 && <p className="font-medium">{t("b9.pulse.reteachCount", { n: pulse.reteach_count })}</p>}
                <ul className="flex flex-col gap-3">
                  {pulse.questions.map((q) => (
                    <li key={q.question_ref}>
                      <Card className={q.reteach ? "border-primary" : ""}>
                        <div className="flex flex-wrap items-baseline justify-between gap-2">
                          <p className="font-semibold text-heading">{t("b9.pulse.question", { n: q.order })}</p>
                          <p className="text-sm">{t("b9.pulse.counts", { wrong: q.wrong, answered: q.answered })}</p>
                        </div>
                        {q.reteach && <p className="mt-1 text-sm font-medium">{t("b9.pulse.reteach")}</p>}
                        {q.top_wrong && (
                          <p className="mt-2 text-sm">
                            {t("b9.pulse.commonWrong", { answer: q.top_wrong.answer, n: q.top_wrong.count })}
                            {q.top_wrong.label ? ` · ${q.top_wrong.label}` : ""}
                            <br />
                            <span className="text-muted-foreground">{t("b9.pulse.who", { names: q.top_wrong.pupil_ids.map(name).join(locale === "ar" ? "، " : ", ") })}</span>
                          </p>
                        )}
                      </Card>
                    </li>
                  ))}
                </ul>
              </>
            ))}
            <p className="text-xs text-muted-foreground">{t("b9.pulse.note")}</p>
          </>
        )}
    </section>
  );
}
