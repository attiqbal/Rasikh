// Calls for the national demo API (kept apart from lib/national.ts so its helpers can be tested
// under plain node).

import { get } from "@/lib/api";
import type { Overview, RegionView, ReleaseHeader } from "@/lib/national";

const D = "/national/demo";
export const nationalDemo = {
  releases: () => get<{ releases: ReleaseHeader[] }>(`${D}/releases`),
  overview: (id: string, grade = 0) => get<Overview>(`${D}/releases/${id}?grade=${grade}`),
  region: (id: string, region: string, grade = 0) =>
    get<RegionView>(`${D}/releases/${id}/regions/${region}?grade=${grade}`),
};

