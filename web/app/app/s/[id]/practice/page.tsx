"use client";

import { use, useEffect, useState, type ReactNode } from "react";
import { Check, ClipboardCheck, Crosshair, Layers, ShieldAlert } from "lucide-react";
import { ApiError, get, newKey, post, type PracticeSet, type SkillMap, type SkillRow } from "@/lib/api";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote } from "@/components/ui";
import { LearnFrame, Meter, useLearnData, useUnitCheck } from "@/components/learn-tracker";

const SECTIONS = [
  { value: "", label: "Mixed" },
  { value: "reading_writing", label: "Reading and Writing" },
  { value: "math", label: "Math" },
];

// The Practice hub: a quick set by section, the skill-map pick, and doors to flashcards,
// my traps and Spot the trap.
export default function PracticeHub({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [section, setSection] = useState("");
  const [count, setCount] = useState(10);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [focus, setFocus] = useState<SkillRow | null>(null);
  const [due, setDue] = useState<number | null>(null);
  const path = useLearnData(id);
  const unitCheck = useUnitCheck(id);

  useEffect(() => {
    get<SkillMap>(`/students/${id}/skills`)
      .then((m) => setFocus(m.skills.find((s) => s.skill_id === m.focus) ?? null))
      .catch(() => setFocus(null));
    get<{ cards: unknown[] }>(`/students/${id}/flashcards/due`)
      .then((r) => setDue(r.cards.length))
      .catch(() => setDue(null));
  }, [id]);

  async function start(body: Record<string, unknown>, scope: string) {
    setBusy(true);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${id}/practice-sets`, body, newKey(scope));
      window.location.href = `/app/practice/${set.id}`;
    } catch (err) {
      if (err instanceof ApiError && err.code === "exam_running") {
        window.location.href = `/app/exam/${(err.detail as { id: string }).id}`;
        return;
      }
      setError(err instanceof ApiError ? err.message : "Could not start practice.");
      setBusy(false);
    }
  }

  return (
    <LearnFrame studentId={id} view={path.view}>
    <div className="flex flex-col gap-5">
      <PageTitle title="Practice">
        Short sets with an explanation after each answer. Every miss becomes a flashcard.
      </PageTitle>
      <ErrorNote message={error} />
      <Card className="flex flex-col gap-4">
        <h2 className="font-display text-2xl leading-[0.95]">Quick set</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="mb-1 block text-sm font-medium">Section</span>
            <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={section} onChange={(e) => setSection(e.target.value)}>
              {SECTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-sm font-medium">Questions</span>
            <select className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-heading" value={count} onChange={(e) => setCount(Number(e.target.value))}>
              {[5, 10, 15, 20].map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </label>
        </div>
        <Button onClick={() => start(section ? { count, section } : { count }, "practice")} disabled={busy}>Start practice</Button>
      </Card>
      {focus && (
        <Card className="flex flex-col gap-3 border-2 border-primary">
          <p className="eyebrow text-primary">Practise this next</p>
          <h2 className="font-display text-2xl leading-[0.95]">{focus.name}</h2>
          <p className="text-sm text-muted-foreground">Picked from your skill map: the skill where practice should help most right now.</p>
          <div className="grid gap-2 sm:grid-cols-2">
            <Button onClick={() => start({ skill_id: focus.skill_id, count: 10 }, "skill")} disabled={busy}>10 questions on this skill</Button>
            {focus.lesson_id && (
              <a href={`/app/s/${id}/lessons/${focus.lesson_id}`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
                Read the lesson first
              </a>
            )}
          </div>
        </Card>
      )}
      <ul className="grid gap-3 sm:grid-cols-2">
        <Door href={`/app/s/${id}/skills`} icon={<Layers />} title="Skill map" body="Every skill with a mastery ring. Tap one to practise it." />
        <Door
          href={`/app/s/${id}/cards`}
          icon={<Check />}
          title="Flashcards"
          body={due === null ? "Questions you missed, spaced out so they stick." : due === 0 ? "No cards due right now." : `${due} card${due === 1 ? "" : "s"} due now.`}
        />
        <Door href={`/app/s/${id}/traps`} icon={<ShieldAlert />} title="My traps" body="The tricky answers that catch you most, and the check for each." />
        <Door href={`/app/s/${id}/spot`} icon={<Crosshair />} title="Spot the trap" body="A quick game: find the answer built to fool you." />
      </ul>
      <section aria-labelledby="unit-checks" className="flex flex-col gap-3">
        <h2 id="unit-checks" className="font-display text-3xl">Unit checks</h2>
        <p className="text-sm text-muted-foreground">
          A mixed set across one unit of your learning path. Take one after the unit's lessons to see what has stuck.
        </p>
        <ErrorNote message={unitCheck.error} />
        {path.view.subjects.filter((s) => s.units.some((u) => u.check)).map((s) => (
          <div key={s.id} className="flex flex-col gap-2">
            <p className="eyebrow text-primary">{s.name}</p>
            <ul className="grid gap-2 sm:grid-cols-2">
              {s.units.filter((u) => u.check).map((u) => (
                <li key={u.id}>
                  <button
                    onClick={() => unitCheck.start(u.id)}
                    disabled={unitCheck.busy !== null}
                    className="flex h-full min-h-16 w-full items-center gap-3 rounded-[var(--radius-md)] bg-card px-4 py-3 text-left ring-2 ring-transparent hover:ring-primary disabled:opacity-50"
                  >
                    <ClipboardCheck aria-hidden className="size-6 shrink-0 text-primary" />
                    <span className="min-w-0 flex-1">
                      <span className="block font-semibold text-heading">{unitCheck.busy === u.id ? "Starting…" : u.title}</span>
                      <span className="mt-1 flex items-center gap-2 text-xs text-muted-foreground">
                        <Meter value={u.done} max={u.total} label={`${u.title} lessons done`} className="w-16" />
                        {u.done}/{u.total} learnt · {u.check} questions
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </section>
    </div>
    </LearnFrame>
  );
}

function Door({ href, icon, title, body }: { href: string; icon: ReactNode; title: string; body: string }) {
  return (
    <li>
      <a href={href} className="flex h-full items-start gap-4 rounded-lg border-2 border-transparent bg-card p-5 hover:border-primary">
        <span aria-hidden className="grid size-11 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground [&>svg]:size-5">{icon}</span>
        <span>
          <span className="block font-display text-2xl leading-[0.95] text-heading">{title}</span>
          <span className="mt-1 block text-sm text-muted-foreground">{body}</span>
        </span>
      </a>
    </li>
  );
}
