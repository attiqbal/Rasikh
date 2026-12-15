"use client";

import { use, useEffect, useState } from "react";
import { ApiError, get, newKey, post, type PracticeSet, type SkillLevel, type SkillMap, type SkillRow } from "@/lib/api";
import { Ring } from "@/components/progress";
import { Card, ErrorNote } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";
import { PaceChip, PracticeFrame, useLearnData, usePace } from "@/components/learn-tracker";
import { useCourse } from "@/components/course";
import { useT } from "@/components/i18n-provider";

// Labels: skills.level.*
const LEVELS: Record<SkillLevel, { key: string; fill: number; stroke: string }> = {
  not_started: { key: "notStarted", fill: 0, stroke: "stroke-muted" },
  building: { key: "building", fill: 1, stroke: "stroke-muted-foreground" },
  solid: { key: "solid", fill: 2, stroke: "stroke-primary" },
  mastered: { key: "mastered", fill: 3, stroke: "stroke-success" },
};

// Every skill with a mastery ring. Tap one to practise it, or open its lesson and videos. The levels are a study aid for
// choosing what to work on, not a score.
export default function Skills({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [map, setMap] = useState<SkillMap | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const path = useLearnData(id);
  const { pace } = usePace(id);
  const { exam, q } = useCourse();

  useEffect(() => {
    get<SkillMap>(`/students/${id}/skills${q}`)
      .then(setMap)
      .catch((e) => setError(e instanceof ApiError ? e.message : t("skills.loadFailed")));
  }, [id, q]);

  async function practise(skill: SkillRow) {
    setBusy(skill.skill_id);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${id}/practice-sets`, { skill_id: skill.skill_id, count: 10, exam }, newKey("skill"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("skills.startFailed"));
      setBusy(null);
    }
  }

  if (error && !map) return <ErrorNote message={error} />;
  if (!map) return <p>{t("common.loading")}</p>;
  const focus = map.skills.find((s) => s.skill_id === map.focus);
  const bySkill = new Map(map.skills.map((x) => [x.skill_id, x]));
  return (
    <PracticeFrame studentId={id}>
    <div className="flex flex-col gap-6">
      <PageTitle back={{ label: t("skills.practice"), href: `/app/s/${id}/practice` }} title={t("skills.title")} />
      <ErrorNote message={error} />
      {focus && (
        <Card className="flex items-center justify-between gap-3 border-primary">
          <div>
            <p className="text-sm font-semibold text-primary">{t("skills.next")}</p>
            <p className="font-display text-2xl leading-[0.95]">{focus.name}</p>
          </div>
          <button onClick={() => practise(focus)} disabled={busy !== null} className="min-h-11 rounded-full bg-primary px-5 font-semibold text-primary-foreground disabled:opacity-50">
            {t("skills.start")}
          </button>
        </Card>
      )}
      <p className="text-sm text-muted-foreground">
        {t("skills.basis")}
      </p>
      <p className="text-sm text-muted-foreground">
        {t("skills.howTo")}
      </p>
      {path.view.subjects.filter((sub) => sub.units.some((u) => u.steps.some((st) => st.kind === "lesson"))).map((sub) => (
        <section key={sub.id} aria-label={sub.name} className="flex flex-col gap-4">
          <h2 className="font-display text-3xl">{sub.name}</h2>
          {sub.units.map((u, ui) => {
            const rows = u.steps.flatMap((st) => (st.kind === "lesson" && bySkill.get(st.skillId) ? [bySkill.get(st.skillId)!] : []));
            if (!rows.length) return null;
            return (
              <div key={u.id} className="flex flex-col gap-2">
                <p className="eyebrow text-muted-foreground">{t("skills.unit", { n: ui + 1, title: u.title })}</p>
                <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  {rows.map((s) => {
                    const lv = LEVELS[s.level];
                    const level = t(`skills.level.${lv.key}`);
                    return (
                      <li key={s.skill_id} className="flex flex-col gap-1">
                        <button
                          // An essay skill has a lesson and prompts but no question sets: it opens the essay page.
                          onClick={() => (s.questions === 0 ? (window.location.href = `/app/s/${id}/writing`) : practise(s))}
                          disabled={busy !== null}
                          className="flex w-full flex-1 flex-col items-center gap-2 rounded-lg border border-border bg-card p-3 text-center"
                        >
                          <Ring value={lv.fill} max={3} size={64} thickness={6} stroke={lv.stroke}>
                            <span className="text-xs font-semibold tabular-nums">{s.answered}</span>
                          </Ring>
                          <span className="text-sm font-semibold leading-tight">{s.name}</span>
                          <span className="text-xs text-muted-foreground">{s.questions === 0 ? t("skills.essayPrompts") : t("skills.levelQuestions", { level, n: s.questions })}</span>
                          {/* Spoken after the visible text, so the button's name starts with what is on screen (WCAG 2.5.3). */}
                          <span className="sr-only">{s.questions === 0 ? t("skills.openEssay") : t("skills.practiseSkill")}</span>
                          {s.questions > 0 && <PaceChip seconds={pace?.skills[s.skill_id]?.median_seconds} target={pace?.targets[s.section] ?? (s.section === "math" ? 95 : 71)} />}
                        </button>
                        {s.lesson_id && (
                          <a href={`/app/s/${id}/lessons/${s.lesson_id}`} className="flex min-h-11 items-center justify-center text-center text-sm font-semibold text-primary underline">
                            {s.videos ? t(s.videos === 1 ? "skills.lessonVideo" : "skills.lessonVideos", { n: s.videos }) : t("skills.lesson")}
                          </a>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          })}
        </section>
      ))}
    </div>
    </PracticeFrame>
  );
}
