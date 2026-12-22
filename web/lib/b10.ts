// B10 (Rasikh 2031): the learner passport (Open Badges 3.0) and qualifying-exam preparation.
import { get } from "@/lib/api";

export type PassportBadge = {
  id: string;
  standard_code: string;
  name_ar: string | null;
  name_en: string | null;
  evidence_source: "teacher" | "supervised" | "oral" | "project";
  awarded_at: string;
};

export type PrepCourse = { exam_code: string; name_ar: string; name_en: string; student_profile_id: string };
export type MyPrep = { guidance_ar: string; guidance_en: string; courses: PrepCourse[] };

export const b10Api = {
  passport: async (pupil: string) =>
    (await get<{ badges: PassportBadge[] }>(`/interop/passport/${pupil}`)).badges,
  credentialUrl: (award: string) => `/api/v1/interop/badges/awards/${award}/credential`,
  myPrep: () => get<MyPrep>("/exam-prep/me"),
};
