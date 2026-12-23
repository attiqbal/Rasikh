"use client";

// The teacher's live pathway board for one class: every pupil's place on the route (roster
// order, never sorted by progress), who is ready to show a step, one click to send each pupil
// practice on their own next steps, and one pupil's pathway with pin, skip, confirm and clear.

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";
import { StandardName } from "@/components/rasikh";
import { PathwayView } from "@/components/pathway";
import { ArabicTrackCard, FocusCard, SkillsAndChanges } from "@/components/pathway-teacher";
import { SubjectPicker, useSubject } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import { pathwaysApi, type Board, type Change, type Pathway, type Step, type StepStatus } from "@/lib/pathways";
import { schoolsApi, type ClassDetail } from "@/lib/schools";
import { useLatest } from "@/lib/use-latest";

const MARK: Record<StepStatus, string> = { secure: "●", slipping: "◐", working: "◑", ready: "○", later: "·", skipped: "–" };

export default function PathwayBoard({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  useTabTitle(t("pathways.board.title"));
  const [subject, setSubject] = useSubject();
  const latest = useLatest();
  const latestPupil = useLatest();
  const [board, setBoard] = useState<Board | null>(null);
  const [klass, setKlass] = useState<ClassDetail | null>(null);
  const [pupil, setPupil] = useState<string | null>(null);
  const [detail, setDetail] = useState<Pathway | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fail = useCallback((e: unknown) => setError(e instanceof ApiError && e.status === 422 ? e.message : t("rasikh.loadFailed")), [t]);
  const load = useCallback(() => { latest(pathwaysApi.board(id, subject)).then(setBoard, fail); }, [id, subject, fail, latest]);
  useEffect(() => { setBoard(null); setError(null); load(); }, [load]);
  useEffect(() => { schoolsApi.klass(id).then(setKlass, () => setKlass(null)); }, [id]);
  useEffect(() => {
    if (!pupil) { setDetail(null); return; }
    latestPupil(pathwaysApi.pupil(id, pupil, subject)).then(setDetail, fail);
  }, [id, pupil, subject, fail, latestPupil]);

  const name = (p: string) => klass?.pupils.find((x) => x.id === p)?.display_name ?? t("pathways.board.pupil");

  async function send() {
    try {
      const r = await pathwaysApi.sendPractice(id, subject);
      setNote(t("pathways.board.sent", { n: r.pupils_with_practice, without: r.pupils_without }));
    } catch (e) { fail(e); }
  }
  async function change(step: Step, action: Change["action"]) {
    if (!pupil) return;
    const reason = action === "skip" || action === "confirm" ? window.prompt(t("pathways.board.why")) : null;
    if ((action === "skip" || action === "confirm") && !reason) return;
    try {
      await pathwaysApi.adjust(id, pupil, step.standard_id, action, reason);
      latestPupil(pathwaysApi.pupil(id, pupil, subject)).then(setDetail, fail);
      load();
    } catch (e) { fail(e); }
  }
  const actions = (s: Step) => (
    <div className="mt-3 flex flex-wrap gap-2">
      {!s.pinned && s.status !== "secure" && <Btn tone="quiet" onClick={() => change(s, "pin")}>{t("pathways.board.pin")}</Btn>}
      {s.status !== "skipped" && s.status !== "secure" && <Btn tone="quiet" onClick={() => change(s, "skip")}>{t("pathways.board.skip")}</Btn>}
      {s.status !== "secure" && <Btn tone="quiet" onClick={() => change(s, "confirm")}>{t("pathways.board.confirm")}</Btn>}
      {(s.pinned || s.status === "skipped" || s.mastery.teacher_confirmed) && <Btn tone="quiet" onClick={() => change(s, "clear")}>{t("pathways.board.clear")}</Btn>}
    </div>
  );

  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/school/class/${id}`} className="w-fit text-sm underline">{t("pathways.board.back")}</Link>
      <h1 className="font-display text-4xl leading-tight">{t("pathways.board.title")}</h1>
      <div className="flex flex-wrap items-center gap-4">
        <SubjectPicker value={subject} onChange={(s) => { setSubject(s); setPupil(null); }} />
        <Btn onClick={send}>{t("pathways.board.send")}</Btn>
        <Btn tone="quiet" onClick={load}>{t("pathways.board.refresh")}</Btn>
      </div>
      {note && <p role="status">{note}</p>}
      <ErrorNote message={error} />
      {!board && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {board && (
        <>
          <Surface className="p-5">
            <h2 className="text-xl font-semibold text-heading">{t("pathways.board.readyToShow")}</h2>
            {board.ready_to_show.length === 0 ? <p className="mt-2 text-muted-foreground">{t("pathways.board.noneReady")}</p> : (
              <ul className="mt-2 flex flex-col gap-1">
                {board.ready_to_show.map((r) => (
                  <li key={`${r.pupil_id}-${r.standard_id}`}>
                    <button type="button" className="underline" onClick={() => setPupil(r.pupil_id)}>{name(r.pupil_id)}</button>
                    {" · "}<StandardName labels={board.labels} id={r.standard_id} />
                  </li>
                ))}
              </ul>
            )}
          </Surface>
          <Surface className="overflow-x-auto p-5">
            <table className="w-full text-sm">
              <caption className="pb-2 text-start text-muted-foreground">{t("pathways.board.key")}</caption>
              <thead>
                <tr>
                  <th scope="col" className="text-start">{t("pathways.board.pupil")}</th>
                  <th scope="col" className="text-start">{t("pathways.board.secure")}</th>
                  {board.route.map((s) => <th key={s} scope="col" className="px-1 text-center font-mono">{board.labels[s]?.code ?? ""}</th>)}
                </tr>
              </thead>
              <tbody>
                {board.pupils.map((row) => (
                  <tr key={row.pupil_id} className="border-t border-hairline">
                    <th scope="row" className="py-2 text-start whitespace-nowrap pe-4 font-normal">
                      <button type="button" className="min-h-11 underline" onClick={() => setPupil(row.pupil_id)}>{name(row.pupil_id)}</button>
                    </th>
                    <td className="whitespace-nowrap pe-3">{t("pathways.board.of", { secure: row.progress.secure, total: row.progress.on_route })}</td>
                    {board.route.map((s) => {
                      const st = row.steps[s] ?? "ready";
                      return <td key={s} className="px-1 text-center" title={t(`pathways.status.${st}`)} aria-label={t(`pathways.status.${st}`)}>{MARK[st]}</td>;
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </Surface>
        </>
      )}
      {pupil && detail && (
        <section className="flex flex-col gap-3">
          <h2 className="text-2xl font-semibold text-heading">{name(pupil)}</h2>
          <FocusCard key={`f-${pupil}-${subject}`} classId={id} pupil={pupil} p={detail} />
          {subject === "arabic" && <ArabicTrackCard key={`t-${pupil}`} classId={id} pupil={pupil} />}
          <PathwayView p={detail} actions={actions} />
          <SkillsAndChanges key={`s-${pupil}`} classId={id} pupil={pupil} stamp={detail.as_of} />
        </section>
      )}
    </div>
  );
}
