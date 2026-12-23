// The Today view's work, messages and notices, from the assignments, learning loop and family
// modules. Each source answers for itself: one that fails is left out, never an error on screen.
import { registerTodaySource } from "./today.ts";
import { get } from "@/lib/api";
import { b3Api } from "@/lib/assignments";
import { noticesApi, noticeText, threadsApi } from "@/lib/family";
import { loopApi } from "@/lib/rasikh";
import { schoolsApi } from "@/lib/schools";
import { checksOpen, marking, openNotices, unreadMessages, workDue, type ToMark } from "@/lib/work-today";

const offline = () => typeof navigator !== "undefined" && !navigator.onLine;
const lang = () => (typeof document !== "undefined" ? document.documentElement.lang : "en");
/** Every answer that arrived; a class whose list fails does not hide the others. */
const arrived = <A>(results: PromiseSettledResult<A>[]) => results.flatMap((r) => (r.status === "fulfilled" ? [r.value] : []));

registerTodaySource({
  id: "b3.work",
  audience: ["pupil"],
  async load() {
    if (offline()) return [];
    const classes = (await schoolsApi.me()).pupil?.classes ?? [];
    const [work, checks] = await Promise.all([
      Promise.allSettled(classes.map((c) => b3Api.mine(c.id))),
      Promise.allSettled(classes.map((c) => loopApi.mine(c.id, "arabic"))),
    ]);
    return [...workDue(arrived(work).flat()), ...arrived(checks).flatMap(checksOpen)];
  },
});

registerTodaySource({
  id: "b3.toMark",
  audience: ["staff"],
  async load() {
    return offline() ? [] : marking(await get<ToMark[]>("/assignments/to-mark"));
  },
});

registerTodaySource({
  id: "b5.messages",
  audience: ["staff", "parent"],
  async load() {
    return offline() ? [] : unreadMessages(await threadsApi.mine());
  },
});

registerTodaySource({
  id: "b5.notices",
  audience: ["pupil", "parent"],
  async load() {
    if (offline()) return [];
    const me = await schoolsApi.me();
    const lists = me.pupil ? [await noticesApi.mine()] : arrived(await Promise.allSettled(me.children.map((c) => noticesApi.child(c.id))));
    return openNotices(lists.flat(), (n) => noticeText(n, lang()).title);
  },
});
