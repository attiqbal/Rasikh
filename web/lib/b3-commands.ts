// B3's entries in the command bar (B12): places to jump to, and the retrieval-quiz runner.
// The runner never creates anything by itself: it opens the class's weekly retrieval quiz, which
// Rasikh has already built from what was taught, for the teacher to check and set.

import { registerPlace, registerRunner } from "@/lib/commands";

registerPlace({ id: "b3.myAssignments", href: "/app/pupil", words: ["assignments", "homework", "الواجبات", "واجبي"], audience: "pupil", label: "b3.pupil.title" });

registerRunner("assign.retrievalQuiz", async (draft) => ({
  href: `/app/school/class/${encodeURIComponent(draft.fields.classId)}/assignments#retrieval`,
}));
