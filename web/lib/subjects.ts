// The subjects Rasikh runs checks, practice and reports in: the ones with official Qatar standards
// loaded (the API's LoopSubject). Names are in the messages under b7.subjects.
export const LOOP_SUBJECTS = ["arabic", "islamic", "english", "maths", "science", "computing"] as const;
export type LoopSubject = (typeof LOOP_SUBJECTS)[number];
export const isLoopSubject = (s: string | null): s is LoopSubject => (LOOP_SUBJECTS as readonly string[]).includes(s ?? "");
