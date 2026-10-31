export default function Learn() {
  return (
    <div className="flex flex-col gap-4">
      <h1 className="font-display text-3xl font-bold">Learn</h1>
      <p>
        Flashcards from your own misses are ready. Lessons with short videos, quick quizzes and a
        tutor you can ask at any moment are being built. Until they arrive, practice has a written
        explanation for every question, plus an AI hint and explain button if a parent or
        guardian turns it on.
      </p>
      <a href="/app/practice" className="font-semibold text-primary underline">Pick a student for flashcards or practice</a>
    </div>
  );
}
