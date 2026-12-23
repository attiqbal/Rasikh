"use client";

// The gradebook and catch-up/enrichment groups for a class (Rasikh B3), shared by the Grades tab.
// Pupils are listed by name and never ranked; marks are decided by the server (mark-v1).

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ErrorNote } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Btn, Segmented, Sheet, Surface } from "@/components/ui/primitives";
import { StandardName, day } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { b3Api, type Competencies as Comps, type Entry, type Grid, type Group, type MarkChange, type MarkState, type Suggested } from "@/lib/assignments";
import { camel, type Labels } from "@/lib/rasikh";

export type Names = Map<string, string>;

export function useRun() {
  const t = useT();
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  async function run(action: () => Promise<unknown>, ok?: string) {
    setError(null);
    setDone(null);
    try { await action(); if (ok) setDone(ok); return true; }
    catch (e) { setError(e instanceof ApiError ? String(e.message) : t("b3.saveFailed")); return false; }
  }
  return { error, done, run };
}

// ---- gradebook ----------------------------------------------------------------------------------

export function Gradebook({ classId, names }: { classId: string; names: Names }) {
  const t = useT();
  const [grid, setGrid] = useState<Grid | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cell, setCell] = useState<Cell | null>(null);
  const load = useCallback(() => b3Api.grid(classId).then(setGrid, () => setError(t("b3.loadFailed"))), [classId, t]);
  useEffect(() => { void load(); }, [load]);

  return (
    <section aria-labelledby="gradebook" className="flex flex-col gap-3">
      <h2 id="gradebook" className="text-2xl font-semibold text-heading">{t("b3.grades.title")}</h2>
      <ErrorNote message={error} />
      <Surface className="p-5">
        {!grid ? <p className="text-muted-foreground">{t("common.loading")}</p> : grid.assignments.length === 0 ? (
          <p className="text-muted-foreground">{t("b3.grades.none")}</p>
        ) : (
          <>
            <p className="mb-3 text-sm text-muted-foreground">{t("b3.grades.bar", { bar: grid.bar_percent })}</p>
            <div className="overflow-x-auto">
              <table className="w-full text-start text-sm">
                <caption className="sr-only">{t("b3.grades.caption")}</caption>
                <thead>
                  <tr>
                    <th scope="col" className="p-2 text-start">{t("b3.grades.pupil")}</th>
                    {grid.assignments.map((a) => <th key={a.id} scope="col" className="p-2 text-start">{a.title}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {grid.rows.map((r) => (
                    <tr key={r.pupil_id} className="border-t border-border">
                      <th scope="row" className="p-2 text-start font-medium">{names.get(r.pupil_id) ?? t("b3.unknownPupil")}</th>
                      {grid.assignments.map((a) => {
                        const e = r.marks[a.id];
                        const name = names.get(r.pupil_id) ?? t("b3.unknownPupil");
                        const text = markText(e, t);
                        if (!a.max_points) return <td key={a.id} className="p-2">{text}</td>;
                        return (
                          <td key={a.id} className="p-2">
                            <button type="button" className="target underline" aria-label={t("b3.grades.change", { pupil: name, task: a.title, mark: e ? text : t("b3.grades.noMark") })}
                              onClick={() => setCell({ pupil: r.pupil_id, name, assignment: a.id, title: a.title, max: a.max_points ?? 0, entry: e ?? null })}><bdi>{text}</bdi></button>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </Surface>
      <Sheet open={cell !== null} onClose={() => setCell(null)} title={cell ? t("b3.grades.sheet", { pupil: cell.name, task: cell.title }) : ""}>
        {cell && <MarkEditor classId={classId} cell={cell} onSaved={async () => { setCell(null); await load(); }} />}
      </Sheet>
    </section>
  );
}

type Cell = { pupil: string; name: string; assignment: string; title: string; max: number; entry: Entry | null };

function markText(e: MarkState | null | undefined, t: ReturnType<typeof useT>): string {
  if (!e) return "–";
  if (e.status !== "marked") return t(`b3.grades.${e.status}`);
  return e.points !== null && e.max_points ? `${e.points}/${e.max_points}` : t("b3.grades.marked");
}

/** Change one mark: new points, missing or excused. A change to an existing mark needs a reason, and
 * the mark's whole history stays readable. A first mark comes from releasing feedback. */
function MarkEditor({ classId, cell, onSaved }: { classId: string; cell: Cell; onSaved: () => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const { error, run } = useRun();
  const [what, setWhat] = useState<"points" | "missing" | "excused">(cell.entry ? "points" : "missing");
  const [points, setPoints] = useState(cell.entry?.points === null || !cell.entry ? "" : String(cell.entry.points));
  const [reason, setReason] = useState("");
  const [history, setHistory] = useState<MarkChange[]>([]);
  const entry = cell.entry?.id;
  useEffect(() => { if (entry) b3Api.markHistory(classId, entry).then(setHistory, () => setHistory([])); }, [classId, entry]);
  const field = "min-h-11 w-full rounded-sm border border-border bg-background px-3";
  async function save(e: FormEvent) {
    e.preventDefault();
    const ok = await run(() => what === "points"
      ? b3Api.setPoints(classId, cell.assignment, cell.pupil, Number(points), reason.trim())
      : b3Api.setStatus(classId, cell.assignment, cell.pupil, what, reason.trim() || null));
    if (ok) await onSaved();
  }
  return (
    <form onSubmit={save} className="flex flex-col gap-4">
      {!cell.entry && <p className="text-sm text-muted-foreground">{t("b3.grades.firstMark")}</p>}
      <Segmented label={t("b3.grades.whatChanges")} value={what} onChange={setWhat} options={[
        ...(cell.entry ? [{ value: "points" as const, label: t("b3.grades.points") }] : []),
        { value: "missing" as const, label: t("b3.grades.missing") }, { value: "excused" as const, label: t("b3.grades.excused") }]} />
      {what === "points" && (
        <label className="flex flex-col gap-1">
          <span className="text-sm font-medium text-heading">{t("b3.grades.pointsOf", { max: cell.max })}</span>
          <input type="number" min={0} max={cell.max} step={1} required value={points} onChange={(e) => setPoints(e.target.value)} className={field} />
        </label>
      )}
      <label className="flex flex-col gap-1">
        <span className="text-sm font-medium text-heading">{t(cell.entry ? "b3.grades.reason" : "b3.grades.reasonOptional")}</span>
        <input required={cell.entry !== null} maxLength={280} value={reason} onChange={(e) => setReason(e.target.value)} className={field} />
      </label>
      <ErrorNote message={error} />
      <Btn type="submit" className="self-start">{t("b3.grades.save")}</Btn>
      {history.length > 0 && (
        <section aria-labelledby="mark-history" className="flex flex-col gap-1 border-t border-hairline pt-3">
          <h3 id="mark-history" className="font-semibold text-heading">{t("b3.grades.history")}</h3>
          <ul className="flex flex-col gap-1 text-sm">
            {history.map((h, i) => (
              <li key={i}>{day(h.at, locale)}: {h.before ? <>{t("b3.grades.fromTo", { from: markText(h.before, t), to: markText(h.after, t) })}</> : <bdi>{markText(h.after, t)}</bdi>}
                {h.reason && <span className="text-muted-foreground"> · {h.reason === "feedback released" ? t("b3.grades.released") : <bdi>{h.reason}</bdi>}</span>}</li>
            ))}
          </ul>
        </section>
      )}
    </form>
  );
}

// ---- national curriculum competencies --------------------------------------------------------------

export function Competencies({ classId }: { classId: string }) {
  const t = useT();
  const locale = useLocale();
  const [data, setData] = useState<Comps | null>(null);
  useEffect(() => { b3Api.competencies(classId).then(setData, () => setData(null)); }, [classId]);
  if (!data || data.competencies.length === 0) return null;
  return (
    <section aria-labelledby="competencies" className="flex flex-col gap-3">
      <h2 id="competencies" className="text-2xl font-semibold text-heading">{t("b3.competencies.title")}</h2>
      <Surface className="p-5">
        <p className="mb-3 text-sm text-muted-foreground">{t("b3.competencies.intro", { bar: data.bar_percent })}</p>
        <ul className="flex flex-col gap-1">
          {data.competencies.map((c) => (
            <li key={c.code} className="flex flex-wrap justify-between gap-2">
              <span className="font-medium text-heading">{locale === "ar" ? c.name_ar : c.name_en}</span>
              <span className="text-sm">{t("b3.competencies.count", { n: c.at_or_above_bar, of: c.pupils_with_evidence })}</span>
            </li>
          ))}
        </ul>
      </Surface>
    </section>
  );
}

// ---- groups -------------------------------------------------------------------------------------

export function Groups({ classId, names, labels, addLabels }: { classId: string; names: Names; labels: Labels; addLabels: (l: Labels) => void }) {
  const t = useT();
  const locale = useLocale();
  const { error, done, run } = useRun();
  const [suggested, setSuggested] = useState<Suggested | null>(null);
  const [groups, setGroups] = useState<Group[]>([]);
  const load = useCallback(async () => {
    const [s, g] = await Promise.all([b3Api.suggested(classId), b3Api.groups(classId)]);
    setSuggested(s);
    setGroups(g);
    const ids = [...s.standards.map((x) => x.standard_id), ...g.map((x) => x.standard_id)];
    if (ids.length) addLabels(await b3Api.labels(ids));
  }, [classId, addLabels]);
  useEffect(() => { load().catch(() => setSuggested(null)); }, [load]);
  const who = (ids: string[]) => ids.map((p) => names.get(p) ?? t("b3.unknownPupil")).join(locale === "ar" ? "، " : ", ");

  return (
    <section aria-labelledby="groups" className="flex flex-col gap-3">
      <h2 id="groups" className="text-2xl font-semibold text-heading">{t("b3.groups.title")}</h2>
      <ErrorNote message={error} />
      {done && <p role="status" className="text-sm">{done}</p>}
      <Surface className="p-5">
        {!suggested ? <p className="text-muted-foreground">{t("common.loading")}</p> : (
          <>
            <p className="mb-3 text-sm text-muted-foreground">{t("b3.groups.bars", { bar: suggested.bar_percent, high: suggested.enrichment_bar_percent })}</p>
            {suggested.standards.length === 0 ? <p className="text-muted-foreground">{t("b3.groups.noneSuggested")}</p> : (
              <ul className="flex flex-col gap-3">
                {suggested.standards.map((s) => (
                  <li key={s.standard_id} className="flex flex-col gap-1">
                    <StandardName labels={labels} id={s.standard_id} />
                    {(["catch_up", "enrichment"] as const).map((kind) => s[kind].length > 0 && (
                      <span key={kind} className="flex flex-wrap items-center gap-2 text-sm">
                        {t(`b3.groups.${camel(kind)}`, { names: who(s[kind]) })}
                        <button type="button" className="min-h-11 underline"
                          onClick={() => run(() => b3Api.createGroup(classId, { kind, standard_id: s.standard_id, pupil_ids: s[kind] }), t("b3.groups.made")).then((ok) => { if (ok) void load(); })}>
                          {t("b3.groups.make")}
                        </button>
                      </span>
                    ))}
                  </li>
                ))}
              </ul>
            )}
            {groups.filter((g) => g.status === "open").length > 0 && (
              <>
                <h3 className="mb-2 mt-4 font-semibold text-heading">{t("b3.groups.open")}</h3>
                <ul className="flex flex-col gap-2">
                  {groups.filter((g) => g.status === "open").map((g) => (
                    <li key={g.id} className="flex flex-wrap items-center justify-between gap-2 text-sm">
                      <span><StandardName labels={labels} id={g.standard_id} /> · {t(`b3.groups.kind.${camel(g.kind)}`)} · {who(g.pupil_ids)}</span>
                      <Btn tone="outline" onClick={() => run(() => b3Api.groupDone(classId, g.id)).then((ok) => { if (ok) void load(); })}>{t("b3.groups.done")}</Btn>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </>
        )}
      </Surface>
    </section>
  );
}
