"use client";
import { ChooseStudent } from "@/components/choose-student";
export default function LearnIndex() {
  return (
    <ChooseStudent title="Learn for" to="/lessons">
      <a href="/app/traps" className="block rounded-lg border-2 border-primary bg-card p-5">
        <span className="block font-display text-2xl leading-[0.95]">Traps and pitfalls</span>
        <span className="block text-sm text-muted-foreground">
          How tricky answers fool you, and a quick checklist to stay safe from each one.
        </span>
      </a>
    </ChooseStudent>
  );
}
