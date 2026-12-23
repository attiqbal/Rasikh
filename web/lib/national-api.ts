// Calls for the national view (kept apart from lib/national.ts so its helpers can be tested under
// plain node): the open synthetic demo, and an authority's own releases.

import { get, post } from "@/lib/api";
import type { Figure, Overview, RegionView, ReleaseHeader } from "@/lib/national";

const calls = (base: string) => ({
  releases: () => get<{ releases: ReleaseHeader[] }>(`${base}/releases`),
  overview: (id: string, grade = 0) => get<Overview>(`${base}/releases/${id}?grade=${grade}`),
  region: (id: string, region: string, grade = 0) => get<RegionView>(`${base}/releases/${id}/regions/${region}?grade=${grade}`),
});
export type NationalCalls = ReturnType<typeof calls>;
export const nationalDemo: NationalCalls = calls("/national/demo");
export const nationalReal: NationalCalls = calls("/national");
export const takeRelease = (body: { nation_id: string; subject: string; school_year: number; period_seq: number; client_key: string }) =>
  post<{ id: string; version: number }>("/national/releases", body);
/** For a school's leaders: the country, schools with the same curriculum and their own region. */
export const benchmark = (org: string, subject: string, year: number, period: number) =>
  get<{ release: ReleaseHeader; figures: Figure[] }>(`/national/benchmark/${org}?subject=${subject}&school_year=${year}&period_seq=${period}`);
