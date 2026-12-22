// Shapes and calls for Rasikh 2031 B5: the family week summary, the weekly family message and
// the teacher's review of it. The server authorises every call; these pages only choose what to show.

import { ApiError, api, csrf, get, newKey, post, put } from "@/lib/api";

export type Tip = { key: string; ar: string; en: string };
export type LabelledStandard = { standard_id: string; code?: string; text_ar?: string; text_en?: string | null };
export type Weekly = {
  id: string; pupil_id: string; subject: string; week_start: string;
  worked_on: LabelledStandard[]; next_steps: LabelledStandard[]; tip: Tip | null;
  note_ar: string | null; note_en: string | null; note_translated_by_ai: boolean;
  status?: "draft" | "approved" | "sent" | "skipped"; pupil_name?: string | null;
};
export type Reach = {
  week_start: string; pupils: number; families_linked: number; families_reached: number;
  reach_share: number | null; gate_share: number;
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
  editWeekly: (id: string, body: { worked_on: string[]; next_steps: string[]; tip_key: string | null; note: string | null; note_other: string | null }) =>
    put<Weekly>(`${F}/weekly/${id}`, body),
  translateWeekly: (id: string) => post<Weekly>(`${F}/weekly/${id}/translation-draft`, undefined, newKey("wk-tr")),
  reach: (cls: string) => get<Reach>(`${F}/classes/${cls}/weekly/reach`),
  skip: (id: string) => post<Weekly>(`${F}/weekly/${id}/skip`, { reason: "teacher_choice" }, newKey("wk-skip")),
};

export const SUBJECTS = ["arabic", "english", "maths", "science", "computing"] as const;

// ---- parents linked to pupils (WS3) ----------------------------------------------------------

export type ParentLink = { id: string; pupil_id: string; parent_id: string; email: string };
export const linksApi = {
  forClass: (cls: string) => get<{ links: ParentLink[] }>(`/schools/classes/${cls}/parent-links`),
  add: (org: string, email: string, pupil: string) => put<{ link_id: string }>(`/schools/orgs/${org}/parent-links`, { email, pupil_id: pupil }),
  remove: (org: string, link: string) => api("DELETE", `/schools/orgs/${org}/parent-links/${link}`),
};

// ---- notifications ---------------------------------------------------------------------------

export type Notification = { id: string; template: string; data: Record<string, string | number | boolean | null>; urgency: string; at: string; read: boolean };
export const notificationsApi = {
  list: () => get<{ unread: number; items: Notification[] }>(`${F}/notifications`),
  read: (id: string) => post(`${F}/notifications/${id}/read`),
};

// ---- notices ---------------------------------------------------------------------------------

export type Audience = "families" | "parents" | "pupils" | "staff";
export type Notice = {
  id: string; class_id: string | null; audience: Audience;
  title_ar: string | null; body_ar: string | null; title_en: string | null; body_en: string | null;
  needs_ack: boolean; urgent: boolean; published_at: string; read: boolean; acknowledged: boolean; can_manage?: boolean;
};
export type NoticeIn = {
  organisation_id: string; class_id: string | null; audience: Audience;
  title_ar: string | null; body_ar: string | null; title_en: string | null; body_en: string | null; needs_ack: boolean; urgent: boolean;
};
export const noticesApi = {
  school: (org: string) => get<Notice[]>(`${F}/schools/${org}/notices`),
  child: (pupil: string) => get<Notice[]>(`${F}/children/${pupil}/notices`),
  mine: () => get<Notice[]>(`${F}/me/notices`),
  publish: (body: NoticeIn, key: string) => post<Notice>(`${F}/notices`, body, key),
  open: (id: string, acknowledge: boolean, pupil: string | null) => post<Notice>(`${F}/notices/${id}/open`, { acknowledge, pupil_id: pupil }),
  reach: (id: string) => get<{ parents_expected: number | null; read: number; acknowledged: number | null }>(`${F}/notices/${id}/reach`),
  withdraw: (id: string) => post<Notice>(`${F}/notices/${id}/withdraw`),
};

/** A notice in the reader's language, or in the one it was written in. */
export function noticeText(n: Notice, locale: string): { title: string; body: string; lang: "ar" | "en" } {
  const ar = locale === "ar" ? n.title_ar !== null : n.title_en === null;
  return ar ? { title: n.title_ar ?? "", body: n.body_ar ?? "", lang: "ar" } : { title: n.title_en ?? "", body: n.body_en ?? "", lang: "en" };
}

// ---- messages between a parent and a member of staff ------------------------------------------

