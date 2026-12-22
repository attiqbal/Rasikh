"use client";
// Small pieces the plainer Rasikh screens share: a page head with a way back, a labelled text
// box and select, and a labelled tick box. Sizes and colours come from the tokens.

import Link from "next/link";
import type { ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import { useTabTitle } from "@/components/ui";
import { useLocale } from "@/components/i18n-provider";

export function PageHead({ title, intro, back }: { title: string; intro?: string; back?: { href: string; label: string } }) {
  useTabTitle(title);
  return (
    <header className="flex flex-col gap-3">
      {back && <Link href={back.href} className="inline-flex min-h-11 w-fit items-center text-sm underline">{back.label}</Link>}
      <h1 className="font-display text-4xl leading-tight [overflow-wrap:anywhere]">{title}</h1>
      {intro && <p className="max-w-2xl text-muted-foreground">{intro}</p>}
    </header>
  );
}

export function TextArea({ label, hint, className = "", ...props }: TextareaHTMLAttributes<HTMLTextAreaElement> & { label: string; hint?: string }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-medium text-heading">{label}</span>
      <textarea rows={3} dir="auto" {...props} className={`w-full rounded-md border border-border bg-background px-4 py-3 text-base text-heading ${className}`} />
      {hint && <span className="mt-1 block text-sm text-muted-foreground">{hint}</span>}
    </label>
  );
}

export function Select({ label, hint, children, ...props }: SelectHTMLAttributes<HTMLSelectElement> & { label: string; hint?: string }) {
  return (
    <label className="block min-w-0">
      <span className="mb-1.5 block text-sm font-medium text-heading">{label}</span>
      <select {...props} className="min-h-11 w-full max-w-full rounded-sm border border-border bg-background px-3 text-base text-heading">{children}</select>
      {hint && <span className="mt-1 block text-sm text-muted-foreground">{hint}</span>}
    </label>
  );
}

export function Tick({ label, checked, onChange, disabled }: { label: ReactNode; checked: boolean; onChange: (v: boolean) => void; disabled?: boolean }) {
  return (
    <label className="flex min-h-11 items-center gap-3">
      <input type="checkbox" checked={checked} disabled={disabled} onChange={(e) => onChange(e.target.checked)} className="size-5 shrink-0 accent-[var(--primary)]" />
      <span>{label}</span>
    </label>
  );
}

/** A date, or a date and time, in the reader's language and the school's time zone. */
export function useWhen() {
  const locale = useLocale();
  return (iso: string, time = false) =>
    new Date(iso).toLocaleString(locale === "ar" ? "ar-QA" : "en-GB", {
      day: "numeric", month: "long", timeZone: "Asia/Qatar", ...(time ? { hour: "numeric", minute: "2-digit" } : { year: "numeric" }),
    });
}
