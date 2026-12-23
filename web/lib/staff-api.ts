// Calls only Rasikh staff may make: setting up authorities and schools, the permits that allow
// children's data, and the breach register. The server checks the account on every one.

import { get, newKey, post, put } from "@/lib/api";

export type Authority = { id: string; level: "nation" | "region"; kind: "nation" | "region" | "group"; name: string; name_ar: string | null; parent_id: string | null; admins: string[] };
export type StaffSchool = {
  id: string; name: string; name_ar: string | null; nation_id: string | null; region_id: string | null;
  curriculum_type: string; voucher: boolean; data_controller: string; admins: string[];
};
export type Directory = { authorities: Authority[]; schools: StaffSchool[] };
export type Permit = {
  id: string; reference: string; holder: string; categories: string; granted_on: string; expires_on: string | null;
  authority_id: string | null; organisation_id: string | null; revoked: boolean;
};
export type Breach = {
  id: string; discovered_at: string; deadline: string; severity: "low" | "medium" | "high"; status: "open" | "contained" | "closed";
  serious_harm_likely: boolean | null; controllers_told_at: string | null; ncsa_notified_at: string | null; people_notified_at: string | null; summary: string;
};
export type BreachStep = "controllers_told" | "ncsa_notified" | "people_notified" | "contained" | "closed";
export const CURRICULA = ["national", "british", "american", "ib", "indian", "french", "other"] as const;

const S = "/schools";
export const staffApi = {
  directory: () => get<Directory>(`${S}/admin/directory`),
  addAuthority: (body: { level: string; kind: string; name: string; name_ar: string | null; parent_id: string | null }, key: string) => post(`${S}/admin/authorities`, body, key),
  addAuthorityAdmin: (id: string, email: string) => put(`${S}/admin/authorities/${id}/admins`, { email }),
  addSchool: (body: { name: string; name_ar: string | null; nation_id: string; region_id: string | null; curriculum_type: string; voucher: boolean; controller_name: string }, key: string) =>
    post(`${S}/admin/organisations`, body, key),
  changeSchool: (id: string, body: { region_id: string | null; clear_region: boolean; curriculum_type: string; voucher: boolean }) => put(`${S}/admin/organisations/${id}/reference`, body),
  addSchoolAdmin: (id: string, email: string) => put(`${S}/orgs/${id}/staff`, { email, role: "school_admin" }),
  permits: () => get<{ permits: Permit[] }>("/privacy/permits"),
  addPermit: (body: { reference: string; holder: string; granted_on: string; expires_on: string | null; authority_id: string | null; organisation_id: string | null }, key: string) =>
    post("/privacy/permits", body, key),
  revokePermit: (id: string, reason: string) => post(`/privacy/permits/${id}/revoke`, { reason }),
  breaches: () => get<{ breaches: Breach[]; needing_action: { breach: string; missing: string[]; past_deadline: boolean }[] }>("/privacy/breaches"),
  openBreach: (body: { discovered_at: string; summary: string; data_categories: string; organisations: string[]; severity: string; people_affected: number | null }, key: string) =>
    post("/privacy/breaches", body, key),
  assess: (id: string, serious_harm_likely: boolean, assessment: string) => post(`/privacy/breaches/${id}/assess`, { serious_harm_likely, assessment }),
  step: (id: string, step: BreachStep, reference: string | null) => post(`/privacy/breaches/${id}/step`, { step, reference }),
};
/** One key per form, kept until the form is saved, so a second press never makes a second record. */
export const formKey = () => newKey("staff");
