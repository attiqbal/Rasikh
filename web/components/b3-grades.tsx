"use client";

// The gradebook and catch-up/enrichment groups for a class (Rasikh B3), shared by the Grades tab.
// Pupils are listed by name and never ranked; marks are decided by the server (mark-v1).

import { useCallback, useEffect, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { Btn, Surface } from "@/components/ui/primitives";
import { StandardName } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { b3Api, type Grid, type Group, type Suggested } from "@/lib/assignments";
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
  useEffect(() => {
    b3Api.grid(classId).then(setGrid, () => setError(t("b3.loadFailed")));
  }, [classId, t]);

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
                        const text = !e ? "–" : e.status === "marked" ? (e.points !== null && e.max_points ? `${e.points}/${e.max_points}` : t("b3.grades.marked"))
                          : t(`b3.grades.${e.status}`);
                        return <td key={a.id} className="p-2" dir={e?.status === "marked" ? "ltr" : undefined}>{text}</td>;
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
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