export type Thread = {
  id: string; pupil_id: string; parent_id: string; staff_id: string; topic: string; status: "open" | "closed"; created_at: string;
  pupil_name: string | null; staff_label: string | null; parent_label: string | null; unread?: number; mine_as?: "parent" | "staff";
};
export type Message = {
  id: string; from: "parent" | "staff"; mine: boolean; body: string; voice_note: boolean;
  translation: string | null; translation_language: "ar" | "en" | null; translation_kind: string | null;
  sent_at: string; delivered: boolean; deliver_at: string; read: boolean | null;
};
export type OpenThread = Thread & { viewer: "parent" | "staff" | "leader"; reply_within_school_days: number; messages: Message[] };
export const threadsApi = {
  mine: () => get<Thread[]>(`${F}/threads`),
  school: (org: string) => get<Thread[]>(`${F}/schools/${org}/threads`),
  open: (id: string) => get<OpenThread>(`${F}/threads/${id}`),
  contacts: (pupil: string) => get<{ staff_id: string; label: string | null }[]>(`${F}/children/${pupil}/contacts`),
  start: (body: { pupil_id: string; other_id: string; topic: string; body: string }, key: string) => post<OpenThread>(`${F}/threads`, body, key),
  send: (id: string, body: { body: string; translation?: string | null; voice_file_id?: string | null }, key: string) => post<Message>(`${F}/threads/${id}/messages`, body, key),
  close: (id: string) => post<Thread>(`${F}/threads/${id}/close`),
  report: (message: string) => post(`${F}/messages/${message}/report`),
  translate: (message: string) => post<Message>(`${F}/messages/${message}/translate`),
  draftTranslation: (id: string, text: string) => post<{ language: "ar" | "en"; text: string }>(`${F}/threads/${id}/translation-draft`, { text }),
  voiceUrl: (message: string) => get<{ url: string }>(`${F}/messages/${message}/voice`),
  uploadVoice: (id: string, audio: Blob) => upload<{ voice_file_id: string }>(`${F}/threads/${id}/voice`, audio),
};

// ---- the portfolio ----------------------------------------------------------------------------

export const PORTFOLIO_KINDS = ["note", "photo", "document", "audio", "video"] as const;
export const PORTFOLIO_AREAS = ["learning", "activity", "sport", "community_service", "arts"] as const;
export type PortfolioItem = {
  id: string; kind: (typeof PORTFOLIO_KINDS)[number]; area: string; caption: string | null; caption_language: "ar" | "en" | null;
  teacher_comment: string | null; file_url: string | null; added_by: "teacher" | "pupil"; created_at: string;
  status?: "pending" | "published" | "hidden"; share_with_family?: boolean; waiting?: boolean; pupil_id?: string;
  family_notes: { body: string; at: string }[];
};
export type Portfolio = { /** A pupil: whether the school lets them add their own work. */ can_add?: boolean; media_consent?: "given" | "withdrawn" | "none"; items: PortfolioItem[] };
export type NewItem = { kind: string; area: string; file_id: string | null; caption: string | null; caption_language: "ar" | "en" | null; share_with_family: boolean };

const base = (cls: string, pupil: string | null) => (pupil ? `${F}/classes/${cls}/pupils/${pupil}/portfolio` : `${F}/me/classes/${cls}/portfolio`);
export const portfolioApi = {
  /** `pupil` null: the signed-in pupil's own portfolio. */
  list: (cls: string, pupil: string | null) => get<Portfolio>(base(cls, pupil)),
  add: (cls: string, pupil: string | null, item: NewItem, key: string) => post<{ id: string; status: string }>(base(cls, pupil), item, key),
  upload: (cls: string, pupil: string | null, kind: string, file: Blob) => upload<{ file_id: string }>(`${base(cls, pupil)}/files?kind=${kind}`, file),
  pending: (cls: string) => get<PortfolioItem[]>(`${F}/classes/${cls}/portfolio/pending`),
  review: (item: string, publish: boolean, comment: string | null) => post(`${F}/portfolio/${item}/review`, { publish, teacher_comment: comment }),
  child: (pupil: string) => get<Portfolio>(`${F}/children/${pupil}/portfolio`),
  consent: (pupil: string, give: boolean) => post<{ media_consent: string }>(`${F}/children/${pupil}/media-consent`, { give }),
  note: (item: string, body: string, key: string) => post(`${F}/portfolio/${item}/notes`, { body }, key),
};

// ---- anonymous surveys ------------------------------------------------------------------------

export type SurveyForm = {
  id: string; audience: "pupils" | "parents"; closes_at: string;
  scale: { value: number; ar: string; en: string }[]; items: { key: string; ar: string; en: string }[];
};
export type SurveyResult = {
  id: string; audience: "pupils" | "parents"; opens_at: string; closes_at: string; answered: number; min_group: number;
  items: { key: string; ar: string; en: string; counts: Record<string, number>; agree_share: number | null }[] | null;
};
export const surveysApi = {
  mine: () => get<SurveyForm[]>(`${F}/me/surveys`),
  answer: (id: string, answers: Record<string, number>) => post<{ recorded: boolean }>(`${F}/me/surveys/${id}/answers`, { answers }),
  results: (org: string) => get<SurveyResult[]>(`${F}/schools/${org}/surveys`),
  open: (org: string, body: { audience: string; opens_at: string; closes_at: string }, key: string) => post<SurveyForm>(`${F}/schools/${org}/surveys`, body, key),
  consentState: (pupil: string) => get<{ needed: boolean; consent: "give" | "withdraw" | null }>(`${F}/children/${pupil}/survey-consent`),
  consent: (pupil: string, give: boolean) => post<{ consent: string }>(`${F}/children/${pupil}/survey-consent`, { give }),
};

/** A file goes up as the raw request body with its own Content-Type (the server takes no forms). */
export async function upload<T>(path: string, file: Blob): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": file.type.split(";")[0] || "application/octet-stream" };
  const token = csrf.get();
  if (token) headers["X-CSRF-Token"] = token;
  const res = await fetch(`/api/v1${path}`, { method: "POST", headers, credentials: "same-origin", body: file });
  const data = await res.json().catch(() => undefined);
  if (!res.ok) throw new ApiError(res.status, data?.detail ?? "Something went wrong.");
  return data as T;
}
