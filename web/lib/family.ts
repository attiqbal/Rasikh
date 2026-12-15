// Shapes and calls for Rasikh 2031 B5: the family week summary, the weekly family message and
// the teacher's review of it. The server authorises every call; these pages only choose what to show.

import { get, newKey, post } from "@/lib/api";

export type Tip = { key: string; ar: string; en: string };
export type LabelledStandard = { standard_id: string; code?: string; text_ar?: string; text_en?: string | null };
export type Weekly = {
  id: string; pupil_id: string; subject: string; week_start: string;
  worked_on: LabelledStandard[]; next_steps: LabelledStandard[]; tip: Tip | null;
  note_ar: string | null; note_en: string | null; note_translated_by_ai: boolean;
  status?: "draft" | "approved" | "sent" | "skipped"; pupil_name?: string | null;
};
export type FamilyWeek = {
  pupil_id: string; pupil_name: string | null; week_start: string;
  weekly_message: Weekly | null;
  portfolio: { added_this_week: number; latest: { id: string; kind: string; area?: string; caption: string | null }[] };
  notices_unread: number; notices_to_acknowledge: number; messages_unread: number;
};
export type ClassWeek = { class_id: string; subject: string; week_start: string; send_day: string; tips: Tip[]; messages: Weekly[] };

const F = "/family";
export const familyApi = {
  week: (pupil: string) => get<FamilyWeek>(`${F}/children/${pupil}/week`),
  openWeekly: (id: string) => post<Weekly>(`${F}/weekly/${id}/open`, undefined, newKey("wk-open")),
  classWeek: (cls: string, subject: string) => get<ClassWeek>(`${F}/classes/${cls}/weekly?subject=${encodeURIComponent(subject)}`),
  build: (cls: string, subject: string) => post<ClassWeek>(`${F}/classes/${cls}/weekly/build?subject=${encodeURIComponent(subject)}`, undefined, newKey("wk-build")),
  approve: (cls: string, ids: string[]) => post<{ approved: number }>(`${F}/classes/${cls}/weekly/approve`, { message_ids: ids }, newKey("wk-approve")),
  skip: (id: string) => post<Weekly>(`${F}/weekly/${id}/skip`, { reason: "teacher_choice" }, newKey("wk-skip")),
};

export const SUBJECTS = ["arabic", "english", "maths", "science", "computing"] as const;
