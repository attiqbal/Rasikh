"use client";

import { use } from "react";
import { ErrorNote } from "@/components/ui";
import { PlaceFrame } from "@/components/questions/bits";
import { QuestionForm } from "@/components/questions/form";
import { useT } from "@/components/i18n-provider";
import { questionsApi, type Place } from "@/lib/questions";
import { useLoad } from "@/lib/use-load";

export default function EditQuestion({ params }: { params: Promise<Place & { id: string }> }) {
  const { id, ...place } = use(params);
  const t = useT();
  const { data, error } = useLoad(async () => ({
    q: await questionsApi.one(id), list: await questionsApi.list(place, { subject: "", grade: "", status: "draft" }),
  }), [place.scope, id]);
  return (
    <PlaceFrame place={place} tab={null} title={t("questions.change")}>
      <ErrorNote message={error} />
      {data && <QuestionForm place={place} q={data.q} secondCheck={data.list.second_check} />}
    </PlaceFrame>
  );
}
