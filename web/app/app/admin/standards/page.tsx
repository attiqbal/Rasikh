"use client";

// For Rasikh staff: which standards are loaded, whether they are official, how many have
// published questions, and a copy of each set in the open CASE format.

import { useState } from "react";
import { ErrorNote } from "@/components/ui";
import { Btn, Surface } from "@/components/ui/primitives";
import { PageHead } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { useSubjectName } from "@/components/subject-picker";
import { get } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { useLoad } from "@/lib/use-load";

type Framework = { code: string; subject: string; provenance: string; source: string | null };
type Coverage = { grades: { grade: number; stream: string | null; standards: number; with_published_items: number }[] };

export default function Standards() {
  const t = useT();
  const { data, error } = useLoad(() => get<{ frameworks: Framework[] }>("/admin/standards"), []);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("staff.standardsTitle")} intro={t("standardsAdmin.intro")} back={{ href: "/app/admin", label: t("admin.title") }} />
      <ErrorNote message={error} />
      {data?.frameworks.map((f) => <Row key={f.code} f={f} />)}
    </div>
  );
}

function Row({ f }: { f: Framework }) {
  const t = useT();
  const subject = useSubjectName();
  const [cover, setCover] = useState<Coverage | null>(null);
  const [failed, setFailed] = useState(false);
  return (
    <Surface className="p-5">
      <h2 className="text-xl font-semibold text-heading">{f.subject === "ai" ? t("standardsAdmin.ai") : subject(f.subject)} <bdi className="font-mono text-sm font-normal text-muted-foreground">{f.code}</bdi></h2>
      <p className="text-sm text-muted-foreground">{t(`standardsAdmin.provenance.${camel(f.provenance)}`)}{f.source && <> · <bdi className="[overflow-wrap:anywhere]">{f.source}</bdi></>}</p>
      <div className="mt-3 flex flex-wrap gap-3">
        {!cover && <Btn tone="outline" onClick={() => get<Coverage>(`/admin/standards/${encodeURIComponent(f.code)}/coverage`).then(setCover, () => setFailed(true))}>{t("standardsAdmin.coverage")}</Btn>}
        <a href={`/api/v1/interop/case/${encodeURIComponent(f.code)}/download`} download className="inline-flex min-h-11 items-center underline">{t("standardsAdmin.download")}</a>
      </div>
      {failed && <ErrorNote message={t("screens.loadFailed")} />}
      {cover && (
        <table className="mt-3 w-full text-sm">
          <thead><tr>{(["grade", "standards", "withQuestions"] as const).map((k) => <th key={k} scope="col" className="py-1 text-start font-medium">{t(`standardsAdmin.${k}`)}</th>)}</tr></thead>
          <tbody>{cover.grades.map((g) => (
            <tr key={`${g.grade}-${g.stream}`} className="border-t border-border">
              <th scope="row" className="py-1 text-start font-normal">{t("standardsAdmin.gradeN", { g: g.grade })}{g.stream ? ` · ${t(`standardsAdmin.stream.${g.stream}`)}` : ""}</th>
              <td>{g.standards}</td><td>{g.with_published_items}</td>
            </tr>
          ))}</tbody>
        </table>
      )}
    </Surface>
  );
}
