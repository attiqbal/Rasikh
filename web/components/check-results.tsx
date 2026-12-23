"use client";

// The results of one supervised check (Rasikh B7): put a slip right within 14 days, or withdraw a
// check that should not count. The old judgement is kept by the server, stamped as replaced.

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ErrorNote } from "@/components/ui";
import { Btn, Segmented } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { StandardName, day } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { b3Api } from "@/lib/assignments";
import { evidenceApi, type CheckResult, type CheckView, type Outcome } from "@/lib/evidence";
import { camel, type Labels } from "@/lib/rasikh";

const OUTCOMES: Outcome[] = ["secure", "developing", "not_yet", "absent"];
const input = "min-h-11 w-full rounded-sm border border-border bg-background px-3";

export function CheckResults({ checkId, names, onChanged }: { checkId: string; names: Map<string, string>; onChanged: () => Promise<void> | void }) {
  const t = useT();
  const locale = useLocale();
  const [check, setCheck] = useState<CheckView | null>(null);
  const [labels, setLabels] = useState<Labels>({});
  const [editing, setEditing] = useState<string | null>(null);
  const [voiding, setVoiding] = useState(false);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");

  const load = useCallback(async () => {
    try {
      const c = await evidenceApi.check(checkId);
      setCheck(c);
      setLabels(await b3Api.labels(c.standard_ids));
    } catch { setError(t("rasikh.loadFailed")); }
  }, [checkId, t]);
  useEffect(() => { void load(); }, [load]);

  if (!check) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const open = new Date(check.correct_until) > new Date();

  async function withdraw(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try { await evidenceApi.voidCheck(checkId, reason.trim()); await onChanged(); }
    catch (err) { setError(err instanceof ApiError ? err.message : t("rasikh.saveFailed")); }
  }

  const rows = [...check.results].sort((a, b) => (names.get(a.pupil_id) ?? "").localeCompare(names.get(b.pupil_id) ?? ""));
  return (
    <div className="flex flex-col gap-3 rounded-[var(--radius-lg)] border border-hairline p-4">
      <ErrorNote message={error} />
      {status && <p role="status">{status}</p>}
      <p className="text-muted-foreground">{open ? t("b7.results.correctUntil", { date: day(check.correct_until, locale) }) : t("b7.results.tooLate")}</p>
      <ul className="flex flex-col gap-3">
        {rows.map((r) => (
          <li key={r.id} className="flex flex-col gap-1 border-t border-hairline pt-2 first:border-t-0">
            <span><span className="font-semibold text-heading">{names.get(r.pupil_id) ?? t("b7.follow.leftClass")}</span>: {t(`b7.outcome.${camel(r.outcome)}`)}{r.supersedes_id && <span className="text-muted-foreground"> · {t("b7.results.corrected")}</span>}</span>
            <span className="text-muted-foreground"><StandardName labels={labels} id={r.standard_id} /></span>
            {r.next_step && <span>{t("b7.results.nextStep", { step: r.next_step })}</span>}
            {open && editing !== r.id && <button type="button" className="min-h-11 w-fit underline" onClick={() => { setEditing(r.id); setStatus(""); }}>{t("b7.results.correct")}</button>}
            {editing === r.id && (
              <Correct result={r} onCancel={() => setEditing(null)} onSaved={async () => { setEditing(null); setStatus(t("b7.results.saved")); await load(); await onChanged(); }} />
            )}
          </li>
        ))}
      </ul>
      {!voiding ? <button type="button" className="min-h-11 w-fit underline" onClick={() => setVoiding(true)}>{t("b7.results.withdraw")}</button> : (
        <form onSubmit={withdraw} className="flex flex-col gap-3">
          <p>{t("b7.results.withdrawExplained")}</p>
          <label className="flex flex-col gap-1">
            <span className="font-medium text-heading">{t("b7.results.withdrawReason")}</span>
            <input value={reason} onChange={(e) => setReason(e.target.value)} required maxLength={200} className={input} />
          </label>
          <span className="flex flex-wrap gap-2">
            <Btn type="submit" tone="danger" disabled={!reason.trim()}>{t("b7.results.withdrawConfirm")}</Btn>
            <Btn tone="quiet" onClick={() => setVoiding(false)}>{t("b7.results.cancel")}</Btn>
          </span>
        </form>
      )}
    </div>
  );
}

function Correct({ result, onCancel, onSaved }: { result: CheckResult; onCancel: () => void; onSaved: () => Promise<void> }) {
  const t = useT();
  const [outcome, setOutcome] = useState<Outcome>(result.outcome);
  const [step, setStep] = useState(result.next_step ?? "");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function save(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const absent = outcome === "absent";
    try {
      await evidenceApi.correct(result.id, { outcome, next_step: absent ? null : step.trim() || null, note: result.note, explained: absent ? null : result.explained });
      await onSaved();
    } catch (err) { setError(err instanceof ApiError ? err.message : t("rasikh.saveFailed")); setBusy(false); }
  }
  return (
    <form onSubmit={save} className="flex flex-col gap-3 py-2">
      <Segmented label={t("b7.results.newJudgement")} value={outcome} onChange={setOutcome} options={OUTCOMES.map((o) => ({ value: o, label: t(`b7.outcome.${camel(o)}`) }))} />
      {outcome !== "absent" && (
        <label className="flex flex-col gap-1">
          <span className="font-medium text-heading">{t("b7.record.nextStep")}</span>
          <input value={step} onChange={(e) => setStep(e.target.value)} maxLength={280} className={input} />
        </label>
      )}
      <ErrorNote message={error} />
      <span className="flex flex-wrap gap-2">
        <Btn type="submit" disabled={busy}>{t("b7.results.save")}</Btn>
        <Btn tone="quiet" onClick={onCancel}>{t("b7.results.cancel")}</Btn>
      </span>
    </form>
  );
}
