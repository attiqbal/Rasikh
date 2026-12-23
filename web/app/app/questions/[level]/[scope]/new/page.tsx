"use client";

import { use } from "react";
import { ErrorNote } from "@/components/ui";
import { PlaceFrame } from "@/components/questions/bits";
import { QuestionForm } from "@/components/questions/form";
import { useT } from "@/components/i18n-provider";
import { questionsApi, type Place } from "@/lib/questions";
import { useLoad } from "@/lib/use-load";

export default function NewQuestion({ params }: { params: Promise<Place> }) {
  const place = use(params);
  const t = useT();
  const { data, error } = useLoad(() => questionsApi.list(place, { subject: "", grade: "", status: "draft" }), [place.scope]);
  return (
    <PlaceFrame place={place} tab={null} title={t("questions.write")}>
      <ErrorNote message={error} />
      {data && <QuestionForm place={place} secondCheck={data.second_check} />}
    </PlaceFrame>
  );
}
