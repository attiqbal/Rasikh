"use client";

// A parent's yes or no to their child using AI at school (B9, decision D4). Off until a parent
// says yes; a parent can change their mind at any time and it takes effect straight away.

import { use } from "react";
import Link from "next/link";
import { Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { schoolsApi } from "@/lib/schools";
import { aiConsentApi } from "@/lib/support";
import { useLoad } from "@/lib/use-load";

export default function ChildAi({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  // The answer covers the child's school, so any one of their classes finds it.
  const { data, error, act } = useLoad(async () => {
    const child = (await schoolsApi.me()).children.find((c) => c.id === id);
    const cls = child?.classes[0]?.id;
    return { name: child?.display_name ?? "", cls, granted: cls ? (await aiConsentApi.get(cls, id)).granted : null };
  }, [id]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("aiConsent.title")} intro={t("aiConsent.intro")} back={{ href: `/app/child/${id}`, label: t("b5.week.back") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p>
        : (data.cls ? (
          <>
            <Card>
              <h2 className="mb-3 text-xl font-semibold text-heading">{t("aiConsent.whatTitle")}</h2>
              <ul className="flex list-disc flex-col gap-2 ps-5">
                {(["hints", "never", "who", "sent", "safe"] as const).map((k) => <li key={k}>{t(`aiConsent.what.${k}`)}</li>)}
              </ul>
            </Card>
            <Card>
              <h2 className="mb-2 text-xl font-semibold text-heading">{t("aiConsent.answerTitle", { name: data.name })}</h2>
              <p role="status" className="mb-4">{t(`aiConsent.now.${data.granted === null ? "none" : data.granted ? "yes" : "no"}`)}</p>
              <div className="flex flex-wrap gap-3">
                {data.granted !== true && <Btn onClick={() => act(() => aiConsentApi.set(data.cls!, id, true))}>{t("aiConsent.yes")}</Btn>}
                {data.granted !== false && <Btn tone="outline" onClick={() => act(() => aiConsentApi.set(data.cls!, id, false))}>{t(data.granted ? "aiConsent.takeBack" : "aiConsent.no")}</Btn>}
              </div>
            </Card>
          </>
        ) : <Card><p>{t("aiConsent.noClass")}</p></Card>)}
      <Link href="/app/ai-use" className="inline-flex min-h-11 w-fit items-center underline">{t("aiUse.title")}</Link>
    </div>
  );
}
