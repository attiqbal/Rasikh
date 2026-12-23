"use client";
// Small pieces the support screens share: choosing one pupil of the school, and refusals in the
// reader's language where the server gave a reason we know.

import { ErrorNote } from "@/components/ui";
import { Select } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { schoolPupils } from "@/lib/support";
import { useLoad } from "@/lib/use-load";

const KNOWN = new Set([
  "no_parent_consent", "sections_missing", "not_voucher", "ministry_approves", "wrong_role", "not_staff",
  "case_closed", "already_exempt", "reference", "named_in_case", "investigation_needed",
  "not_welfare", "already_officer", "future_date", "name_needed", "ended",
]);

export function useSaySupport() {
  const t = useT();
  return (e: unknown): string => {
    if (!(e instanceof ApiError)) return t("screens.saveFailed");
    if (e.code && KNOWN.has(e.code)) return t(`support.err.${camel(e.code)}`);
    return e.message;
  };
}

/** One pupil of the school, grouped by class. For the welfare team, leaders and admins. */
export function PupilSelect({ org, value, onChange }: { org: string; value: string; onChange: (id: string) => void }) {
  const t = useT();
  const { data, error } = useLoad(() => schoolPupils(org), [org]);
  if (!data) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  if (data.length === 0) return <p className="text-muted-foreground">{t("support.noPupils")}</p>;
  const classes = [...new Set(data.map((p) => p.class))];
  return (
    <Select label={t("support.pupil")} value={value} required onChange={(e) => onChange(e.target.value)}>
      <option value="">{t("support.choosePupil")}</option>
      {classes.map((c) => (
        <optgroup key={c} label={c}>
          {data.filter((p) => p.class === c).map((p) => <option key={p.pupil_id} value={p.pupil_id}>{p.name}</option>)}
        </optgroup>
      ))}
    </Select>
  );
}
