"use client";

// Everything Rasikh has told this person (B5): each line says what happened and opens the page
// it is about. Quiet hours decide when a line appears; nothing here pushes to a phone at night.

import Link from "next/link";
import { ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, useWhen } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { notificationsApi, type Notification } from "@/lib/family";
import { notificationView } from "@/lib/notifications";
import { useLoad } from "@/lib/use-load";

export default function Notifications() {
  const t = useT();
  const { data, error, act } = useLoad(() => notificationsApi.list(), []);
  const unread = data?.items.filter((n) => !n.read) ?? [];
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.notifications.title")} intro={t("b5.notifications.intro")} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : data.items.length === 0 ? (
        <p className="text-muted-foreground">{t("b5.notifications.none")}</p>
      ) : (
        <>
          {unread.length > 0 && <Btn tone="outline" className="w-fit" onClick={() => act(() => Promise.all(unread.map((n) => notificationsApi.read(n.id))))}>{t("b5.notifications.readAll")}</Btn>}
          <ul className="flex flex-col gap-2">{data.items.map((n) => <li key={n.id}><Line n={n} /></li>)}</ul>
        </>
      )}
    </div>
  );
}

function Line({ n }: { n: Notification }) {
  const t = useT();
  const when = useWhen();
  const v = notificationView(n);
  return (
    <Link href={v.href} onClick={() => { if (!n.read) void notificationsApi.read(n.id).catch(() => undefined); }}
      className="flex min-h-11 flex-wrap items-center justify-between gap-2 rounded-lg bg-card p-4 hover:bg-surface-3">
      <span dir="auto" className={n.read ? "" : "font-semibold text-heading"}>{t(`b5.notifications.kind.${v.key}`, { title: v.title })}</span>
      <span className="text-sm text-muted-foreground">{when(n.at, true)}</span>
    </Link>
  );
}
