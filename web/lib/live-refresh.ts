// In-app updates without reloading (item 21). A screen that shows live data (a pathway, Today)
// asks the server again every so often while the tab is visible, and at once when the person
// comes back to the tab. Nothing runs in a hidden tab, so a phone in a bag does no work, and
// nothing is pushed to the device: web push would need a school setting and consent first.

import { useEffect, useRef } from "react";

export const LIVE_REFRESH_MS = 60_000;

/** Whether a refresh is due: the tab is visible and the last one was at least `every` ago. */
export function refreshDue(visible: boolean, lastAt: number, now: number, every = LIVE_REFRESH_MS): boolean {
  return visible && now - lastAt >= every;
}

/** Calls `refresh` every `every` ms while the tab is visible, and when it becomes visible again
 * after at least that long. `refresh` should update state quietly (no loading spinner). */
export function useLiveRefresh(refresh: () => void, every = LIVE_REFRESH_MS): void {
  const fn = useRef(refresh);
  fn.current = refresh;
  useEffect(() => {
    let last = Date.now();
    const tick = () => {
      if (refreshDue(document.visibilityState === "visible", last, Date.now(), every)) {
        last = Date.now();
        fn.current();
      }
    };
    const id = window.setInterval(tick, Math.min(every, 15_000));
    document.addEventListener("visibilitychange", tick);
    return () => { window.clearInterval(id); document.removeEventListener("visibilitychange", tick); };
  }, [every]);
}
