// B1 on the Today view: today's lessons from the person's own timetable (teacher or pupil).
// Lessons on a two-week cycle say which week they belong to, because the school's current
// week is not known here. Offline or no timetable: nothing, never an error on screen.
import { ApiError } from "@/lib/api";
import { registerTodaySource } from "@/lib/today";
import { askSchoolMe } from "@/lib/school-me";
import { schoolYear } from "@/lib/schools";
import { timetableApi } from "@/lib/timetable";
import { lessonsToday } from "@/lib/b1-today";

registerTodaySource({
  id: "b1.lessons",
  audience: ["staff", "pupil"],
  async load() {
    if (typeof navigator !== "undefined" && !navigator.onLine) return [];
    const now = new Date();
    // Only teachers and pupils have a week of lessons; do not ask for leaders or the welfare team.
    const me = await askSchoolMe();
    if (me && !me.pupil && !me.memberships.some((m) => m.role === "teacher")) return [];
    try {
      const week = await timetableApi.me(schoolYear(now));
      const lang = typeof document !== "undefined" ? document.documentElement.lang : "en";
      return lessonsToday(week.lessons, now, lang, "/app/timetable");
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) return []; // no timetable of their own
      throw e;
    }
  },
});
