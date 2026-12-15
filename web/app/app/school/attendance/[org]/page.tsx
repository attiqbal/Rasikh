"use client";

// Absence notices (Rasikh 2031 B1, Law 25 of 2001), for school leaders: guardian notices the app
// could not send (no linked parent) and ministry notices that are due. The school sends the
// ministry notice itself and records it here with its reference.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, Field, useTabTitle } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";
import { attendanceApi, b1Code, type Notice } from "@/lib/timetable";

export default function NoticesPage({ params }: { params: Promise<{ org: string }> }) {
  const { org } = use(params);
  const t = useT();
  const [all, setAll] = useState(false);
  const [rows, setRows] = useState<Notice[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useTabTitle(t("b1.notices.title"));
  const load = useCallback(async () => {
    try { setRows(await attendanceApi.notices(org, all)); }
    catch (e) { const c = b1Code(e); setError(c ? t(`b1.err.${c}`) : t("school.loadFailed")); }
  }, [org, all, t]);
  useEffect(() => { void load(); }, [load]);

  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/school/timetable/${org}`} className="w-fit text-sm underline">{t("b1.import.back")}</Link>
      <h1 className="font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em]">{t("b1.notices.title")}</h1>
      <p className="text-muted-foreground">{t("b1.notices.intro")}</p>
      <ErrorNote message={error} />
      <label className="inline-flex min-h-11 items-center gap-2">
        <input type="checkbox" checked={all} onChange={(e) => setAll(e.target.checked)} />
        {t("b1.notices.showAll")}
      </label>
      {rows && rows.length === 0 && <p>{t("b1.notices.none")}</p>}
      {rows && rows.map((n) => <NoticeCard key={n.id} n={n} onDone={load} onError={setError} />)}
    </div>
  );
}

function NoticeCard({ n, onDone, onError }: { n: Notice; onDone: () => Promise<void>; onError: (m: string | null) => void }) {
  const t = useT();
  const [ref, setRef] = useState("");
  const channel = n.kind === "ministry" ? "ministry_system" : "letter";
  return (
    <Surface className="p-6">
      <h2 className="font-semibold text-heading">{n.display_name}</h2>
      <p>{t(`b1.notices.kind.${n.kind}`)} · {t("b1.notices.run", { from: n.absence_from, days: n.days })}</p>
      <p className="text-sm text-muted-foreground">{t(`b1.notices.status.${n.status}`)}{n.reference ? ` · ${n.reference}` : ""}</p>
      {n.status === "due" && (
        <form className="mt-3 flex flex-wrap items-end gap-3" onSubmit={async (e) => {
          e.preventDefault();
          onError(null);
          try { await attendanceApi.recordSent(n.id, channel, ref); await onDone(); }
          catch (err) { const c = b1Code(err); onError(c ? t(`b1.err.${c}`) : t("school.saveFailed")); }
        }}>
          <Field label={t("b1.notices.reference")} value={ref} onChange={(e) => setRef(e.target.value)} dir="ltr" />
          <Btn type="submit">{t(n.kind === "ministry" ? "b1.notices.recordMinistry" : "b1.notices.recordLetter")}</Btn>
        </form>
      )}
    </Surface>
  );
}
