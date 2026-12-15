// Privacy view and school compliance status (Rasikh 2031, B0). The server decides who may see
// a pupil (a linked parent or the school's leaders); anything else is a 404.

import { get } from "@/lib/api";

export type SeenBy = { role: string; what: string; first_at: string; last_at: string; times: number; you: boolean };
export type PrivacyView = {
  pupil: { id: string; display_name: string; consent_status: string };
  controller: string | null;
  processor: string;
  stored_in: { ar: string; en: string };
  held: Record<string, number>;
  seen_by: SeenBy[];
  seen_window_days: number;
  requests: { kind: string; reason: string; at: string }[];
};
export type Check = { key: string; status: "ok" | "todo" | "blocked"; detail: Record<string, unknown> | null };
export type SchoolStatus = { organisation_id: string; controller: string; checks: Check[]; at: string };

export const privacyApi = {
  view: (pupil: string) => get<PrivacyView>(`/privacy/pupils/${pupil}/view`),
  exportUrl: (pupil: string) => `/api/v1/privacy/pupils/${pupil}/export`,
  status: (org: string) => get<SchoolStatus>(`/privacy/schools/${org}/status`),
};

export { camelKey, heldByKind } from "@/lib/privacy-kinds";
