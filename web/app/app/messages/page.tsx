"use client";

// Messages between home and school (B5): every conversation this person is part of. A parent
// starts one here with any of their child's teachers; staff start one from the class's Families tab.

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Card, ErrorNote } from "@/components/ui";
import { PageHead, Select } from "@/components/ui/page";
import { NewThread, ThreadList } from "@/components/families/threads";
import { useT } from "@/components/i18n-provider";
import { threadsApi } from "@/lib/family";
import { schoolsApi, type SchoolsMe } from "@/lib/schools";
import { useLoad } from "@/lib/use-load";

export default function Messages() {
  const t = useT();
  const { data, error } = useLoad(async () => {
    const [threads, me] = await Promise.all([threadsApi.mine(), schoolsApi.me()]);
    return { threads, me };
  }, []);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.threads.title")} intro={t("b5.threads.intro")} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          <ThreadList threads={data.threads} />
          {data.me.children.length > 0 && <Start items={data.me.children} />}
        </>
      )}
    </div>
  );
}

function Start({ items }: { items: SchoolsMe["children"] }) {
  const t = useT();
  const router = useRouter();
  const [child, setChild] = useState(items[0].id);
  const { data, error } = useLoad(() => threadsApi.contacts(child), [child]);
  return (
    <Card>
      <h2 className="mb-3 text-xl font-semibold text-heading">{t("b5.threads.start")}</h2>
      {items.length > 1 && (
        <div className="mb-3">
          <Select label={t("b5.threads.about")} value={child} onChange={(e) => setChild(e.target.value)}>
            {items.map((c) => <option key={c.id} value={c.id}>{c.display_name}</option>)}
          </Select>
        </div>
      )}
      <ErrorNote message={error} />
      {data && <NewThread key={child} pupil={child} people={data.map((d) => ({ id: d.staff_id, label: d.label ?? t("b5.threads.staff") }))} onStarted={(th) => router.push(`/app/messages/${th.id}`)} />}
    </Card>
  );
}
