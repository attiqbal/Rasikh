"use client";

// An authority's own national or regional figures (Rasikh WS10). Schools send aggregates of
// locked, supervised checks; the ministry pools them for one period here. No pupil, class or
// teacher is in them, and small groups are hidden by the server.

import { useEffect, useState } from "react";
import Link from "next/link";
import { Button, Card, ErrorNote } from "@/components/ui";
import { Select } from "@/components/ui/page";
import { NationalView } from "@/components/national-view";
import { useT } from "@/components/i18n-provider";
import { ApiError, newKey } from "@/lib/api";
import { nationalReal, takeRelease } from "@/lib/national-api";
import { schoolYear, schoolsApi } from "@/lib/schools";

export default function National() {
  const t = useT();
  const [nation, setNation] = useState<string | null>(null);
  useEffect(() => {
    schoolsApi.me().then((me) => setNation(me.memberships.find((m) => m.role === "authority_admin" && m.scope_level === "nation")?.scope_id ?? null), () => {});
  }, []);
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/school" className="inline-flex min-h-11 w-fit items-center text-sm underline">{t("school.back")}</Link>
      <NationalView calls={nationalReal} title={t("nationalReal.title")} empty={t(nation ? "nationalReal.emptyNation" : "nationalReal.empty")}>
        {(reload) => nation && <Take nation={nation} onDone={reload} />}
      </NationalView>
    </div>
  );
}

function Take({ nation, onDone }: { nation: string; onDone: () => Promise<void> }) {
  const t = useT();
  const [period, setPeriod] = useState("1");
  const [key, setKey] = useState(() => newKey("release"));
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const year = schoolYear();
  async function take() {
    setBusy(true); setError(null); setDone(false);
    try {
      await takeRelease({ nation_id: nation, subject: "arabic", school_year: Number(year.slice(0, 4)), period_seq: Number(period), client_key: key });
      setKey(newKey("release"));
      setDone(true);
      await onDone();
    } catch (e) {
      setError(e instanceof ApiError && e.status === 409 ? t("nationalReal.noSnapshots") : t("national.loadFailed"));
    } finally { setBusy(false); }
  }
  return (
    <Card>
      <h2 className="mb-1 text-xl font-semibold text-heading">{t("nationalReal.takeTitle")}</h2>
      <p className="mb-4 max-w-2xl text-sm text-muted-foreground">{t("nationalReal.takeIntro", { year })}</p>
      <div className="flex flex-wrap items-end gap-3">
        <Select label={t("national.period")} value={period} onChange={(e) => setPeriod(e.target.value)}>
          {[1, 2, 3, 4, 5, 6].map((n) => <option key={n} value={n}>{t("nationalReal.periodN", { n })}</option>)}
        </Select>
        <Button onClick={take} disabled={busy}>{t("nationalReal.take")}</Button>
      </div>
      <p role="status" className="mt-3">{done ? t("nationalReal.taken") : ""}</p>
      <ErrorNote message={error} />
    </Card>
  );
}
