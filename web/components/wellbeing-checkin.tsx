"use client";
// The wellbeing check-in: the pupil's three questions, the parent's yes or no, and the list the
// class teacher and the welfare team read. Nothing is scored, ranked or averaged, and a pupil can
// skip any question or all of it.

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Smile } from "lucide-react";
import { ErrorNote } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { Tick, useWhen } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { TileItem } from "@/components/link-tiles";
import { Note } from "@/components/rasikh";
import { ApiError, newKey } from "@/lib/api";
import { checkinApi, type Answers, type Choice, type Entry, type Mine, type Question, type View } from "@/lib/checkin";

const STEPS = [1, 2, 3] as const;

/** On the pupil's home when a check-in is due. Hidden otherwise: no reminder, no nagging. */
export function CheckInCard() {
  const t = useT();
  const [mine, setMine] = useState<Mine | null>(null);
  const [answers, setAnswers] = useState<Answers>({});
  const [talk, setTalk] = useState(false);
  const [state, setState] = useState<"ask" | "busy" | "thanks" | "told" | "nobody" | "hidden" | "failed">("ask");
  const key = useMemo(() => newKey("checkin"), []);
  useEffect(() => { checkinApi.mine().then(setMine, () => setMine(null)); }, []);
  if (!mine?.due || state === "hidden") return null;
  const help = <Link href="/app/pupil/help" className="inline-flex min-h-11 w-fit items-center font-semibold underline">{t("checkin.helpNow")}</Link>;
  if (state === "thanks" || state === "told" || state === "nobody") {
    return (
      <Surface className="flex flex-col gap-2 p-6">
        <p role={state === "nobody" ? "alert" : "status"} className="text-lg text-heading">{t(`checkin.${state}`)}</p>
        {help}
      </Surface>
    );
  }
  const empty = !talk && !mine.questions.some((q) => answers[q]);
  async function send() {
    setState("busy");
    try {
      const r = await checkinApi.answer(answers, talk, key);
      setState(!r.wants_talk ? "thanks" : r.told ? "told" : "nobody");
    } catch (e) {
      setState(e instanceof ApiError && e.code === "already" ? "thanks" : "failed");
    }
  }
  return (
    <Surface className="flex flex-col gap-5 p-6">
      <div>
        <h2 className="text-xl font-semibold text-heading">{t("checkin.title")}</h2>
        <p className="mt-1">{t("checkin.intro")}</p>
        <p className="mt-1 text-sm text-muted-foreground">{t(mine.teachers_see ? "checkin.whoSees" : "checkin.whoSeesTeam")} {t("checkin.kept", { weeks: mine.keep_weeks })}</p>
      </div>
      {mine.questions.map((q) => (
        <fieldset key={q}>
          <legend className="mb-2 font-semibold text-heading">{t(`checkin.${q}.ask`)}</legend>
          <div className="flex flex-wrap gap-2">
            {STEPS.map((n) => (
              <button
                key={n} type="button" aria-pressed={answers[q] === n}
                onClick={() => setAnswers({ ...answers, [q]: answers[q] === n ? null : n })}
                className={`inline-flex min-h-11 items-center rounded-full border px-5 ${answers[q] === n ? "border-primary bg-primary font-semibold text-primary-foreground" : "border-border text-heading"}`}
              >
                {t(`checkin.${q}.a${n}`)}
              </button>
            ))}
          </div>
        </fieldset>
      ))}
      <Tick label={t("checkin.talk")} checked={talk} onChange={setTalk} />
      <ErrorNote message={state === "failed" ? t("screens.saveFailed") : null} />
      <div className="flex flex-wrap items-center gap-3">
        <Btn onClick={() => void send()} disabled={empty || state === "busy"}>{t("checkin.send")}</Btn>
        <Btn tone="quiet" onClick={() => setState("hidden")}>{t("checkin.notNow")}</Btn>
        {help}
      </div>
    </Surface>
  );
}

/** On the child's page, only where the school runs the check-in for the child's grade. */
export function CheckInChoice({ pupil }: { pupil: string }) {
  const t = useT();
  const [c, setC] = useState<Choice | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => { checkinApi.choice(pupil).then(setC, () => setC(null)); }, [pupil]);
  if (!c || !(c.asked || c.granted)) return null;
  const choose = (yes: boolean) => { setFailed(false); checkinApi.choose(pupil, yes).then(setC, () => setFailed(true)); };
  return (
    <Surface className="flex flex-col gap-3 p-6">
      <h2 className="text-xl font-semibold text-heading">{t("checkin.parent.title")}</h2>
      <p>{t("checkin.parent.intro")}</p>
      <p className="text-sm text-muted-foreground">{t("checkin.parent.privacy", { weeks: c.keep_weeks })}</p>
      <p role="status" className="font-semibold text-heading">
        {t(c.granted ? "checkin.parent.isYes" : c.answered ? "checkin.parent.isNo" : c.needs_yes ? "checkin.parent.notYet" : "checkin.parent.unlessNo")}
      </p>
      <div className="flex flex-wrap gap-3">
        {!c.granted && <Btn onClick={() => choose(true)}>{t("checkin.parent.yes")}</Btn>}
        {(c.granted || !c.answered) && <Btn tone="quiet" onClick={() => choose(false)}>{t(c.granted ? "checkin.parent.stop" : "checkin.parent.no")}</Btn>}
      </div>
      <ErrorNote message={failed ? t("screens.saveFailed") : null} />
    </Surface>
  );
}

