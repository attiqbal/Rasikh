"use client";

import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import type { Me, Student } from "./api";
import { useMe } from "./session";

const KEY = "examutor.student";

/**
 * The student whose area the guardian is in: the one in the address (/app/s/<id>/...), else the
 * one they last opened on this device, else the account holder's own profile on a learner
 * account, else the only student with consent. Null when there are several and none was opened. Pages without a student in the address (a practice set, a
 * mock report, the trap guide) use it to link back into the right student's area.
 */
export function useCurrentStudent(): Student | null {
  const { me } = useMe();
  const path = usePathname();
  const ready = me.students.filter((s) => s.consents.guardian_consent);
  const fromPath = path.match(/^\/app\/s\/([^/]+)/)?.[1] ?? null;
  const [stored, setStored] = useState<string | null>(null);
  useEffect(() => {
    try {
      if (fromPath) localStorage.setItem(KEY, fromPath);
      else setStored(localStorage.getItem(KEY));
    } catch {
      // Storage can be blocked (private mode); the fallbacks below still work.
    }
  }, [fromPath]);
  const id = fromPath ?? stored;
  const own = me.account_type === "learner" ? ready.find((s) => s.is_self || s.signs_in_here) : undefined;
  return ready.find((s) => s.id === id) ?? own ?? (ready.length === 1 ? ready[0] : null);
}

/** Where a student's area page lives, or the chooser page that asks which student. */
export function studentHref(student: Student | null, sub: string, chooser: string): string {
  return student ? `/app/s/${student.id}${sub}` : chooser;
}

/** Where to land after sign-in: a learner's (or invited child's) own Today page, otherwise the
 * family dashboard. */
export function homeFor(me: Me | null): string {
  const own = me?.students.find((s) => (s.is_self || s.signs_in_here) && s.consents.guardian_consent);
  return me?.account_type === "learner" && own ? `/app/s/${own.id}` : "/app";
}
