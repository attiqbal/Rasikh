// Ways into the pages below a home page, as cards with an icon: easier to find and to tap than a
// list of links. Two in a row on a phone, more on wider screens. Groups carry a small heading.
import Link from "next/link";
import type { ReactNode } from "react";
import { ChevronRight, type LucideIcon } from "lucide-react";

export type Tile = { href: string; label: string; icon: LucideIcon; /** One short fact under the label. */ note?: string; strong?: boolean };

export function TileItem({ tile: x }: { tile: Tile }) {
  return (
    <li>
      <Link href={x.href} className={`flex h-full min-h-24 flex-col justify-between gap-3 rounded-[var(--radius-lg)] border p-4 transition-colors ${x.strong ? "border-primary bg-surface-2 hover:bg-surface-3" : "border-hairline bg-surface-1 hover:border-primary hover:bg-surface-2"}`}>
        <x.icon aria-hidden className="size-6 text-primary" />
        <span className="flex flex-col">
          <span className="break-words font-semibold leading-snug text-heading">{x.label}</span>
          {x.note && <span className="text-sm text-muted-foreground">{x.note}</span>}
        </span>
      </Link>
    </li>
  );
}

/** `children`: tiles that decide for themselves whether to show (each a `TileItem`). */
export function LinkTiles({ tiles, label, children }: { tiles: Tile[]; label: string; children?: ReactNode }) {
  if (tiles.length === 0 && !children) return null;
  return (
    <nav aria-label={label}>
      <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {tiles.map((x) => (
          <TileItem key={x.href} tile={x} />
        ))}
        {children}
      </ul>
    </nav>
  );
}

/** A longer set of links, as one card of rows with icons under a heading. */
export function LinkRows({ title, rows }: { title: string; rows: Tile[] }) {
  if (rows.length === 0) return null;
  return (
    <section className="rounded-[var(--radius-lg)] border border-hairline bg-surface-1 p-2">
      <h3 className="px-3 pb-1 pt-3 font-semibold text-heading">{title}</h3>
      <ul>
        {rows.map((x) => (
          <li key={x.href}>
            <Link href={x.href} className="flex min-h-12 items-center gap-3 rounded-[var(--radius-md)] px-3 hover:bg-surface-3">
              <x.icon aria-hidden className="size-5 shrink-0 text-primary" />
              <span className="min-w-0 flex-1 py-2 leading-snug">{x.label}</span>
              <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground rtl:-scale-x-100" />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
