// B6 on the Today view: the welfare team sees open safeguarding concerns as one "concern" item
// per school (concerns show first, and even in quiet hours). Counts only: no pupil names, no
// categories, nothing anyone else could read over a shoulder.
import { registerTodaySource, type TodayItem } from "./today.ts";
import { schoolsApi } from "./schools.ts";
import { safeguardingApi } from "./safeguarding.ts";

registerTodaySource({
  id: "b6.queue",
  audience: ["staff"],
  async load(): Promise<TodayItem[]> {
    if (typeof navigator !== "undefined" && !navigator.onLine) return [];
    const me = await schoolsApi.me();
    const orgs = [...new Set(me.memberships.filter((m) => m.role === "welfare_team").map((m) => m.organisation_id))];
    const items: TodayItem[] = [];
    for (const org of orgs) {
      const { counts } = await safeguardingApi.summary(org);
      if (counts.open === 0) continue;
      items.push({
        id: `queue-${org}`, source: "b6", kind: "concern",
        titleKey: counts.overdue > 0 ? "b6.today.overdue" : "b6.today.open",
        titleVars: { open: counts.open, overdue: counts.overdue },
        href: `/app/school/safeguarding/${org}`, minutes: 5,
      });
    }
    return items;
  },
});
