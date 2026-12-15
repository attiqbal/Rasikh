"use client";

// The class's AI (Rasikh 2031 B9, decision D4), for its teachers and the school's leaders: each
// pupil AI feature, whether it is on for this class and why not, and the teacher's own switch.
// AI reaches a class only once its teacher says yes; the authority and school can still keep it
// off. Usage is counts only, never a pupil's name.

import { useCallback, useEffect, useState } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { LiveStatus, Segmented } from "@/components/ui/primitives";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { aiApi, camelKey, CLASS_AI_FEATURES, type AiUsage, type ClassAi, type ClassAiFeature } from "@/lib/ai";

export function AiSection({ classId }: { classId: string }) {
  const t = useT();
  const [view, setView] = useState<ClassAi | null>(null);
  const [usage, setUsage] = useState<AiUsage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const load = useCallback(async () => {
    try { setView(await aiApi.klass(classId)); } catch { setError(t("rasikh.loadFailed")); }
    aiApi.usage(classId).then(setUsage, () => setUsage(null));
  }, [classId, t]);
  useEffect(() => { void load(); }, [load]);

  async function set(feature: ClassAiFeature, allowed: boolean) {
    setError(null);
    try {
      await aiApi.setControl(classId, feature, allowed);
      setStatus(t(allowed ? "b9.allowedNow" : "b9.restrictedNow", { feature: t(`b9.feature.${camelKey(feature)}`) }));
      await load();
    } catch (e) { setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed")); }
  }

  return (
    <section aria-labelledby="class-ai" className="flex flex-col gap-3">
      <h2 id="class-ai" className="text-2xl font-semibold text-heading">{t("b9.title")}</h2>
      <p className="text-sm text-muted-foreground">{t("b9.intro")}</p>
      <ErrorNote message={error} />
      <LiveStatus>{status}</LiveStatus>
      {!view ? <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <Card>
          {view.below_min_grade && <p className="mb-3 text-sm">{t("b9.belowMinGrade", { grade: view.grade, min: view.min_grade })}</p>}
          <ul className="flex flex-col gap-4">
            {CLASS_AI_FEATURES.map((f) => {
              const s = view.features[f];
              if (!s) return null;
              const name = t(`b9.feature.${camelKey(f)}`);
              return (
                <li key={f} className="flex flex-wrap items-center justify-between gap-3">
                  <span className="flex flex-col">
                    <span className="font-semibold text-heading">{name}</span>
                    <span className="text-sm text-muted-foreground">
                      {s.available ? t("b9.onForClass") : t(`b9.reason.${camelKey(s.reason ?? "notAvailable")}`)}
                    </span>
                  </span>
                  <Segmented
                    label={t("b9.switchLabel", { feature: name })}
                    value={s.teacher_allowed ? "allow" : "restrict"}
                    options={[{ value: "restrict", label: t("b9.restrict") }, { value: "allow", label: t("b9.allow") }]}
                    onChange={(v) => { if ((v === "allow") !== Boolean(s.teacher_allowed)) void set(f, v === "allow"); }}
                  />
                </li>
              );
            })}
          </ul>
          {view.parent_consent_needed && <p className="mt-3 text-xs text-muted-foreground">{t("b9.parentConsent")}</p>}
        </Card>
      )}
      {usage && (
        <Card>
          <h3 className="mb-2 font-semibold text-heading">{t(usage.scope === "school" ? "b9.usageSchool" : "b9.usageClass")}</h3>
          <ul className="text-sm">
            <li>{t("b9.usageLine", { feature: t("b9.feature.taskTutor"), n: usage.task_tutor.calls })}</li>
            <li>{t("b9.usageLine", { feature: t("b9.feature.askLesson"), n: usage.ask_lesson.calls })}</li>
            <li>{t("b9.usageLine", { feature: t("b9.feature.copilot"), n: usage.copilot.calls })}</li>
            <li>{t("b9.draftsLine", { used: usage.copilot_drafts.used, light: usage.copilot_drafts.light_edits })}</li>
          </ul>
        </Card>
      )}
    </section>
  );
}
