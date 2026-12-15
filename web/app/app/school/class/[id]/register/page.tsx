"use client";

// Taking the register (Rasikh 2031 B1), only where the school switched attendance on. Saving the
// day may send the guardian notice the law asks for (Law 25 of 2001); the page says when it did.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";
import { attendanceApi, b1Code, type AttendanceStatus, type Register } from "@/lib/timetable";

function today(): string {
  return new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Qatar" });
}

export default function RegisterPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [day, setDay] = useState(today());
  const [reg, setReg] = useState<Register | null>(null);
  const [marks, setMarks] = useState<Record<string, { status: AttendanceStatus; reason: string | null }>>({});
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);
  useTabTitle(t("b1.register.title"));

  const load = useCallback(async () => {
    setError(null);
    try {
      const r = await attendanceApi.register(id, day);
      setReg(r);
      setMarks(Object.fromEntries(r.pupils.map((p) => [p.pupil_id, { status: p.status ?? "present", reason: p.reason }])));
    } catch (e) {
      const code = b1Code(e);
      setReg(null);
      setError(code ? t(`b1.err.${code}`) : t("school.loadFailed"));
    }
  }, [id, day, t]);
  useEffect(() => { void load(); }, [load]);

  async function save() {
    setError(null);
    setSaved(null);
    try {
      const out = await attendanceApi.take(id, day, Object.entries(marks).map(([pupil_id, m]) => ({
        pupil_id, status: m.status, reason: m.status === "present" ? null : m.reason,
      })));
      setReg(out);
      const sent = out.notices.filter((n) => n.kind === "guardian" && n.status === "sent").length;
      const due = out.notices.filter((n) => n.status === "due").length;
      setSaved([t("b1.register.saved"), sent ? t("b1.register.guardiansTold", { count: sent }) : "", due ? t("b1.register.noticesDue", { count: due }) : ""].filter(Boolean).join(" "));
    } catch (e) {
      const code = b1Code(e);
      setError(code ? t(`b1.err.${code}`) : t("school.saveFailed"));
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/school/class/${id}`} className="w-fit text-sm underline">{t("b1.register.back")}</Link>
      <h1 className="font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em]">{t("b1.register.title")}</h1>
      <label className="block w-fit">
        <span className="mb-1.5 block text-sm font-medium text-heading">{t("b1.register.day")}</span>
        <input type="date" value={day} max={today()} onChange={(e) => setDay(e.target.value)}
          className="min-h-12 rounded-sm border border-border bg-background px-3" />
      </label>
      <ErrorNote message={error} />
      {saved && <p role="status" className="text-heading">{saved}</p>}
      {reg && (
        <Surface className="p-6">
          <p className="mb-3 text-sm text-muted-foreground">{t("b1.register.hint")}</p>
          <ul className="flex flex-col divide-y divide-border">
            {reg.pupils.map((p) => {
              const m = marks[p.pupil_id] ?? { status: "present", reason: null };
              return (
                <li key={p.pupil_id} className="flex flex-wrap items-center justify-between gap-3 py-2">
                  <span className="font-medium text-heading">{p.display_name}</span>
                  <fieldset className="flex flex-wrap items-center gap-2">
                    <legend className="sr-only">{t("b1.register.statusFor", { name: p.display_name })}</legend>
                    {reg.statuses.map((s) => (
                      <label key={s} className={`inline-flex min-h-11 cursor-pointer items-center rounded-full border px-3 text-sm focus-within:ring-2 focus-within:ring-primary ${m.status === s ? "border-primary bg-primary text-primary-foreground" : "border-border"}`}>
                        <input type="radio" className="sr-only" name={`s-${p.pupil_id}`} value={s} checked={m.status === s}
                          onChange={() => setMarks({ ...marks, [p.pupil_id]: { status: s, reason: s === "present" ? null : m.reason } })} />
                        {t(`b1.register.status.${s}`)}
                      </label>
                    ))}
                    {m.status !== "present" && (
                      <select aria-label={t("b1.register.reasonFor", { name: p.display_name })} value={m.reason ?? ""}
                        onChange={(e) => setMarks({ ...marks, [p.pupil_id]: { ...m, reason: e.target.value || null } })}
                        className="min-h-11 rounded-sm border border-border bg-background px-2 text-sm">
                        <option value="">{t("b1.register.noReason")}</option>
                        {reg.reasons.map((r) => <option key={r} value={r}>{t(`b1.register.reason.${r}`)}</option>)}
                      </select>
                    )}
                  </fieldset>
                </li>
              );
            })}
          </ul>
          <Btn className="mt-4" onClick={save}>{t("b1.register.save")}</Btn>
        </Surface>
      )}
    </div>
  );
}
