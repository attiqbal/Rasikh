"use client";
// Who to go to and who to call about a child's safety (MoEHE Student Protection and Care Policy),
// shown the same way to staff, pupils and families.

import { useT } from "@/components/i18n-provider";
import { camel } from "@/lib/rasikh";
import type { Contact, OfficerCard } from "@/lib/protection";

const tel = (phone: string) => `tel:${phone.replace(/[^\d+]/g, "")}`;

export function Call({ phone }: { phone: string }) {
  return <a href={tel(phone)} dir="ltr" className="inline-flex min-h-11 items-center font-semibold text-heading underline">{phone}</a>;
}

export function Contacts({ rows }: { rows: Contact[] }) {
  const t = useT();
  if (rows.length === 0) return null;
  return (
    <ul className="flex flex-col divide-y divide-border">
      {rows.map((c) => (
        <li key={c.key} className="flex flex-wrap items-center justify-between gap-x-4 py-1">
          <span>{t(`protection.contact.${camel(c.key)}`)}</span><Call phone={c.phone} />
        </li>
      ))}
    </ul>
  );
}

export function OfficerList({ rows }: { rows: OfficerCard[] }) {
  const t = useT();
  return (
    <ul className="flex flex-col divide-y divide-border">
      {rows.map((o, i) => (
        <li key={i} className="flex flex-wrap items-center justify-between gap-x-4 py-2">
          <span>
            <bdi className="font-semibold text-heading">{o.name}</bdi>
            <span className="block text-sm text-muted-foreground">{t(`protection.kind.${o.kind}`)}{o.covers && <> · <bdi>{o.covers}</bdi></>}</span>
          </span>
          {o.phone && <Call phone={o.phone} />}
        </li>
      ))}
    </ul>
  );
}
