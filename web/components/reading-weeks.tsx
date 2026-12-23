"use client";

// Reading weeks (P5): when one-minute readings in KG to grade 3 count as a check, not practice.
// A school sets its own; an authority sets one for its schools and may lock it.

import { useState } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { Select, Tick, useWhen } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { newKey } from "@/lib/api";
import { fluencyApi } from "@/lib/fluency";
import { qatarTime } from "@/lib/qatar-time";
import type { Place } from "@/lib/questions";
import { useLoad } from "@/lib/use-load";

export function ReadingWeeks({ place }: { place: Place }) {
  const t = useT();
  const when = useWhen();
  const { data, error, act } = useLoad(() => fluencyApi.weeks(place), [place.level, place.scope]);
  const [f, setF] = useState({ grade: "1", from: "", to: "", locked: place.level !== "school" });
  const [key, setKey] = useState(() => newKey("week"));
  const [busy, setBusy] = useState(false);
  async function add() {
    setBusy(true);
    const ok = await act(() => fluencyApi.addWeek(place, {
      grade: Number(f.grade), opens_at: qatarTime(f.from, "06:00").toISOString(), closes_at: qatarTime(f.to, "15:00").toISOString(), supervised: true, locked: f.locked,
    }, key));
    if (ok) { setF({ ...f, from: "", to: "" }); setKey(newKey("week")); }
    setBusy(false);
  }
  return (
    <section aria-labelledby="reading-weeks" className="flex flex-col gap-3">
      <h2 id="reading-weeks" className="text-xl font-semibold text-heading">{t("reading.weeks")}</h2>
      <p className="text-muted-foreground">{t("reading.weeksIntro")}</p>
      <ErrorNote message={error} />
      {data?.map((w) => (
        <Card key={w.id}>
          <h3 className="font-semibold text-heading">{w.grade === 0 ? t("school.kg") : t("school.gradeShort", { grade: w.grade })}</h3>
          <p>{t("rasikh.teacher.windowDates", { from: when(w.opens_at), to: when(w.closes_at) })}{w.locked && ` · ${t("questions.locked")}`}</p>
          {new Date(w.opens_at) > new Date() && <Btn tone="danger" className="mt-3" onClick={() => void act(() => fluencyApi.dropWeek(w.id))}>{t("reading.dropWeek")}</Btn>}
        </Card>
      ))}
      <Card>
        <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); void add(); }}>
          <div className="grid gap-4 sm:grid-cols-3">
            <Select label={t("school.grade")} value={f.grade} onChange={(e) => setF({ ...f, grade: e.target.value })}>
              {[0, 1, 2, 3].map((g) => <option key={g} value={g}>{g === 0 ? t("school.kg") : g}</option>)}
            </Select>
            <Field label={t("reading.firstDay")} type="date" required value={f.from} onChange={(e) => setF({ ...f, from: e.target.value })} />
            <Field label={t("reading.lastDay")} type="date" required value={f.to} onChange={(e) => setF({ ...f, to: e.target.value })} />
          </div>
          {place.level !== "school" && <Tick label={t("reading.lock")} checked={f.locked} onChange={(locked) => setF({ ...f, locked })} />}
          <Btn type="submit" className="self-start" disabled={busy || !f.from || !f.to || f.to < f.from}>{t("reading.addWeek")}</Btn>
        </form>
      </Card>
    </section>
  );
}
