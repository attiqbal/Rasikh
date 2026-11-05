import { Logo } from "@/components/logo";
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
        {...props}
        className="min-h-12 w-full rounded-sm border border-border bg-background px-3 text-base text-heading placeholder:text-muted-foreground focus:border-primary"
      />
      {hint && <span className="mt-1 block text-sm text-muted-foreground">{hint}</span>}
    </label>
  );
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
  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-5 px-4 py-10">
      <a href="/" aria-label="Examutor home" className="w-fit text-heading">
        <Logo />
      </a>
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{title}</h1>
      {children}
    </main>
  );
}
