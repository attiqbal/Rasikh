"use client";

import { useEffect, useState } from "react";
import { ApiError, get, type TrapSummary } from "@/lib/api";
import { PageTitle } from "@/components/app-nav";
import { studentHref, useCurrentStudent } from "@/lib/current-student";
import { Card, ErrorNote } from "@/components/ui";

const SECTIONS = [
  { key: "reading_writing", name: "Reading and Writing" },
  { key: "math", name: "Math" },
] as const;

// The trap library: every trap a wrong answer can set, grouped so students can browse by kind.
export default function TrapLibrary() {
  const student = useCurrentStudent();
  const [list, setList] = useState<TrapSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [section, setSection] = useState<"reading_writing" | "math">("reading_writing");

  useEffect(() => {
    get<{ traps: TrapSummary[] }>("/traps")
      .then((r) => setList(r.traps))
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load the trap library."));
  }, []);

  if (error) return <ErrorNote message={error} />;
  if (!list) return <p>Loading…</p>;
  const shown = list.filter((t) => t.section === section);
  const routine = shown.find((t) => t.kind === "routine");
  const families = Array.from(new Set(shown.filter((t) => t.kind === "trap").map((t) => t.family_name)));
  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: "Learn", href: studentHref(student, "/lessons", "/app/learn") }} title="Trap guide">
        Many wrong answers on the SAT are built to catch a particular mistake. Learn the traps, and you can see them
        coming.
      </PageTitle>
      {list.length === 0 ? (
        <Card>The trap library is being reviewed and will appear here soon.</Card>
      ) : (
        <>
          <div role="tablist" aria-label="Section" className="flex gap-2">
            {SECTIONS.map((s) => (
              <button
                key={s.key}
                role="tab"
                aria-selected={section === s.key}
                onClick={() => setSection(s.key)}
                className={`min-h-11 flex-1 rounded-md border-2 px-3 font-semibold ${section === s.key ? "border-primary bg-muted" : "border-border bg-card"}`}
              >
                {s.name}
              </button>
            ))}
          </div>
          {routine && (
            <a href={`/app/traps/${routine.code}`} className="block">
              <Card className="border-primary">
                <p className="text-sm font-semibold text-primary">Start here</p>
                <p className="font-display text-2xl leading-[0.95]">{routine.name}</p>
                <p className="text-sm text-muted-foreground">{routine.one_liner}</p>
              </Card>
            </a>
          )}
          {families.map((family) => (
            <section key={family} className="flex flex-col gap-2">
              <h2 className="font-display text-2xl leading-[0.95]">{family}</h2>
              <ul className="flex flex-col gap-2">
                {shown
                  .filter((t) => t.kind === "trap" && t.family_name === family)
                  .map((t) => (
                    <li key={t.code}>
                      <a href={`/app/traps/${t.code}`} className="flex min-h-14 flex-col justify-center rounded-md border border-border bg-card px-4 py-3">
                        <span className="font-semibold">
                          {t.name}
                          {t.unreviewed && <span className="ml-2 text-xs font-normal text-muted-foreground">draft</span>}
                        </span>
                        <span className="text-sm text-muted-foreground">{t.one_liner}</span>
                      </a>
                    </li>
                  ))}
              </ul>
            </section>
          ))}
        </>
      )}
    </div>
  );
}
