"use client";

import { createContext, useContext, useEffect, useMemo, type ReactNode } from "react";
import { usePathname } from "next/navigation";
import type { LearningPath } from "@/lib/catalogue";
import { useCurrentStudent } from "@/lib/current-student";
import { courseInfo, DEFAULT_COURSE, examOfPath, examQuery, pathFor, resolveCourse, type CourseInfo } from "@/lib/courses";

// The course (exam) the signed-in pages are showing for the current student. A student can have
// several courses (Digital SAT, GRE, GMAT); the account menu switches between them and the choice
// is remembered on this device. Pages read it with useCourse() and name it in their API calls.

export type Course = CourseInfo & {
  /** The course's learning path: subjects, units and skills in teaching order. */
  path: LearningPath;
  /** "?exam=gre" for GET calls; empty for the SAT. */
  q: string;
  /** Every course the current student has. */
  enrolled: string[];
};

const make = (exam: string, enrolled: string[]): Course => ({ ...courseInfo(exam), path: pathFor(exam), q: examQuery(exam), enrolled });
const CourseContext = createContext<Course>(make(DEFAULT_COURSE, [DEFAULT_COURSE]));

const key = (studentId: string) => `examutor.course.${studentId}`;

/** Remember a course for a student on this device and open its Home. */
export function switchCourse(studentId: string, exam: string) {
  try {
    localStorage.setItem(key(studentId), exam);
  } catch {
    // Storage can be blocked (private mode); the address still carries the choice.
  }
  window.location.href = `/app/s/${studentId}?course=${exam}`;
}

export function CourseProvider({ children }: { children: ReactNode }) {
  const student = useCurrentStudent();
  const pathname = usePathname();
  const studentId = student?.id;
  const enrolledKey = (student?.exams ?? []).join(",");
  const course = useMemo(() => {
    const enrolled = enrolledKey ? enrolledKey.split(",") : [DEFAULT_COURSE];
    let param: string | null = null;
    let stored: string | null = null;
    if (studentId && typeof window !== "undefined") {
      try {
        const query = new URLSearchParams(window.location.search);
        param = query.get("course") ?? query.get("exam"); // older links say ?exam=
        stored = localStorage.getItem(key(studentId));
      } catch {
        // No storage: fall back to the address, then the first course.
      }
    }
    return make(resolveCourse(enrolled, { path: examOfPath(pathname), param, stored }), enrolled);
  }, [studentId, enrolledKey, pathname]);
  useEffect(() => {
    if (!studentId) return;
    try {
      localStorage.setItem(key(studentId), course.exam);
    } catch {
      // Not remembered; nothing else to do.
    }
  }, [studentId, course.exam]);
  return <CourseContext.Provider value={course}>{children}</CourseContext.Provider>;
}

export function useCourse(): Course {
  return useContext(CourseContext);
}