/** The way in for staff who may read answers; nothing for anyone else. */
export function CheckInLink({ cls, org }: { cls?: string; org?: string }) {
  const t = useT();
  const [show, setShow] = useState(false);
  useEffect(() => { checkinApi.canRead(cls ? { class_id: cls } : { org_id: org ?? "" }).then(setShow, () => setShow(false)); }, [cls, org]);
  if (!show) return null;
  if (cls) return <TileItem tile={{ href: `/app/school/class/${cls}/wellbeing`, label: t("checkin.staff.title"), icon: Smile }} />;
  return <Link href={`/app/school/welfare/${org}/checkin`} className="inline-flex min-h-11 w-fit items-center font-semibold text-primary underline">{t("checkin.staff.title")}</Link>;
}

/** What a teacher or the welfare team reads, always in name order. */
export function CheckInList({ data, showClass, onFollowedUp }: { data: View; showClass: boolean; onFollowedUp: (id: string) => void }) {
  const t = useT();
  const [onlyLookIn, setOnly] = useState(false);
  const open = (e: Entry | undefined) => !!e && e.look_in.length > 0 && !e.followed_up_at;
  const rows = data.pupils.filter((p) => !onlyLookIn || p.checkins.some(open));
  return (
    <div className="flex flex-col gap-4">
      <Note>{t("checkin.staff.note")}</Note>
      <p className="text-muted-foreground">{t("checkin.staff.taking", { n: data.taking_part, not: data.not_taking_part })}</p>
      <Tick label={t("checkin.staff.only")} checked={onlyLookIn} onChange={setOnly} />
      {rows.length === 0 && <p className="text-muted-foreground">{t(onlyLookIn ? "checkin.staff.nobodyToSee" : "checkin.staff.nobody")}</p>}
      <ul className="flex flex-col gap-3">
        {rows.map((p) => (
          <li key={p.pupil_id}>
            <Surface className="flex flex-col gap-3 p-5">
              <h3 className="text-lg font-semibold text-heading">{p.name}{showClass && p.class && <span className="ms-2 text-sm font-normal text-muted-foreground">{p.class}</span>}</h3>
              {p.checkins.length === 0 ? <p className="text-muted-foreground">{t("checkin.staff.noAnswers")}</p> : (
                <>
                  <EntryView e={p.checkins[0]} questions={data.questions} onFollowedUp={onFollowedUp} />
                  {p.checkins.length > 1 && (
                    <details>
                      <summary className="flex min-h-11 cursor-pointer items-center underline">{t("checkin.staff.earlier")}</summary>
                      <div className="mt-2 flex flex-col gap-4">
                        {p.checkins.slice(1).map((e) => <EntryView key={e.checkin_id} e={e} questions={data.questions} onFollowedUp={onFollowedUp} />)}
                      </div>
                    </details>
                  )}
                </>
              )}
            </Surface>
          </li>
        ))}
      </ul>
      <Link href={`/app/school/safeguarding/${data.organisation_id}`} className="inline-flex min-h-11 w-fit items-center font-semibold underline">{t("checkin.staff.concern")}</Link>
    </div>
  );
}

function EntryView({ e, questions, onFollowedUp }: { e: Entry; questions: Question[]; onFollowedUp: (id: string) => void }) {
  const t = useT();
  const when = useWhen();
  return (
    <div className="flex flex-col gap-2">
      <p className="text-sm text-muted-foreground">{t("checkin.staff.week", { date: when(e.week) })}</p>
      {e.wants_talk && <p className="font-semibold text-heading">{t("checkin.staff.asked")}</p>}
      <dl className="grid gap-x-6 gap-y-1 sm:grid-cols-3">
        {questions.map((q) => (
          <div key={q}>
            <dt className="text-sm text-muted-foreground">{t(`checkin.${q}.short`)}</dt>
            <dd className={e.look_in.includes(q) ? "font-semibold text-heading" : ""}>{e.answers[q] ? t(`checkin.${q}.a${e.answers[q]}`) : t("checkin.staff.skipped")}</dd>
          </div>
        ))}
      </dl>
      {e.followed_up_at ? <p className="text-sm text-success">{t("checkin.staff.done", { name: e.followed_up_by || t("checkin.staff.someone"), date: when(e.followed_up_at) })}</p>
        : e.look_in.length > 0 && <div><Btn tone="quiet" onClick={() => onFollowedUp(e.checkin_id)}>{t("checkin.staff.lookedIn")}</Btn></div>}
    </div>
  );
}
