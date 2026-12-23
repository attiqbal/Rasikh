"use client";

// Rasikh 2031 B5: "How is my child doing this week?" in one tap. The teacher-approved weekly
// message (what they worked on, next steps, one thing to try at home), new portfolio work and
// what is waiting for the parent. No marks, ranks or comparisons with other children.

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { ErrorNote, useTabTitle } from "@/components/ui";
import { Surface } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { useSubjectName } from "@/components/subject-picker";
import { familyApi, type FamilyWeek, type LabelledStandard, type Weekly } from "@/lib/family";

export default function ChildWeek({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const locale = useLocale();
  const subjectName = useSubjectName();
  const [week, setWeek] = useState<FamilyWeek | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { familyApi.week(id).then(setWeek, () => setError(t("b5.loadFailed"))); }, [id, t]);
  useTabTitle(week ? t("b5.week.title") : null);
  useEffect(() => { for (const m of week?.weekly_messages ?? []) familyApi.openWeekly(m.id).catch(() => undefined); }, [week]);
  if (error) return <ErrorNote message={error} />;
  if (!week) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  const label = (s: LabelledStandard) => (locale === "ar" ? s.text_ar : s.text_en ?? s.text_ar) ?? s.code ?? "";
  const note = (m: Weekly) => (locale === "ar" ? m.note_ar ?? m.note_en : m.note_en ?? m.note_ar);
  return (
    <div className="flex flex-col gap-6">
      <Link href={`/app/child/${id}`} className="w-fit text-sm underline">{t("b5.week.back")}</Link>
      <h1 className="font-display text-4xl leading-tight">{t("b5.week.heading", { name: week.pupil_name ?? "" })}</h1>
      <Surface className="p-5">
        <h2 className="text-xl font-semibold text-heading">{t("b5.week.fromTeacher")}</h2>
        {week.weekly_messages.length === 0 ? <p className="mt-2 text-muted-foreground">{t("b5.week.noMessage")}</p> : week.weekly_messages.map((msg) => (
          <section key={msg.id} aria-labelledby={`w-${msg.id}`} className="mt-4 flex flex-col gap-3 border-t border-hairline pt-4 first-of-type:border-0 first-of-type:pt-0">
            <h3 id={`w-${msg.id}`} className="text-lg font-semibold text-heading">{subjectName(msg.subject)}</h3>
            {msg.worked_on.length > 0 && (<div>
              <h4 className="font-medium">{t("b5.week.workedOn")}</h4>
              <ul className="list-disc ps-5">{msg.worked_on.map((s) => <li key={s.standard_id}>{label(s)}</li>)}</ul>
            </div>)}
            {msg.next_steps.length > 0 && (<div>
              <h4 className="font-medium">{t("b5.week.nextSteps")}</h4>
              <ul className="list-disc ps-5">{msg.next_steps.map((s) => <li key={s.standard_id}>{label(s)}</li>)}</ul>
            </div>)}
            {msg.tip && (<div>
              <h4 className="font-medium">{t("b5.week.atHome")}</h4>
              <p>{locale === "ar" ? msg.tip.ar : msg.tip.en}</p>
            </div>)}
            {note(msg) && <p dir="auto" className="border-s-4 border-primary ps-3">{note(msg)}</p>}
            {msg.note_translated_by_ai && <p className="text-sm text-muted-foreground">{t("b5.week.aiTranslated")}</p>}
          </section>
        ))}
      </Surface>
      <Surface className="p-5">
        <ul className="flex flex-col gap-2">
          <li><Link href={`/app/child/${id}/portfolio`} className="inline-flex min-h-11 items-center underline">{t("b5.week.portfolioAdded", { n: week.portfolio.added_this_week })}</Link></li>
          <li><Link href="/app/notices" className="inline-flex min-h-11 items-center underline">{t("b5.week.noticesUnread", { n: week.notices_unread })}</Link></li>
          {week.notices_to_acknowledge > 0 && <li className="font-semibold">{t("b5.week.noticesToAck", { n: week.notices_to_acknowledge })}</li>}
          <li><Link href="/app/messages" className="inline-flex min-h-11 items-center underline">{t("b5.week.messagesUnread", { n: week.messages_unread })}</Link></li>
        </ul>
      </Surface>
    </div>
  );
}
