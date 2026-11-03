"use client";

import { useEffect, type ReactNode } from "react";
import { useMe } from "@/lib/session";
import { Card } from "@/components/ui";

// Tab-bar landing pages: with one student go straight to their page, otherwise pick one.
export function ChooseStudent({ title, children }: { title: string; children?: ReactNode }) {
  const { me } = useMe();
  const ready = me.students.filter((s) => s.consents.guardian_consent);
  useEffect(() => {
    if (ready.length === 1) window.location.replace(`/app/s/${ready[0].id}`);
  }, [ready]);
  return (
    <div className="flex flex-col gap-4">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{title}</h1>
      {ready.length === 0 && (
        <p>Add a student and confirm consent from the email we send you to get started.</p>
      )}
      {ready.map((s) => (
        <Card key={s.id}>
          <a href={`/app/s/${s.id}`} className="font-display text-2xl leading-[0.95] underline">{s.nickname}</a>
        </Card>
      ))}
      {children}
    </div>
  );
}
