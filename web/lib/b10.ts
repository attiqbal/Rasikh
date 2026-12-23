// B10 (Rasikh 2031): the learner passport (Open Badges 3.0) and qualifying-exam preparation.
import { api, get, newKey, post } from "@/lib/api";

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

export const SOURCES = ["supervised", "oral", "project", "teacher"] as const;
export type Achievement = { id: string; standard_code: string; name_ar: string | null; name_en: string | null };
export type ClassBadge = PassportBadge & { achievement_id: string };
export type ClassBadges = {
  organisation_id: string; name: string; enabled: boolean; can_withdraw: boolean;
  pupils: { pupil_id: string; name: string; badges: ClassBadge[] }[];
};
export type Exam = { code: string; name_ar: string; name_en: string; available: boolean };
export type ClassPrep = {
  guidance_ar: string; guidance_en: string;
  pupils: { pupil_id: string; name: string; enrolments: { id: string; exam_code: string }[] }[];
};
export type Platform = { id: string; name: string; issuer: string; client_id: string; deployment_ids: string[]; status: "active" | "disabled" };
export type PlatformIn = Pick<Platform, "name" | "issuer" | "client_id" | "deployment_ids"> & { auth_login_url: string; jwks_url: string };
export type LmsTool = { login_initiation_url: string; redirect_uri: string; target_link_uri: string; jwks_url: string };
export type Agent = { id: string; name: string; purpose: string; scopes: string[]; expires_at: string; revoked_at: string | null };
const I = "/interop";

export const b10Api = {
  achievements: (org: string) => get<{ enabled: boolean; achievements: Achievement[] }>(`${I}/schools/${org}/badges/achievements`),
  define: (org: string, body: { framework_code: string; standard_code: string; name_ar: string | null; name_en: string | null; criteria_ar: string | null; criteria_en: string | null }) =>
    post(`${I}/schools/${org}/badges/achievements`, body, newKey("badge")),
  classBadges: (cls: string) => get<ClassBadges>(`${I}/classes/${cls}/badges`),
  award: (achievement: string, pupil_id: string, evidence_source: string) =>
    post(`${I}/badges/achievements/${achievement}/awards`, { pupil_id, evidence_source }, newKey("award")),
  withdraw: (award: string, reason: string) => post(`${I}/badges/awards/${award}/revoke`, { reason }),
  exams: () => get<{ exams: Exam[] }>("/exam-prep/exams"),
  classPrep: (cls: string) => get<ClassPrep>(`/exam-prep/classes/${cls}`),
  enrol: (pupil_id: string, exam_code: string) => post("/exam-prep/enrolments", { pupil_id, exam_code }, newKey("prep")),
  endPrep: (id: string) => post(`/exam-prep/enrolments/${id}/end`),
  platforms: (org: string) => get<{ enabled: boolean; platforms: Platform[]; tool: LmsTool }>(`${I}/schools/${org}/lti/platforms`),
  addPlatform: (org: string, body: PlatformIn) => post(`${I}/schools/${org}/lti/platforms`, body, newKey("lms")),
  disablePlatform: (id: string) => post(`${I}/lti/platforms/${id}/disable`),
  links: (id: string) => get<{ links: { id: string; subject: string }[] }>(`${I}/lti/platforms/${id}/links`),
  unlink: (id: string) => api("DELETE", `${I}/lti/links/${id}`),
  agents: (org: string) => get<{ enabled: boolean; agents: Agent[] }>(`${I}/schools/${org}/agents`),
  addAgent: (org: string, body: { name: string; purpose: string; scopes: string[] }) => post<Agent & { token: string }>(`${I}/schools/${org}/agents`, body, newKey("agent")),
  revokeAgent: (id: string) => post(`${I}/agents/${id}/revoke`),
  agentCalls: (id: string) => get<{ calls: { route: string; status: number; at: string }[] }>(`${I}/agents/${id}/calls`),
  launch: (code: string) => post<{ status: "signed_in" | "sign_in_to_link"; path: string; csrf_token?: string }>(`${I}/lti/session`, { code }),
  linkLaunch: (code: string) => post<{ path: string }>(`${I}/lti/link`, { code }),
  passport: async (pupil: string) =>
    (await get<{ badges: PassportBadge[] }>(`/interop/passport/${pupil}`)).badges,
  credentialUrl: (award: string) => `/api/v1/interop/badges/awards/${award}/credential`,
  myPrep: () => get<MyPrep>("/exam-prep/me"),
};
