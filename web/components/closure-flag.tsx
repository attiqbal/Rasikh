"use client";

// What a "not reached during a closure" concern is based on (Rasikh B8): dates and counts only.

import { useEffect, useState } from "react";
import { useWhen } from "@/components/ui/page";
import { useT } from "@/components/i18n-provider";
import { continuityApi } from "@/lib/continuity";

export function ClosureFlag({ id }: { id: string }) {
  const t = useT();
  const when = useWhen();
  const [flag, setFlag] = useState<Awaited<ReturnType<typeof continuityApi.flag>> | null>(null);
  useEffect(() => { continuityApi.flag(id).then(setFlag, () => setFlag(null)); }, [id]);
  if (!flag) return null;
  return <p className="mt-2 text-sm">{t("b8.closures.flag", { n: flag.unreached_school_days, date: when(flag.starts_on), reason: t(`b8.reason.${flag.reason}`) })}</p>;
}
