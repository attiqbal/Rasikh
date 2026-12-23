"use client";

// A class's badges (Rasikh 2031, B10). The teacher awards a badge for work they checked; practice
// never earns one. A leader can withdraw a badge given by mistake, with the reason.

import Link from "next/link";
import { use, useState, type FormEvent } from "react";
import { Card, ErrorNote, Field } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, Select } from "@/components/ui/page";
import { SwitchedOff, useBadgeDate, useBadgeName } from "@/components/badges";
import { useT } from "@/components/i18n-provider";
import { b10Api, SOURCES, type ClassBadge } from "@/lib/b10";
import { useLoad } from "@/lib/use-load";

export default function ClassBadgesPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const name = useBadgeName();
  const { data, error, act } = useLoad(async () => {
    const c = await b10Api.classBadges(id);
    return { ...c, ...(await b10Api.achievements(c.organisation_id)) };
  }, [id]);
  const [badge, setBadge] = useState("");
  const [source, setSource] = useState<string>(SOURCES[0]);
  const [pupils, setPupils] = useState<string[]>([]);
  const [done, setDone] = useState(false);
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const has = (p: (typeof data.pupils)[number]) => p.badges.some((b) => b.achievement_id === badge);
  async function award(e: FormEvent) {
    e.preventDefault();
    setDone(false);
    if (await act(async () => { for (const p of pupils) await b10Api.award(badge, p, source); })) { setPupils([]); setDone(true); }
  }
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("badges.classTitle", { name: data.name })} intro={t("badges.intro")} />
      <ErrorNote message={error} />
      {!data.enabled ? <SwitchedOff org={data.organisation_id} /> : data.achievements.length === 0 ? (
        <Card><p>{t("badges.leaderFirst")} {data.can_withdraw && <Link href={`/app/school/badges/${data.organisation_id}`} className="underline">{t("badges.add")}</Link>}</p></Card>
      ) : (
        <Card>
          <form onSubmit={award} className="flex flex-col gap-4">
            <h2 className="text-xl font-semibold text-heading">{t("badges.award")}</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <Select label={t("badges.which")} required value={badge} onChange={(e) => { setBadge(e.target.value); setPupils([]); }}>
                <option value="">{t("b1.overview.choose")}</option>
                {data.achievements.map((a) => <option key={a.id} value={a.id}>{name(a)}</option>)}
              </Select>
              <Select label={t("badges.how")} hint={t("badges.howHint")} value={source} onChange={(e) => setSource(e.target.value)}>
                {SOURCES.map((s) => <option key={s} value={s}>{t(`badges.source.${s}`)}</option>)}
              </Select>
            </div>
            {badge && (
              <fieldset>
                <legend className="mb-1 text-sm font-medium text-heading">{t("badges.who")}</legend>
                <ul className="grid sm:grid-cols-2">
                  {data.pupils.map((p) => (
                    <li key={p.pupil_id}><label className="flex min-h-11 items-center gap-3">
                      <input type="checkbox" className="size-5 accent-[var(--primary)]" disabled={has(p)} checked={has(p) || pupils.includes(p.pupil_id)}
                        onChange={(e) => setPupils(e.target.checked ? [...pupils, p.pupil_id] : pupils.filter((x) => x !== p.pupil_id))} />
                      <span>{p.name}{has(p) && <span className="text-sm text-muted-foreground"> · {t("badges.has")}</span>}</span>
                    </label></li>
                  ))}
                </ul>
              </fieldset>
            )}
            <Btn type="submit" className="self-start" disabled={!badge || pupils.length === 0}>{t("badges.awardButton")}</Btn>
            {done && <p role="status">{t("badges.awarded")}</p>}
          </form>
        </Card>
      )}
      <Card>
        <h2 className="mb-2 text-xl font-semibold text-heading">{t("badges.given")}</h2>
        {data.pupils.every((p) => p.badges.length === 0) && <p className="text-muted-foreground">{t("badges.noneGiven")}</p>}
        <ul className="flex flex-col gap-3">
          {data.pupils.filter((p) => p.badges.length > 0).map((p) => (
            <li key={p.pupil_id}>
              <p className="font-semibold text-heading">{p.name}</p>
              <ul>{p.badges.map((b) => <Given key={b.id} b={b} can={data.can_withdraw} onWithdraw={(why) => act(() => b10Api.withdraw(b.id, why))} />)}</ul>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}

function Given({ b, can, onWithdraw }: { b: ClassBadge; can: boolean; onWithdraw: (why: string) => Promise<boolean> }) {
  const t = useT();
  const name = useBadgeName();
  const date = useBadgeDate();
  const [open, setOpen] = useState(false);
  const [why, setWhy] = useState("");
  return (
    <li className="flex flex-wrap items-center gap-x-3">
      <span>{name(b)} <span className="text-sm text-muted-foreground">{t("b10.passport.checkedBy", { how: t(`b10.passport.source.${b.evidence_source}`), date: date(b.awarded_at) })}</span></span>
      {can && !open && <button type="button" className="min-h-11 text-sm underline" onClick={() => setOpen(true)}>{t("badges.withdraw")}</button>}
      {open && (
        <form className="flex basis-full flex-wrap items-end gap-3 py-2" onSubmit={(e) => { e.preventDefault(); void onWithdraw(why); }}>
          <div className="min-w-60 flex-1"><Field label={t("badges.why")} required maxLength={200} value={why} onChange={(e) => setWhy(e.target.value)} /></div>
          <Btn type="submit" tone="danger">{t("badges.withdraw")}</Btn>
          <Btn tone="quiet" onClick={() => setOpen(false)}>{t("b7.results.cancel")}</Btn>
        </form>
      )}
    </li>
  );
}
