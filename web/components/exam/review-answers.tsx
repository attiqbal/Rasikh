"use client";

import type { Question } from "@/lib/api";
import { RichText } from "@/components/rich-text";
import { reviewParts } from "@/lib/review-answers";
import { useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";

/**
 * The answer choices of a reviewed question with the student's pick and the right one marked.
 * Every format the exam marks is shown the way it was answered: choices, several choices, one
 * pick per blank or column, or Yes/No per statement. A typed answer shows both values.
 */
export function ReviewAnswers({ question: q, yours, correct }: { question: Question; yours: string | null; correct: string }) {
  const t = useT();
  const math = q.section === "math" || q.section === "quantitative_reasoning";
  const parts = reviewParts(q, yours, correct);
  if (parts === null) {
    const yoursShown = <strong>{yours ?? t("review.none")}</strong>;
    const correctShown = <strong>{correct}</strong>;
    return (
      <p className="text-sm">
        {richT(t("review.typed"), { yours: yoursShown, correct: correctShown })}
      </p>
    );
  }
  return (
    <div className="flex flex-col gap-3 text-sm">
      {parts.map((part, pi) => (
        <div key={pi} className="flex flex-col gap-1">
          {part.label && <p className="font-medium text-heading">{part.label}</p>}
          <ul className="flex flex-col gap-1">
            {part.options.map((o) => (
              <li key={o.code} className={`flex items-start gap-2 rounded-sm px-2 py-1 ${o.right ? "bg-muted font-semibold" : ""}`}>
                <span className="w-5 shrink-0 font-semibold">{o.code}</span>
                <RichText text={o.text} math={math} inline className="flex-1" />
                {(o.yours || o.right) && (
                  <span className="shrink-0 text-xs">
                    {o.yours && o.right ? t("review.yoursRight") : o.yours ? t("review.yours") : t("review.correct")}
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      ))}
      {!yours && <p className="text-muted-foreground">{t("review.unanswered")}</p>}
    </div>
  );
}
