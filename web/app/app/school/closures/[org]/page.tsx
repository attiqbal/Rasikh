"use client";

// Closure mode for school leaders (Rasikh 2031, B8): one switch turns the timetable into a remote
// one, tells every family and opens remote lessons. Ending it cancels what is left. Built from the B12 components.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, Field, useTabTitle } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note, day } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { continuityApi, span, type Closure, type Reason } from "@/lib/continuity";

const REASONS: Reason[] = ["weather", "health", "security", "building", "other"];

export default function Closures({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const locale = useLocale();
  useTabTitle(t("b8.closures.title"));
  const [rows, setRows] = useState<Closure[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [[start, end], setDates] = useState(() => span(2));
  const [reason, setReason] = useState<Reason>("weather");
  const [busy, setBusy] = useState(false);
  const [raised, setRaised] = useState<number | null>(null);

  const fail = useCallback((e: unknown) => {
    setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound")
      : e instanceof ApiError && e.status === 422 ? String(e.message) : t("rasikh.saveFailed"));
  }, [t]);
  const load = useCallback(() => {
    continuityApi.closures(org).then(setRows, fail);
  }, [org, fail]);
  useEffect(load, [load]);

  async function declare() {
    setBusy(true);
    setError(null);
    try {
      await continuityApi.declare(org, { starts_on: start, ends_on: end, reason, class_ids: [] });
      load();
    } catch (e) { fail(e); } finally { setBusy(false); }
  }
  async function finish(id: string) {
    setBusy(true);
    try { await continuityApi.end(id); load(); } catch (e) { fail(e); } finally { setBusy(false); }
  }

  async function check(id: string) {
    setBusy(true);
    setRaised(null);
    try { setRaised((await continuityApi.raiseFlags(id)).raised); } catch (e) { fail(e); } finally { setBusy(false); }
  }

  const active = rows?.find((c) => c.status === "active");
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="w-fit text-sm underline">{t("school.backToSchool")}</Link>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("b8.closures.title")}</h1>
      <Note>{t("b8.closures.intro")}</Note>
      <ErrorNote message={error} />
      {active ? (
        <Surface glow className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b8.closures.active")}</h2>
          <p>{t("b8.closures.range", { from: day(active.starts_on, locale), to: day(active.ends_on, locale) })} · {t(`b8.reason.${active.reason}`)}</p>
          <p className="text-sm text-muted-foreground">{t("b8.closures.familiesTold", { n: active.families_notified })}</p>
          <div className="mt-3 flex flex-wrap gap-3">
            <Btn tone="danger" disabled={busy} onClick={() => finish(active.id)}>{t("b8.closures.reopen")}</Btn>
            <Btn tone="outline" disabled={busy} onClick={() => check(active.id)}>{t("b8.closures.checkReach")}</Btn>
          </div>
          <p className="mt-2 text-sm text-muted-foreground">{t("b8.closures.checkReachHint")}</p>
          {raised !== null && <p role="status" className="mt-2">{raised === 0 ? t("b8.closures.raisedNone") : t("b8.closures.raised", { n: raised })}</p>}
        </Surface>
      ) : (
        <Surface className="p-5">
          <h2 className="mb-3 text-xl font-semibold text-heading">{t("b8.closures.declare")}</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field type="date" label={t("b8.closures.from")} value={start} onChange={(e) => setDates([e.target.value, end])} />
            <Field type="date" label={t("b8.closures.to")} value={end} onChange={(e) => setDates([start, e.target.value])} />
          </div>
          <label className="mt-3 block">
            <span className="mb-1.5 block text-sm font-medium text-heading">{t("b8.closures.reason")}</span>
            <select className="min-h-12 w-full rounded-sm border border-border bg-background px-3" value={reason} onChange={(e) => setReason(e.target.value as Reason)}>
              {REASONS.map((r) => <option key={r} value={r}>{t(`b8.reason.${r}`)}</option>)}
            </select>
          </label>
          <p className="mt-3 text-sm text-muted-foreground">{t("b8.closures.whatHappens")}</p>
          <Btn className="mt-3" disabled={busy || !start || !end} onClick={declare}>{t("b8.closures.switchOn")}</Btn>
        </Surface>
      )}
      {rows && rows.filter((c) => c.status !== "active").length > 0 && (
        <Surface className="p-5">
          <h2 className="mb-2 text-xl font-semibold text-heading">{t("b8.closures.past")}</h2>
          <ul className="flex flex-col gap-1">
            {rows.filter((c) => c.status !== "active").map((c) => (
              <li key={c.id}>{t("b8.closures.range", { from: day(c.starts_on, locale), to: day(c.ends_on, locale) })} · {t(`b8.reason.${c.reason}`)}</li>
            ))}
          </ul>
        </Surface>
      )}
    </div>
  );
}
