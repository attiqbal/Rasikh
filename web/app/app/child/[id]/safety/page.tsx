"use client";

// For parents: who at the school looks after pupils' safety, and who to call.

import { use } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { Contacts, OfficerList } from "@/components/support/protection";
import { useT } from "@/components/i18n-provider";
import { protectionApi } from "@/lib/protection";
import { useLoad } from "@/lib/use-load";

export default function ChildSafety({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const { data, error } = useLoad(() => protectionApi.child(id), [id]);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("protection.parent.title")} intro={t("protection.parent.intro")} back={{ href: `/app/child/${id}`, label: t("protection.parent.back") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          <Card>
            <h2 className="mb-2 text-xl font-semibold text-heading">{t("protection.officersTitle")}</h2>
            {data.officers.length > 0 ? <OfficerList rows={data.officers} /> : <p className="text-muted-foreground">{t("protection.parent.none")}</p>}
          </Card>
          {data.contacts.length > 0 && (
            <Card>
              <h2 className="text-xl font-semibold text-heading">{t("protection.callTitle")}</h2>
              <p className="mb-2 text-muted-foreground">{t("protection.parent.callNow")}</p>
              <Contacts rows={data.contacts} />
            </Card>
          )}
        </>
      )}
    </div>
  );
}
