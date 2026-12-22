// Rasikh 2031 B9: explained early-warning flags and the class pulse, for a class's staff only.
// A flag is a prompt to look and talk, never a label or a rank: it lists plain reasons and waits
// for a member of staff to record what they did. The pulse counts wrong answers in a lesson's
// practice as they come in, so the teacher can reteach now. Neither uses AI.
import { get, newKey, post } from "@/lib/api";

const E = "/early-warning"; // the client adds /api/v1

import type { Reason } from "@/lib/early-warning-text";

export { inRosterOrder, reasonText, type Reason } from "@/lib/early-warning-text";

export const FOLLOW_UPS = ["talked_with_pupil", "contacted_family", "adjusted_teaching", "referred_welfare", "no_action_needed"] as const;
export type FollowUpAction = (typeof FOLLOW_UPS)[number];

export type Flag = {
  id: string; pupil_id: string; week_start: string; rules_version: string; reasons: Reason[];
  status: "open" | "followed_up"; raised_at: string;
  follow_ups: { action: FollowUpAction; note: string | null; by: string; at: string }[];
};
export type EwStatus = { enabled: boolean; rules_version: string; pulse_version: string };
export type PulseSource = { id: string; kind: string; subject: string; opens_at: string; closes_at: string };
export type PulseQuestion = {
  question_ref: string; order: number; answered: number; wrong: number; reteach: boolean;
  top_wrong: { answer: string; count: number; label: string | null; pupil_ids: string[] } | null;
};
export type Pulse = { version: string; questions: PulseQuestion[]; reteach_count: number };

export const ewApi = {
  status: (cls: string) => get<EwStatus>(`${E}/classes/${cls}/status`),
  flags: (cls: string, closed = false) => get<Flag[]>(`${E}/classes/${cls}?include_closed=${closed}`),
  run: (cls: string) => post<Flag[]>(`${E}/classes/${cls}/run`),
  followUp: (flag: string, action: FollowUpAction, note: string) =>
    post<{ action: string }>(`${E}/flags/${flag}/follow-ups`, { action, note: note || null }, newKey("follow-up")),
  sources: (cls: string) => get<PulseSource[]>(`${E}/classes/${cls}/pulse-sources`),
  pulse: (cls: string, source: string, minutes: number, lang: "ar" | "en") =>
    get<Pulse>(`${E}/classes/${cls}/pulse/${source}?minutes=${minutes}&language=${lang}`),
};
