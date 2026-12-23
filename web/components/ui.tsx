"use client";

import { useEffect, useId, useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { Logo } from "@/components/logo";
import { liveExams } from "@/lib/catalogue";
import { useLocale, useT } from "@/components/i18n-provider";
import { rememberLocale } from "@/components/language-switch";
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "ghost" | "accent" | "danger" }) {
  const styles = {
    // Sodium yellow is the only filled action colour; everything else is outlined.
    primary: "bg-primary text-primary-foreground hover:brightness-105",
    ghost: "border-2 border-primary bg-transparent text-heading hover:bg-primary hover:text-primary-foreground",
    accent: "border border-primary bg-transparent text-primary hover:bg-primary hover:text-primary-foreground",
    danger: "border border-danger bg-transparent text-danger hover:bg-danger hover:text-background",
  }[variant];
  return (
    <button
      {...props}
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-6 py-3 text-base font-medium transition-colors active:scale-[0.98] disabled:opacity-50 ${styles} ${className}`}
    />
  );
}

export function Field({
  label,
  hint,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-medium text-heading">{label}</span>
      <input
        // An email address reads left to right on an Arabic page too (WS1).
        dir={props.type === "email" ? "ltr" : props.dir}
        {...props}
        className="min-h-12 w-full rounded-sm border border-border bg-background px-3 text-base text-heading placeholder:text-muted-foreground focus:border-primary"
      />
      {hint && <span className="mt-1 block text-sm text-muted-foreground">{hint}</span>}
    </label>
  );
}

/**
 * A password box with a show/hide button. Passwords here are long (15 characters or more), so
 * being able to check what was typed saves a failed sign-in, most of all on a phone.
 */
export function PasswordField({
  label,
  hint,
  ...props
}: Omit<InputHTMLAttributes<HTMLInputElement>, "type"> & { label: string; hint?: string }) {
  const [shown, setShown] = useState(false);
  const id = useId();
  const t = useT();
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-heading">{label}</label>
      <div className="relative">
        <input
          {...props}
          id={id}
          type={shown ? "text" : "password"}
          aria-describedby={hint ? `${id}-hint` : undefined}
          className="min-h-12 w-full rounded-sm border border-border bg-background ps-3 pe-12 text-base text-heading placeholder:text-muted-foreground focus:border-primary"
        />
        <button
          type="button"
          onClick={() => setShown((v) => !v)}
          aria-label={shown ? t("common.hidePassword") : t("common.showPassword")}
          aria-pressed={shown}
          className="absolute end-0.5 top-1/2 grid size-11 -translate-y-1/2 place-items-center rounded-full text-muted-foreground hover:text-heading"
        >
          {shown ? <EyeOff aria-hidden className="size-5" /> : <Eye aria-hidden className="size-5" />}
        </button>
      </div>
      {hint && <span id={`${id}-hint`} className="mt-1 block text-sm text-muted-foreground">{hint}</span>}
    </div>
  );
}

/** Which course to start with: every live exam. More can be added later from the account menu. */
export function CourseSelect({ value, onChange, label }: { value: string; onChange: (exam: string) => void; label?: string }) {
  const t = useT();
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-medium text-heading">{label ?? t("common.whichTest")}</span>
      <select
        className="min-h-12 w-full rounded-sm border border-border bg-background px-3 text-base text-heading focus:border-primary"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {liveExams.map((e) => (
          <option key={e.id} value={e.id}>{e.name}</option>
        ))}
      </select>
      <span className="mt-1 block text-sm text-muted-foreground">{t("common.addCourseLater")}</span>
    </label>
  );
}

/** "1 video", "3 videos": a count with the right word. */
export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/** Names the browser tab for a page ("Practice | Rasikh"), so open tabs can be told apart. */
export function useTabTitle(title: string | null | undefined) {
  const brand = useT()("common.brand");
  useEffect(() => {
    if (title) document.title = `${title} | ${brand}`;
  }, [title, brand]);
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`rounded-lg bg-card p-6 text-card-foreground ${className}`}>
      {children}
    </div>
  );
}

export function ErrorNote({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <p role="alert" className="rounded-sm border border-danger px-3 py-2 text-sm text-danger">
      {message}
    </p>
  );
}

export function Shell({ title, children }: { title: string; children: ReactNode }) {
  const t = useT();
  return (
    <main id="main" className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-5 px-4 py-10">
      <div className="flex items-center justify-between gap-3">
        <a href="/" aria-label={t("common.homeOf", { name: t("common.brandBoth") })} className="w-fit text-heading">
          <Logo />
        </a>
        <LanguageToggle />
      </div>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{title}</h1>
      {children}
      <a href="/" className="inline-flex min-h-11 w-fit items-center text-sm text-muted-foreground underline">
        {t("common.backToSite", { name: t("common.brand") })}
      </a>
    </main>
  );
}

/**
 * One tap to the other language, for pages without the account menu (sign-in, sign-up). The
 * label is the other language's own name, so it can be read by the person who needs it.
 */
export function LanguageToggle() {
  const locale = useLocale();
  const other = locale === "ar" ? { locale: "en" as const, name: "English" } : { locale: "ar" as const, name: "العربية" };
  return (
    <button
      type="button"
      lang={other.locale}
      onClick={() => { rememberLocale(other.locale); window.location.reload(); }}
      className="inline-flex min-h-11 items-center rounded-full border border-border px-4 text-sm font-semibold text-heading hover:border-primary"
    >
      {other.name}
    </button>
  );
}
