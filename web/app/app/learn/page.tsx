export default function Learn() {
  return (
    <div className="flex flex-col gap-4">
      <h1 className="font-display text-3xl font-bold">Learn</h1>
      <p>
        Lessons with short videos, flashcards, quick quizzes and a tutor you can ask at any
        moment are being built. Until they arrive, use practice: every question has a written
        explanation, and an AI hint and explain button if a parent or guardian turns it on.
      </p>
      <a href="/app/practice" className="font-semibold text-primary underline">Go to practice</a>
    </div>
  );
}
