"use client";
// Who the signed-in person is at school, asked once per page and shared by the header, the tab
// bar, the account menu and the start page, so one screen never makes the same call four times.
import { useEffect, useState } from "react";
import { schoolsApi, type SchoolsMe } from "./schools";

let asked: Promise<SchoolsMe | null> | null = null;

/** Forget the answer, for example after a parent's consent changed it. */
export function forgetSchoolMe() {
  asked = null;
}

/** undefined while asking, null when the server cannot say. */
export function useSchoolMe(): SchoolsMe | null | undefined {
  const [me, setMe] = useState<SchoolsMe | null | undefined>(undefined);
  useEffect(() => {
    let live = true;
    asked ??= schoolsApi.me().catch(() => {
      asked = null; // try again on the next screen
      return null;
    });
    void asked.then((m) => { if (live) setMe(m); });
    return () => { live = false; };
  }, []);
  return me;
}
