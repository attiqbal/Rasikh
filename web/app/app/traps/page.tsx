"use client";

import { useEffect, useState } from "react";
import { ApiError, get, type TrapSummary } from "@/lib/api";
import { PageTitle } from "@/components/app-nav";
import { studentHref, useCurrentStudent } from "@/lib/current-student";
import { Card, ErrorNote } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { sectionName } from "@/lib/sections";

const SECTIONS = ["reading_writing", "math"] as const;

// The trap library: every trap a wrong answer can set, grouped so students can browse by kind.
export default function TrapLibrary() {
  const student = useCurrentStudent();
  const t = useT();
  const [list, setList] = useState<TrapSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [section, setSection] = useState<"reading_writing" | "math">("reading_writing");

  useEffect(() => {
    get<{ traps: TrapSummary[] }>("/traps")
      .then((r) => setList(r.traps))
      .catch((e) => setError(e instanceof ApiError ? e.message : t("trapGuide.loadFailed")));
  }, [t]);

  if (error) return <ErrorNote message={error} />;
  if (!list) return <p>{t("common.loading")}</p>;
  const shown = list.filter((x) => x.section === section);
  const routine = shown.find((x) => x.kind === "routine");
  const families = Array.from(new Set(shown.filter((x) => x.kind === "trap").map((x) => x.family_name)));
  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: t("nav.learn"), href: studentHref(student, "/lessons", "/app/learn") }} title={t("learn.trapGuide")}>
        {t("trapGuide.intro")}
      </PageTitle>
      {list.length === 0 ? (
        <Card>{t("trapGuide.reviewing")}</Card>
      ) : (
        <>
          <div role="tablist" aria-label={t("hub.section")} className="flex gap-2">
            {SECTIONS.map((s) => (
              <button
                key={s}
                role="tab"
                aria-selected={section === s}
                onClick={() => setSection(s)}
                className={`min-h-11 flex-1 rounded-md border-2 px-3 font-semibold ${section === s ? "border-primary bg-muted" : "border-border bg-card"}`}
              >
                {sectionName(s, t)}
              </button>
            ))}
          </div>
          {routine && (
            <a href={`/app/traps/${routine.code}`} className="block">
              <Card className="border-primary">
                <p className="text-sm font-semibold text-primary">{t("trapGuide.startHere")}</p>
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
                  .filter((x) => x.kind === "trap" && x.family_name === family)
                  .map((x) => (
                    <li key={x.code}>
                      <a href={`/app/traps/${x.code}`} className="flex min-h-14 flex-col justify-center rounded-md border border-border bg-card px-4 py-3">
                        <span className="font-semibold">
                          {x.name}
                          {x.unreviewed && <span className="ms-2 text-xs font-normal text-muted-foreground">{t("trapGuide.draft")}</span>}
                        </span>
                        <span className="text-sm text-muted-foreground">{x.one_liner}</span>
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
