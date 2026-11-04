"use client";

import { use, useEffect, useState } from "react";
import { ApiError, get, newKey, post, type PracticeSet, type SkillLevel, type SkillMap, type SkillRow } from "@/lib/api";
import { Ring } from "@/components/progress";
import { Card, ErrorNote } from "@/components/ui";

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

  useEffect(() => {
    get<SkillMap>(`/students/${id}/skills`)
      .then(setMap)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load the skill map."));
  }, [id]);

  async function practise(skill: SkillRow) {
    setBusy(skill.skill_id);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${id}/practice-sets`, { skill_id: skill.skill_id, count: 10 }, newKey("skill"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start practice.");
      setBusy(null);
    }
  }

  if (error && !map) return <ErrorNote message={error} />;
  if (!map) return <p>Loading…</p>;
  const focus = map.skills.find((s) => s.skill_id === map.focus);
  const sections = ["reading_writing", "math"] as const;
  const names = { reading_writing: "Reading and Writing", math: "Math" };
  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Skill map</h1>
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
      {sections.map((sec) => (
        <section key={sec} aria-label={names[sec]} className="flex flex-col gap-3">
          <h2 className="font-display text-2xl font-light">{names[sec]}</h2>
          <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {map.skills.filter((s) => s.section === sec).map((s) => {
              const lv = LEVELS[s.level];
              return (
                <li key={s.skill_id} className="flex flex-col gap-1">
                  <button
                    onClick={() => practise(s)}
                    disabled={busy !== null}
                    aria-label={`${s.name}: ${lv.label}. Practise this skill.`}
                    className="flex w-full flex-1 flex-col items-center gap-2 rounded-lg border border-border bg-card p-3 text-center"
                  >
                    <Ring value={lv.fill} max={3} size={64} thickness={6} stroke={lv.stroke}>
                      <span className="text-xs font-semibold tabular-nums">{s.answered}</span>
                    </Ring>
                    <span className="text-sm font-semibold leading-tight">{s.name}</span>
                    <span className="text-xs text-muted-foreground">{lv.label} · {s.questions} questions</span>
                  </button>
                  {s.lesson_id && (
                    <a href={`/app/s/${id}/lessons/${s.lesson_id}`} className="block min-h-6 text-center text-xs font-semibold text-primary underline">
                      Lesson{s.videos ? ` + ${s.videos} videos` : ""}
                    </a>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      ))}
      <a href={`/app/s/${id}`} className="font-semibold text-primary underline">Back</a>
    </div>
  );
}
