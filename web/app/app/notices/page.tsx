"use client";

// School notices for a pupil, or for a parent child by child (B5).

import { ErrorNote } from "@/components/ui";
import { PageHead } from "@/components/ui/page";
import { NoticeList } from "@/components/families/notices";
import { useT } from "@/components/i18n-provider";
import { noticesApi } from "@/lib/family";
import { schoolsApi } from "@/lib/schools";
import { useLoad } from "@/lib/use-load";

export default function Notices() {
  const t = useT();
  const { data: me, error } = useLoad(() => schoolsApi.me(), []);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("b5.notices.title")} />
      <ErrorNote message={error} />
      {!me ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : me.pupil ? <Group pupil={null} /> : (
        me.children.map((c) => <Group key={c.id} pupil={c.id} name={c.display_name} />)
      )}
      {me && !me.pupil && me.children.length === 0 && <p className="text-muted-foreground">{t("b5.notices.none")}</p>}
    </div>
  );
}

function Group({ pupil, name }: { pupil: string | null; name?: string }) {
  const t = useT();
  const { data, error, act } = useLoad(() => (pupil ? noticesApi.child(pupil) : noticesApi.mine()), [pupil]);
  return (
    <section className="flex flex-col gap-3">
      {name && <h2 className="text-xl font-semibold text-heading">{name}</h2>}
      <ErrorNote message={error} />
      {data ? <NoticeList notices={data} pupil={pupil} act={act} /> : !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
    </section>
  );
}
