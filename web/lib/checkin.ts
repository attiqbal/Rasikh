// Calls for the wellbeing check-in. The server decides who is asked and who may read answers.
import { api, get, post, put } from "@/lib/api";

const W = "/wellbeing";
export type Question = "belonging" | "worry" | "sleep";
export type Answers = Partial<Record<Question, number | null>>;
export type Mine = { offered: boolean; due: boolean; questions: Question[]; teachers_see: boolean; keep_weeks: number };
export type Choice = { asked: boolean; granted: boolean; answered: boolean; needs_yes: boolean; keep_weeks: number };
export type Entry = { checkin_id: string; week: string; answers: Answers; wants_talk: boolean; look_in: string[]; followed_up_at: string | null; followed_up_by: string | null };
export type Row = { pupil_id: string; name: string; class: string; checkins: Entry[] };
export type View = { organisation_id: string; questions: Question[]; taking_part: number; not_taking_part: number; pupils: Row[] };

export const checkinApi = {
  mine: () => get<Mine>(`${W}/mine`),
  answer: (a: Answers, wants_talk: boolean, key: string) => post<{ wants_talk: boolean; told: boolean }>(`${W}/mine`, { ...a, wants_talk }, key),
  choice: (pupil: string) => get<Choice>(`${W}/children/${pupil}/choice`),
  choose: (pupil: string, granted: boolean) => put<Choice>(`${W}/children/${pupil}/choice`, { granted }),
  canRead: async (where: { class_id: string } | { org_id: string }) => (await get<{ can_read: boolean }>(`${W}/reader?${new URLSearchParams(where)}`)).can_read,
  forClass: (cls: string) => get<View>(`${W}/classes/${cls}`),
  forSchool: (org: string) => get<View>(`${W}/schools/${org}`),
  followedUp: (id: string) => api<void>("PUT", `${W}/checkins/${id}/followed-up`),
};
