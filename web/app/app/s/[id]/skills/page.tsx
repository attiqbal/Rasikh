"use client";

import { use, useEffect, useState } from "react";
import { ApiError, get, newKey, post, type PracticeSet, type SkillLevel, type SkillMap, type SkillRow } from "@/lib/api";
import { Ring } from "@/components/progress";
import { Card, ErrorNote, plural } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";
import { PaceChip, PracticeFrame, useLearnData, usePace } from "@/components/learn-tracker";
import { useCourse } from "@/components/course";

const LEVELS: Record<SkillLevel, { label: string; fill: number; stroke: string }> = {
  not_started: { label: "Not started", fill: 0, stroke: "stroke-muted" },
  building: { label: "Building", fill: 1, stroke: "stroke-muted-foreground" },
  solid: { label: "Solid", fill: 2, stroke: "stroke-primary" },
  mastered: { label: "Mastered", fill: 3, stroke: "stroke-success" },
};

// Every skill with a mastery ring. Tap one to practise it, or open its lesson and videos. The levels are a study aid for
// choosing what to work on, not a score.
export default function Skills({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [map, setMap] = useState<SkillMap | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const path = useLearnData(id);
  const { pace } = usePace(id);
  const { exam, q } = useCourse();

  useEffect(() => {
    get<SkillMap>(`/students/${id}/skills${q}`)
      .then(setMap)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load the skill map."));
  }, [id, q]);

  async function practise(skill: SkillRow) {
    setBusy(skill.skill_id);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${id}/practice-sets`, { skill_id: skill.skill_id, count: 10, exam }, newKey("skill"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start practice.");
      setBusy(null);
    }
  }

  if (error && !map) return <ErrorNote message={error} />;
  if (!map) return <p>Loading…</p>;
  const focus = map.skills.find((s) => s.skill_id === map.focus);
  const bySkill = new Map(map.skills.map((x) => [x.skill_id, x]));
  return (
    <PracticeFrame studentId={id}>
    <div className="flex flex-col gap-6">
      <PageTitle back={{ label: "Practice", href: `/app/s/${id}/practice` }} title="Skill map" />
      <ErrorNote message={error} />
      {focus && (
        <Card className="flex items-center justify-between gap-3 border-primary">
          <div>
            <p className="text-sm font-semibold text-primary">Practise this next</p>
            <p className="font-display text-2xl leading-[0.95]">{focus.name}</p>
          </div>
          <button onClick={() => practise(focus)} disabled={busy !== null} className="min-h-11 rounded-full bg-primary px-5 font-semibold text-primary-foreground disabled:opacity-50">
            Start
          </button>
        </Card>
      )}
      <p className="text-sm text-muted-foreground">
        Based on your last 10 answers in each skill, from practice and finished mocks. A study aid,
        not a score.
      </p>
      <p className="text-sm text-muted-foreground">
        Tap a skill to start a 10-question set on it. The number in each ring is how many questions you have answered
        there; the ring fills as the skill goes from Not started to Building, Solid and Mastered. Under each tile,
        open its lesson and videos instead.
      </p>
      {path.view.subjects.filter((sub) => sub.units.some((u) => u.steps.some((st) => st.kind === "lesson"))).map((sub) => (
        <section key={sub.id} aria-label={sub.name} className="flex flex-col gap-4">
          <h2 className="font-display text-3xl">{sub.name}</h2>
          {sub.units.map((u, ui) => {
            const rows = u.steps.flatMap((st) => (st.kind === "lesson" && bySkill.get(st.skillId) ? [bySkill.get(st.skillId)!] : []));
            if (!rows.length) return null;
            return (
              <div key={u.id} className="flex flex-col gap-2">
                <p className="eyebrow text-muted-foreground">Unit {ui + 1} · {u.title}</p>
                <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  {rows.map((s) => {
                    const lv = LEVELS[s.level];
                    return (
                      <li key={s.skill_id} className="flex flex-col gap-1">
                        <button
                          // An essay skill has a lesson and prompts but no question sets: it opens the essay page.
                          onClick={() => (s.questions === 0 ? (window.location.href = `/app/s/${id}/writing`) : practise(s))}
                          disabled={busy !== null}
                          aria-label={s.questions === 0 ? `${s.name}: open essay practice.` : `${s.name}: ${lv.label}. Practise this skill.`}
                          className="flex w-full flex-1 flex-col items-center gap-2 rounded-lg border border-border bg-card p-3 text-center"
                        >
                          <Ring value={lv.fill} max={3} size={64} thickness={6} stroke={lv.stroke}>
                            <span className="text-xs font-semibold tabular-nums">{s.answered}</span>
                          </Ring>
                          <span className="text-sm font-semibold leading-tight">{s.name}</span>
                          <span className="text-xs text-muted-foreground">{s.questions === 0 ? "Lesson and essay prompts" : `${lv.label} · ${s.questions} questions`}</span>
                          {s.questions > 0 && <PaceChip seconds={pace?.skills[s.skill_id]?.median_seconds} target={pace?.targets[s.section] ?? (s.section === "math" ? 95 : 71)} />}
                        </button>
                        {s.lesson_id && (
                          <a href={`/app/s/${id}/lessons/${s.lesson_id}`} className="flex min-h-11 items-center justify-center text-center text-sm font-semibold text-primary underline">
                            Lesson{s.videos ? ` + ${plural(s.videos, "video")}` : ""}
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
