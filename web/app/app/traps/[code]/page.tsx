"use client";

import { use, useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { ApiError, get, type TrapPage } from "@/lib/api";
import { Card, ErrorNote, useTabTitle } from "@/components/ui";
import { DraftNote } from "@/components/traps";
import { Crumbs } from "@/components/app-nav";
import { VideoCard } from "@/components/video";
import { skillName } from "@/lib/catalogue";
import { useCurrentStudent } from "@/lib/current-student";

// One trap: what it is, how it fools you, the checklist that keeps you safe, and examples.
export default function TrapDetail({ params }: { params: Promise<{ code: string }> }) {
  const { code } = use(params);
  const [trap, setTrap] = useState<TrapPage | null>(null);
  useTabTitle(trap?.name ?? "Trap guide");
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState<number[]>([]);
  const student = useCurrentStudent();

  useEffect(() => {
    get<TrapPage>(`/traps/${encodeURIComponent(code)}`)
      .then(setTrap)
      .catch((e) =>
        setError(e instanceof ApiError && e.status === 404 ? "This trap page is not available yet." : "Could not load this page."),
      );
  }, [code]);

  if (error) return <ErrorNote message={error} />;
  if (!trap) return <p>Loading…</p>;
  return (
    <div className="flex flex-col gap-5">
      <Crumbs trail={[{ label: "Trap guide", href: "/app/traps" }, { label: trap.name }]} />
      <div>
        <p className="text-sm font-semibold text-muted-foreground">
          {trap.section === "math" ? "Math" : "Reading and Writing"} · {trap.family_name}
        </p>
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{trap.name}</h1>
        <p className="mt-1 text-lg">{trap.one_liner}</p>
      </div>
      {trap.unreviewed && <DraftNote />}
      {trap.video && <VideoCard video={trap.video} studentId="" />}
      <Card className="flex flex-col gap-2">
        <h2 className="font-display text-2xl leading-[0.95]">What it is</h2>
        <p>{trap.definition}</p>
      </Card>
      <Card className="flex flex-col gap-2">
        <h2 className="font-display text-2xl leading-[0.95]">How it fools you</h2>
        <p>{trap.how_it_fools_you}</p>
      </Card>
      <Card className="flex flex-col gap-3 border-primary">
        <h2 className="flex items-center gap-2 font-display text-2xl leading-[0.95]">
          <ShieldCheck aria-hidden className="text-primary" /> Stay safe
        </h2>
        <ol className="ms-5 list-decimal">
          {trap.checklist.map((step) => (
            <li key={step} className="py-0.5">{step}</li>
          ))}
        </ol>
        <p className="rounded-sm bg-muted px-3 py-2 font-semibold">3-second check: {trap.quick_check}</p>
      </Card>
      {trap.examples.map((ex, i) => (
        <Card key={i} className="flex flex-col gap-3">
          <h2 className="font-display text-2xl leading-[0.95]">Example {trap.examples.length > 1 ? i + 1 : ""}</h2>
          <p className="whitespace-pre-wrap rounded-md border border-border bg-muted p-3">{ex.text}</p>
          <p className="font-medium">{ex.question}</p>
          <p>
            <span className="font-semibold text-danger">The trap: </span>
            {ex.trap_choice}
          </p>
          {open.includes(i) ? (
            <>
              <p>
                <span className="font-semibold text-success">Better: </span>
                {ex.better_choice}
              </p>
              <p className="text-sm">{ex.why}</p>
            </>
          ) : (
            <button className="min-h-11 self-start rounded-full border border-border px-4 font-semibold" onClick={() => setOpen([...open, i])}>
              Why is it a trap?
            </button>
          )}
        </Card>
      ))}
      {trap.skills.length > 0 && (
        <Card className="flex flex-col gap-3">
          <h2 className="font-display text-2xl leading-[0.95]">Where it shows up</h2>
          <p className="text-sm text-muted-foreground">This trap is common in these skills. Each lesson has practice sets to try it for real.</p>
          <ul className="flex flex-col gap-2">
            {trap.skills.map((k) => (
              <li key={k}>
                {student ? (
                  <a href={`/app/s/${student.id}/lessons/LESSON-${k}`} className="flex min-h-11 items-center justify-between rounded-md border border-border px-4 font-semibold hover:border-primary">
                    {skillName(k)} <span aria-hidden className="text-primary">Lesson →</span>
                  </a>
                ) : (
                  <span className="font-semibold">{skillName(k)}</span>
                )}
              </li>
            ))}
          </ul>
        </Card>
      )}
      <p className="text-xs text-muted-foreground">Original Examutor examples. Not official SAT material.</p>
    </div>
  );
}
