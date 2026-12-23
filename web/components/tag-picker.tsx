"use client";

// The national curriculum competencies and the AI and data strand a lesson or resource teaches
// (Rasikh B2). Labels for teaching material, never scores for pupils.

import { useEffect, useState } from "react";
import { Tick } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { libraryApi, type TagGroup } from "@/lib/lessons";

const MAX_TAGS = 10;

export function TagPicker({ chosen, onChange }: { chosen: string[]; onChange: (codes: string[]) => void }) {
  const t = useT();
  const locale = useLocale();
  const [groups, setGroups] = useState<TagGroup[]>([]);
  useEffect(() => { libraryApi.tags().then((r) => setGroups(r.groups), () => setGroups([])); }, []);
  const names = groups.flatMap((g) => g.tags).filter((x) => chosen.includes(x.code)).map((x) => (locale === "en" ? x.en : x.ar));
  return (
    <details>
      <summary className="min-h-11 cursor-pointer py-2 font-semibold text-heading">
        {t("b2.tags.title")} <span className="text-sm font-normal text-muted-foreground">{names.join(t("common.listJoin")) || t("b2.tags.none")}</span>
      </summary>
      <p className="text-sm text-muted-foreground">{t("b2.tags.intro", { n: MAX_TAGS })}</p>
      {groups.map((g) => (
        <fieldset key={g.code} className="mt-3">
          <legend className="text-sm font-medium text-heading">{locale === "en" ? g.title.en : g.title.ar}</legend>
          <div className="grid gap-x-6 sm:grid-cols-2">
            {g.tags.map((x) => (
              <Tick key={x.code} label={locale === "en" ? x.en : x.ar} checked={chosen.includes(x.code)} disabled={!chosen.includes(x.code) && chosen.length >= MAX_TAGS}
                onChange={(on) => onChange(on ? [...chosen, x.code] : chosen.filter((c) => c !== x.code))} />
            ))}
          </div>
        </fieldset>
      ))}
    </details>
  );
}
