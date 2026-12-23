"use client";

// A pupil's own study profile (Rasikh WS9), shown to the pupil and, the same way, to their
// parent: study bands by standard, focus with reasons, and growth. A percentile appears only
// where the school has turned it on. Never a rank, never other pupils' results.

import { Card } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { Band, Note, StandardName, StudyAidNotes } from "@/components/rasikh";
import { camel, type OwnProfile } from "@/lib/rasikh";

export function OwnProfileCard({ profile }: { profile: OwnProfile }) {
  const t = useT();
  const g = profile.growth;
  const own = profile.audience === "pupil"; // a parent reads about their child, not about "you"
  return (
    <Card>
      <h3 className="mb-3 font-semibold text-heading">{t(own ? "rasikh.profile.myStudy" : "rasikh.profile.childStudy")}</h3>
      <div className="flex flex-col gap-4">
        {g.band_now !== null && (
          <p>
            {g.band_start !== null && g.band_start !== g.band_now
              ? t(own ? "rasikh.profile.movedBands" : "rasikh.profile.childMovedBands", { from: g.band_start, to: g.band_now })
              : t(own ? "rasikh.profile.bandNow" : "rasikh.profile.childBandNow", { band: g.band_now })}
            {g.percentile !== null && <span className="text-muted-foreground"> {t("rasikh.profile.percentile", { p: g.percentile })}</span>}
          </p>
        )}
        {profile.standards.length === 0 ? (
          <p className="text-muted-foreground">{t(own ? "rasikh.profile.noStudyYet" : "rasikh.profile.childNoStudyYet")}</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {profile.standards.map((s) => (
              <li key={s.standard_id} className="flex flex-wrap items-center justify-between gap-2">
                <StandardName labels={profile.labels} id={s.standard_id} />
                <span className="flex items-center gap-2">
                  <Band band={s.band} />
                  {s.early_estimate && <span className="text-xs text-muted-foreground">{t("rasikh.profile.early")}</span>}
                  {s.review_due && <span className="text-xs text-muted-foreground">{t("rasikh.profile.reviewDue")}</span>}
                </span>
              </li>
            ))}
          </ul>
        )}
        {profile.focus.length > 0 && (
          <div>
            <h4 className="font-semibold text-heading">{t("rasikh.pupil.focusTitle")}</h4>
            <ul className="flex flex-col gap-1">
              {profile.focus.map((f) => (
                <li key={f.standard_id}>
                  <StandardName labels={profile.labels} id={f.standard_id} />{" "}
                  <span className="text-sm text-muted-foreground">({t(`rasikh.reason.${camel(f.reason)}`)}{f.set_by === "teacher" ? `, ${t("rasikh.setByTeacher")}` : ""})</span>
                </li>
              ))}
            </ul>
          </div>
        )}
        <StudyAidNotes placeholder={profile.placeholder_note} local={profile.locally_configured} />
        <Note>{t("rasikh.profile.bandsExplained")}</Note>
      </div>
    </Card>
  );
}
