"use client";
// B12 core components. Every stream builds Rasikh 2031 screens from these so that touch, pen,
// keyboard and screen readers behave the same everywhere. Sizes come from tokens (--target-min),
// so large-type mode and touch devices get bigger targets without per-screen work.
import { forwardRef, useEffect, useRef, type ButtonHTMLAttributes, type HTMLAttributes, type ReactNode } from "react";
import { X } from "lucide-react";
import { useT } from "@/components/i18n-provider";

type Tone = "primary" | "quiet" | "outline" | "danger";

const TONES: Record<Tone, string> = {
  primary: "bg-primary text-primary-foreground hover:brightness-105",
  quiet: "bg-transparent text-heading hover:bg-surface-3",
  outline: "border border-border bg-transparent text-heading hover:border-heading",
  danger: "border border-danger bg-transparent text-danger hover:bg-danger hover:text-background",
};

export const Btn = forwardRef<HTMLButtonElement, ButtonHTMLAttributes<HTMLButtonElement> & { tone?: Tone }>(
  function Btn({ tone = "primary", className = "", type = "button", ...props }, ref) {
    return (
      <button
        ref={ref}
        type={type}
        {...props}
        className={`target inline-flex items-center justify-center gap-2 rounded-full px-5 text-base font-semibold ease-motion transition-[background,color,transform,filter] active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-50 ${TONES[tone]} ${className}`}
      />
    );
  },
);

/** A button that shows only an icon. `label` is required: it is the accessible name and the tooltip. */
export const IconBtn = forwardRef<HTMLButtonElement, ButtonHTMLAttributes<HTMLButtonElement> & { label: string; pressed?: boolean; tone?: Tone }>(
  function IconBtn({ label, pressed, tone = "quiet", className = "", type = "button", children, ...props }, ref) {
    return (
      <button
        ref={ref}
        type={type}
        aria-label={label}
        title={label}
        aria-pressed={pressed}
        {...props}
        className={`target inline-grid place-items-center rounded-full ease-motion transition-[background,color] disabled:opacity-40 ${pressed ? "bg-primary text-primary-foreground" : TONES[tone]} ${className}`}
      >
        {children}
      </button>
    );
  },
);

/** A raised surface. `level` picks the depth; `glow` marks the one thing that matters now. */
export function Surface({ level = 2, glow, className = "", ...props }: HTMLAttributes<HTMLDivElement> & { level?: 1 | 2 | 3; glow?: boolean }) {
  const bg = { 1: "bg-surface-1", 2: "bg-surface-2", 3: "bg-surface-3" }[level];
  return <div {...props} className={`rounded-[var(--radius-lg)] ${bg} ${glow ? "aurora-edge shadow-[var(--glow)]" : "border border-hairline"} ${className}`} />;
}

export function Kbd({ keys }: { keys: string[] }) {
  return (
    <span className="inline-flex gap-1" dir="ltr">
      {keys.map((k) => (
        <kbd key={k} className="min-w-6 rounded-md border border-border bg-surface-3 px-1.5 py-0.5 text-center font-sans text-xs text-heading">
          {k}
        </kbd>
      ))}
    </span>
  );
}

/**
 * A modal sheet on the native <dialog>: focus moves in and is kept inside, Escape closes it, and
 * focus returns to what opened it. On phones it rises from the bottom; on larger screens it sits
 * near the top so the keyboard does not cover it.
 */
export function Sheet({ open, onClose, title, children, wide }: { open: boolean; onClose: () => void; title: string; children: ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  const t = useT();
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onClose={onClose}
      onCancel={(e) => { e.preventDefault(); onClose(); }}
      onClick={(e) => { if (e.target === ref.current) onClose(); }}
      className={`glass b12-enter m-0 mt-auto w-full max-w-none rounded-t-[var(--radius-xl)] p-0 text-foreground backdrop:bg-scrim sm:mx-auto sm:mt-[12vh] sm:rounded-[var(--radius-xl)] ${wide ? "sm:max-w-3xl" : "sm:max-w-xl"}`}
    >
      {open && (
        <div className="flex max-h-[80dvh] flex-col">
          <div className="flex items-center justify-between gap-3 border-b border-glass-border px-5 py-3">
            <h2 className="text-lg font-semibold text-heading">{title}</h2>
            <IconBtn label={t("b12.common.close")} onClick={onClose}><X aria-hidden className="size-5" /></IconBtn>
          </div>
          <div className="overflow-y-auto p-5">{children}</div>
        </div>
      )}
    </dialog>
  );
}

/** A row of mutually exclusive choices (theme, tool, size). Arrow keys move between them. */
export function Segmented<V extends string>({ label, value, options, onChange }: {
  label: string;
  value: V;
  options: { value: V; label: string; icon?: ReactNode }[];
  onChange: (v: V) => void;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex flex-wrap gap-1 rounded-full bg-surface-3 p-1">
      {options.map((o, i) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={value === o.value}
          tabIndex={value === o.value ? 0 : -1}
          onClick={() => onChange(o.value)}
          onKeyDown={(e) => {
            const dir = document.documentElement.dir === "rtl" ? -1 : 1;
            const step = e.key === "ArrowRight" ? dir : e.key === "ArrowLeft" ? -dir : e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0;
            if (!step) return;
            e.preventDefault();
            const next = options[(i + step + options.length) % options.length];
            onChange(next.value);
            (e.currentTarget.parentElement?.children[options.indexOf(next)] as HTMLElement | undefined)?.focus();
          }}
          className={`target inline-flex items-center gap-2 rounded-full px-4 text-sm font-medium ease-motion transition-colors ${value === o.value ? "bg-primary text-primary-foreground" : "text-heading hover:bg-surface-2"}`}
        >
          {o.icon}
          {o.label}
        </button>
      ))}
    </div>
  );
}

/** Screen-reader-only live region for short status updates ("Saved on this device"). */
export function LiveStatus({ children }: { children: ReactNode }) {
  return <p role="status" aria-live="polite" className="sr-only">{children}</p>;
}
