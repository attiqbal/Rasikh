"use client";

// The pupil's page on what comes after school (Rasikh WS6): STEM routes from Grade 9, and from
// Grade 11 (a school setting) their own readiness from supervised checks.

import { use, useEffect, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { Interests, OwnReadinessView, StemView } from "@/components/readiness";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { readinessApi, type OwnReadiness, type Stem } from "@/lib/readiness";

export default function MyReadiness({ params }: { params: Promise<{ cls: string }> }) {
  const { cls } = use(params);
  const t = useT();
  const [own, setOwn] = useState<OwnReadiness | null>(null);
  const [stem, setStem] = useState<Stem | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "failed">("loading");
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    // Each part has its own starting grade, so either may be closed (422) without the other.
    const closed = (e: unknown) => { if (e instanceof ApiError && e.status === 422) return null; throw e; };
    Promise.all([readinessApi.mine(cls).catch(closed), readinessApi.stem(cls).catch(closed)])
      .then(([o, s]) => { setOwn(o); setStem(s); setState("ready"); }, () => setState("failed"));
  }, [cls]);
  async function save(ids: string[]) {
    setError(null);
    try { await readinessApi.interests(cls, ids); setOwn(await readinessApi.mine(cls)); return true; }
    catch { setError(t("screens.saveFailed")); return false; }
  }
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("readiness.title")} intro={t("readiness.intro")} back={{ href: "/app/pupil", label: t("pathways.back") }} />
      <ErrorNote message={state === "failed" ? t("screens.loadFailed") : error} />
      {state === "loading" && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {state === "ready" && !own && !stem && <p>{t("readiness.later")}</p>}
      {own && <OwnReadinessView r={own} interests={<Interests cat={own.catalogue} chosen={own.interests.map((i) => i.pathway.id)} onSave={save} />} />}
      {stem && <StemView s={stem} />}
    </div>
  );
}
