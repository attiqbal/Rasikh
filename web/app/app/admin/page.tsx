"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Copy, Pencil, Plus, Power, Search, Trash2, X } from "lucide-react";
import { ApiError, api, get, newKey, post, put } from "@/lib/api";
import { useMe } from "@/lib/session";
import { Button, ErrorNote } from "@/components/ui";
import { accessLength, price, usd, type SitePackage } from "@/lib/packages";

// Admin, for the owner (role "admin", set with `deploy/account.sh make-admin <email>`). Laid out
// like Mock Test Room's: one page, tabs along the top, plain forms. The server checks the role on
// every call; this page only hides itself from everyone else.

type Tab = "overview" | "orders" | "codes" | "packages" | "students" | "used";
const TABS: { key: Tab; label: string }[] = [
  { key: "overview", label: "Overview" },
  { key: "orders", label: "Orders" },
  { key: "codes", label: "Voucher codes" },
  { key: "packages", label: "Packages and prices" },
  { key: "students", label: "Students" },
  { key: "used", label: "Codes used" },
];

export default function Admin() {
  const { me } = useMe();
  const [tab, setTab] = useState<Tab>("overview");
  if (me.role !== "admin") {
    return (
      <div className="flex flex-col gap-3">
        <h1 className="font-display text-5xl uppercase leading-[0.85]">Admin</h1>
        <p className="text-muted-foreground">This page is for the owner&apos;s account only.</p>
      </div>
    );
  }
  return (
    // Wider than the student pages: tables need the room.
    <div className="relative left-1/2 w-[min(72rem,calc(100vw-2rem))] -translate-x-1/2"> {/* i18n-lint-ignore: centring, not direction */}
      <h1 className="font-display text-6xl uppercase leading-[0.85] tracking-[-0.04em] md:text-7xl">Admin</h1>
      <p className="mt-2 text-muted-foreground">Orders, packages, prices and voucher codes. Only you can see this page.</p>
      <div role="tablist" aria-label="Admin" className="-mx-1 mt-6 flex gap-2 overflow-x-auto px-1 pb-1">
        {TABS.map((t) => (
          <button
            key={t.key}
            role="tab"
            aria-selected={tab === t.key}
            onClick={() => setTab(t.key)}
            className={`min-h-11 shrink-0 rounded-full px-4 text-sm font-medium ${tab === t.key ? "bg-primary text-primary-foreground" : "bg-card text-heading hover:bg-[#333]"}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div className="mt-6">
        {tab === "overview" && <Overview go={setTab} />}
        {tab === "orders" && <Orders />}
        {tab === "codes" && <Codes />}
        {tab === "packages" && <Packages />}
        {tab === "students" && <Students />}
        {tab === "used" && <CodesUsed />}
      </div>
    </div>
  );
}

function useLoad<T>(path: string): [T | null, string | null, () => Promise<void>] {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    try {
      setData(await get<T>(path));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load.");
    }
  }, [path]);
  useEffect(() => {
    void load();
  }, [load]);
  return [data, error, load];
}

const panel = "rounded-[var(--radius-lg)] bg-card p-5 md:p-6";
const input = "min-h-11 w-full min-w-0 rounded-2xl border-2 border-border bg-background px-3 text-heading";
const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

// ------------------------------------------------------------------ Overview
type OverviewData = {
  accounts: number; students: number; students_with_package: number; active_packages: number;
  codes_used: number; discount_cents: number; live_codes: number; all_codes: number; revenue_cents: number;
  paid: number; needs_attention: number; refunded: number; disputed: number; pending: number;
};

function Overview({ go }: { go: (t: Tab) => void }) {
  const [d, error] = useLoad<OverviewData>("/admin/overview");
  if (!d) return error ? <ErrorNote message={error} /> : <p>Loading…</p>;
  const tiles: { label: string; value: string; note: string; tab?: Tab }[] = [
    { label: "Revenue", value: usd(d.revenue_cents), note: `${d.paid} paid · ${d.refunded} refunded · ${d.disputed} disputed`, tab: "orders" },
    { label: "Needs you", value: String(d.needs_attention), note: d.needs_attention ? "Paid, but no package given. Open Orders." : "Nothing is waiting", tab: "orders" },
    { label: "Given with codes", value: usd(d.discount_cents), note: `${d.codes_used} ${d.codes_used === 1 ? "code" : "codes"} used`, tab: "used" },
    { label: "Students", value: String(d.students), note: `${d.students_with_package} with a package · ${d.accounts} accounts`, tab: "students" },
    { label: "Live codes", value: String(d.live_codes), note: `of ${d.all_codes}`, tab: "codes" },
  ];
  return (
    <div className="flex flex-col gap-4">
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {tiles.map((t) => (
          <li key={t.label}>
            <button onClick={() => t.tab && go(t.tab)} disabled={!t.tab} className={`${panel} w-full text-start enabled:hover:ring-2 enabled:hover:ring-primary`}>
              <span className="eyebrow text-muted-foreground">{t.label}</span>
              <span className="mt-2 block font-display text-5xl leading-none text-heading">{t.value}</span>
              <span className="mt-2 block text-sm text-muted-foreground">{t.note}</span>
            </button>
          </li>
        ))}
      </ul>
      <p className="text-sm text-muted-foreground">
        Orders shows every payment, what each student has used (for the 20% refund rule), and lets you give a package or refund by hand. You can also give a package under Students.
      </p>
    </div>
  );
}

// ------------------------------------------------------------- Voucher codes
type Voucher = {
  id: string; code: string; kind: "percent" | "amount"; value: number; package_ids: string[];
  starts_on: string; ends_on: string | null; max_uses: number; uses: number; note: string; active: boolean;
  status: "live" | "off" | "scheduled" | "expired" | "used_up";
};
type Form = { code: string; kind: "percent" | "amount"; amount: string; package_ids: string[]; starts_on: string; ends_on: string; max_uses: string; note: string; active: boolean };

const today = () => new Date().toISOString().slice(0, 10);
const blank = (): Form => ({ code: "", kind: "percent", amount: "100", package_ids: [], starts_on: today(), ends_on: "", max_uses: "0", note: "", active: true });
const STATUS: Record<Voucher["status"], { label: string; cls: string }> = {
  live: { label: "Live", cls: "bg-primary text-primary-foreground" },
  off: { label: "Off", cls: "bg-muted text-muted-foreground" },
  scheduled: { label: "Starts later", cls: "border-2 border-hairline text-heading" },
  expired: { label: "Expired", cls: "bg-muted text-muted-foreground" },
  used_up: { label: "Used up", cls: "bg-muted text-muted-foreground" },
};

function toBody(f: Form) {
  return {
    code: f.code.trim(), kind: f.kind,
    value: f.kind === "percent" ? Math.round(Number(f.amount)) : Math.round(Number(f.amount) * 100),
    package_ids: f.package_ids, starts_on: f.starts_on || null, ends_on: f.ends_on || null,
    max_uses: Number(f.max_uses) || 0, note: f.note, active: f.active,
  };
}
function fromVoucher(v: Voucher, copy = false): Form {
  return {
    code: copy ? "" : v.code, kind: v.kind, amount: v.kind === "percent" ? String(v.value) : price(v.value),
    package_ids: v.package_ids, starts_on: copy ? today() : v.starts_on, ends_on: v.ends_on ?? "",
    max_uses: String(v.max_uses), note: v.note, active: copy ? true : v.active,
  };
}

function Codes() {
  const [data, error, load] = useLoad<{ vouchers: Voucher[] }>("/admin/vouchers");
  const [pk] = useLoad<{ packages: SitePackage[] }>("/admin/packages");
  const sold = (pk?.packages ?? []).filter((p) => p.kind !== "free");
  const [form, setForm] = useState<Form>(blank);
  const [editing, setEditing] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const names = (ids: string[]) => (ids.length ? ids.map((i) => sold.find((p) => p.id === i)?.name ?? i).join(", ") : "All packages");
  const set = (k: keyof Form, v: unknown) => setForm((f) => ({ ...f, [k]: v }));

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      const v = editing
        ? await put<Voucher>(`/admin/vouchers/${editing}`, toBody(form))
        : await post<Voucher>("/admin/vouchers", toBody(form));
      setMsg(editing ? `${v.code} saved.` : `${v.code} created. Give it out as it is.`);
      setForm(blank());
      setEditing(null);
      await load();
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : "Could not save the code.");
    }
  }
  async function act(fn: () => Promise<unknown>) {
    setErr(null);
    setMsg(null);
    try {
      await fn();
      await load();
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : "That did not work.");
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <form onSubmit={save} className={`${panel} flex flex-col gap-4`}>
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-xl font-semibold text-heading">{editing ? `Edit ${form.code}` : "Create a code"}</h2>
          {editing && (
            <button type="button" onClick={() => { setEditing(null); setForm(blank()); }} className="inline-flex min-h-10 items-center gap-1 rounded-full px-3 text-sm hover:bg-[#333]">
              <X aria-hidden className="size-4" /> Cancel
            </button>
          )}
        </div>
        <p className="text-sm text-muted-foreground">
          100% off makes a package free, and the student gets it as soon as they type the code. Leave the code empty for a random one.
        </p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <L label="Code">
            <input value={form.code} disabled={!!editing} onChange={(e) => set("code", e.target.value.toUpperCase())} placeholder="Empty for a random code" maxLength={32} className={`${input} font-mono uppercase placeholder:normal-case`} />
          </L>
          <L label="Discount">
            <span className="flex gap-2">
              <input type="number" min={1} max={form.kind === "percent" ? 100 : undefined} step={form.kind === "percent" ? 1 : 0.01} required value={form.amount} onChange={(e) => set("amount", e.target.value)} className={input} />
              <select value={form.kind} onChange={(e) => set("kind", e.target.value)} className={`${input} w-auto`}>
                <option value="percent">% off</option>
                <option value="amount">USD off</option>
              </select>
            </span>
          </L>
          <L label="Starts">
            <input type="date" value={form.starts_on} onChange={(e) => set("starts_on", e.target.value)} className={input} />
          </L>
          <L label="Ends (optional)">
            <input type="date" value={form.ends_on} onChange={(e) => set("ends_on", e.target.value)} className={input} />
          </L>
          <L label="Total uses (0 = no limit)">
            <input type="number" min={0} value={form.max_uses} onChange={(e) => set("max_uses", e.target.value)} className={input} />
          </L>
          <L label="Note (who it is for)">
            <input value={form.note} maxLength={120} onChange={(e) => set("note", e.target.value)} placeholder="e.g. Riverside School" className={input} />
          </L>
          <fieldset className="sm:col-span-2">
            <legend className="mb-1.5 text-sm font-medium text-heading">Works on (none ticked = all packages)</legend>
            <span className="flex flex-wrap gap-2">
              {sold.map((p) => {
                const on = form.package_ids.includes(p.id);
                return (
                  <label key={p.id} className={`inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-full border-2 px-3 text-sm ${on ? "border-primary text-heading" : "border-hairline text-muted-foreground"}`}>
                    <input type="checkbox" checked={on} onChange={() => set("package_ids", on ? form.package_ids.filter((i) => i !== p.id) : [...form.package_ids, p.id])} />
                    {p.name}
                  </label>
                );
              })}
            </span>
          </fieldset>
        </div>
        <ErrorNote message={err} />
        {msg && <p role="status" className="rounded-2xl bg-muted px-4 py-3 text-heading">{msg}</p>}
        <Button type="submit" className="sm:w-fit">{editing ? "Save code" : "Create code"}</Button>
      </form>

      <p className="text-sm text-muted-foreground">
        A code that has been used keeps its discount (duplicate it to offer a different one) and can be switched off but not deleted.
      </p>
      {error && <ErrorNote message={error} />}
      {data && data.vouchers.length === 0 && <p className={panel}>No codes yet.</p>}
      {data && data.vouchers.length > 0 && (
        <div className="overflow-x-auto rounded-[var(--radius-lg)] bg-card">
          <table className="w-full min-w-[52rem] text-start text-sm">
            <thead className="text-muted-foreground">
              <tr className="border-b border-hairline">
                {["Code", "Discount", "Works on", "Dates", "Used", "Status", ""].map((h) => (
                  <th key={h} scope="col" className="p-3 font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.vouchers.map((v) => (
                <tr key={v.id} className="border-b border-hairline last:border-0 align-top">
                  <th scope="row" className="p-3 font-normal">
                    <span className="block font-mono font-semibold text-heading">{v.code}</span>
                    {v.note && <span className="text-muted-foreground">{v.note}</span>}
                  </th>
                  <td className="p-3 text-heading">{v.kind === "percent" ? (v.value === 100 ? "Free" : `${v.value}%`) : usd(v.value)}</td>
                  <td className="p-3">{names(v.package_ids)}</td>
                  <td className="p-3">{day(v.starts_on)} – {v.ends_on ? day(v.ends_on) : "no end"}</td>
                  <td className="p-3 tabular-nums">{v.uses}{v.max_uses ? ` / ${v.max_uses}` : ""}</td>
                  <td className="p-3"><span className={`eyebrow rounded-full px-2.5 py-1 text-[0.7rem] ${STATUS[v.status].cls}`}>{STATUS[v.status].label}</span></td>
                  <td className="p-3">
                    <span className="flex justify-end gap-1">
                      <IconBtn label={`Edit ${v.code}`} onClick={() => { setEditing(v.id); setForm(fromVoucher(v)); window.scrollTo({ top: 0, behavior: "smooth" }); }}><Pencil /></IconBtn>
                      <IconBtn label={`Duplicate ${v.code}`} onClick={() => { setEditing(null); setForm(fromVoucher(v, true)); window.scrollTo({ top: 0, behavior: "smooth" }); }}><Copy /></IconBtn>
                      <IconBtn label={v.active ? `Switch ${v.code} off` : `Switch ${v.code} on`} onClick={() => act(() => put(`/admin/vouchers/${v.id}`, { ...toBody(fromVoucher(v)), active: !v.active }))}><Power /></IconBtn>
                      {v.uses === 0 && (
                        <IconBtn label={`Delete ${v.code}`} danger onClick={() => act(() => api("DELETE", `/admin/vouchers/${v.id}`))}><Trash2 /></IconBtn>
                      )}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

// -------------------------------------------------------- Packages and prices
type Row = Omit<SitePackage, "price_cents" | "access_days" | "bullets"> & { price: string; days: string; bulletText: string; isNew?: boolean };

function Packages() {
  const [data, error, load] = useLoad<{ packages: SitePackage[]; features: Record<string, string> }>("/admin/packages");
  const [rows, setRows] = useState<Row[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    if (data) setRows(data.packages.map((p) => ({ ...p, price: price(p.price_cents), days: p.access_days ? String(p.access_days) : "", bulletText: p.bullets.join("\n") })));
  }, [data]);
  const set = (i: number, k: keyof Row, v: unknown) => setRows((r) => r.map((row, j) => (j === i ? { ...row, [k]: v } : row)));

  async function save() {
    setErr(null);
    setMsg(null);
    try {
      await put("/admin/packages", {
        packages: rows.map((r) => ({
          id: r.id, kind: r.kind, name: r.name, label: r.label, summary: r.summary,
          price_cents: Math.round(Number(r.price || 0) * 100), access_days: r.kind === "free" || !r.days ? null : Number(r.days),
          features: r.features, bullets: r.bulletText.split("\n").map((b) => b.trim()).filter(Boolean),
          highlight: r.highlight, active: r.active, sort: r.sort,
        })),
      });
      setMsg("Saved. The Packages page shows the change within a minute. Students keep what they already have.");
      await load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Could not save.");
    }
  }
  function add(kind: "plan" | "addon") {
    const n = rows.length + 1;
    setRows((r) => [...r, { id: `${kind}_${n}`, kind, name: "", label: "", summary: "", price: "0", days: "30", features: [], bulletText: "", highlight: false, active: false, sort: n * 10, isNew: true }]);
  }

  if (!data) return error ? <ErrorNote message={error} /> : <p>Loading…</p>;
  const groups: { title: string; kinds: SitePackage["kind"][] }[] = [
    { title: "Free and study plans", kinds: ["free", "plan"] },
    { title: "Add-ons", kinds: ["addon"] },
  ];
  return (
    <div className="flex flex-col gap-5">
      <p className="text-sm text-muted-foreground">
        Everything about a package is set here: its name, price in USD, how long it lasts, what it unlocks and the lines students read.
        A change applies to new codes and purchases from the moment you save. Anything a student already has keeps its own end date.
      </p>
      <SiblingsDiscount />
      {groups.map((g) => (
        <section key={g.title} className="flex flex-col gap-3">
          <h2 className="font-display text-3xl uppercase leading-none">{g.title}</h2>
          {rows.map((r, i) =>
            g.kinds.includes(r.kind) ? (
              <div key={r.id} className={`${panel} grid gap-3 md:grid-cols-[1fr_1fr_8rem_8rem]`}>
                <L label="Name"><input value={r.name} onChange={(e) => set(i, "name", e.target.value)} maxLength={60} className={input} /></L>
                <L label="Label on the card"><input value={r.label} onChange={(e) => set(i, "label", e.target.value)} maxLength={40} placeholder="e.g. Most popular" className={input} /></L>
                <L label="Price (USD)">
                  <input type="number" min={0} step={0.01} disabled={r.kind === "free"} value={r.price} onChange={(e) => set(i, "price", e.target.value)} className={input} />
                </L>
                <L label="Lasts (days)">
                  {r.kind === "free" ? <span className="flex min-h-11 items-center text-muted-foreground">Always</span> : (
                    <input type="number" min={1} value={r.days} onChange={(e) => set(i, "days", e.target.value)} className={input} />
                  )}
                </L>
                <L label="One line under the price"><input value={r.summary} onChange={(e) => set(i, "summary", e.target.value)} maxLength={200} className={input} /></L>
                <L label="What students read (one per line)">
                  <textarea value={r.bulletText} rows={3} onChange={(e) => set(i, "bulletText", e.target.value)} className={`${input} py-2`} />
                </L>
                <fieldset className="md:col-span-2">
                  <legend className="mb-1.5 text-sm font-medium text-heading">Unlocks</legend>
                  {r.kind === "free" ? <span className="text-sm text-muted-foreground">Everything free. Nothing to unlock.</span> : (
                    <span className="flex flex-wrap gap-2">
                      {Object.entries(data.features).map(([key, label]) => {
                        const on = r.features.includes(key);
                        return (
                          <label key={key} className={`inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-full border-2 px-3 text-sm ${on ? "border-primary text-heading" : "border-hairline text-muted-foreground"}`}>
                            <input type="checkbox" checked={on} onChange={() => set(i, "features", on ? r.features.filter((f) => f !== key) : [...r.features, key])} />
                            {label}
                          </label>
                        );
                      })}
                    </span>
                  )}
                </fieldset>
                <div className="flex flex-wrap items-end gap-4 md:col-span-4">
                  <Check label="On sale (shown on the Packages page)" checked={r.active} disabled={r.kind === "free"} onChange={(v) => set(i, "active", v)} />
                  <Check label="Highlight this card" checked={r.highlight} onChange={(v) => set(i, "highlight", v)} />
                  <span className="text-xs text-muted-foreground">
                    {r.kind === "free" ? "Free tier" : `${usd(Math.round(Number(r.price || 0) * 100))} for ${accessLength(r.days ? Number(r.days) : null)}`} · id {r.id}
                  </span>
                </div>
              </div>
            ) : null,
          )}
          <button onClick={() => add(g.kinds.includes("plan") ? "plan" : "addon")} className="inline-flex min-h-11 w-fit items-center gap-2 rounded-full border-2 border-dashed border-hairline px-4 text-sm font-medium text-heading hover:border-primary">
            <Plus aria-hidden className="size-4" /> {g.kinds.includes("plan") ? "Add a plan" : "Add an add-on"}
          </button>
        </section>
      ))}
      <ErrorNote message={err} />
      {msg && <p role="status" className="rounded-2xl bg-muted px-4 py-3 text-heading">{msg}</p>}
      <div className="pb-safe sticky bottom-24 md:bottom-4">
        <Button onClick={save} className="w-full">Save packages</Button>
      </div>
    </div>
  );
}

// ----------------------------------------------------------------- Students
type Account = {
  id: string; email: string; role: string; account_type: string; status: string; created_at: string;
  students: { id: string; nickname: string; age_band: string; packages: { id: string; name: string; ends_at: string | null; source: string }[] }[];
};

function Students() {
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  const [data, error, load] = useLoad<{ accounts: Account[] }>(`/admin/students?q=${encodeURIComponent(query)}`);
  const [pk] = useLoad<{ packages: SitePackage[] }>("/admin/packages");
  const sold = (pk?.packages ?? []).filter((p) => p.kind !== "free");
  const [err, setErr] = useState<string | null>(null);

  async function give(sid: string, pkg: string) {
    setErr(null);
    try {
      await post(`/admin/students/${sid}/packages`, { package_id: pkg }, newKey("give"));
      await load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Could not give the package.");
    }
  }
  async function takeBack(gid: string) {
    setErr(null);
    try {
      await api("DELETE", `/admin/grants/${gid}`);
      await load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Could not take it back.");
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <form onSubmit={(e) => { e.preventDefault(); setQuery(q); }} className="flex gap-2">
        <label className="sr-only" htmlFor="admin-search">Search by email</label>
        <input id="admin-search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search by email" className={`${input} rounded-full px-5`} />
        <Button type="submit" variant="ghost"><Search aria-hidden className="size-4" /> Search</Button>
      </form>
      <ErrorNote message={err ?? error} />
      {data?.accounts.length === 0 && <p className={panel}>No accounts found.</p>}
      {data?.accounts.map((a) => (
        <div key={a.id} className={panel}>
          <p className="flex flex-wrap items-baseline justify-between gap-2">
            <span className="font-semibold text-heading">{a.email}</span>
            <span className="text-xs text-muted-foreground">
              {a.account_type} · {a.status}{a.role === "admin" ? " · admin" : ""} · joined {day(a.created_at)}
            </span>
          </p>
          {a.students.length === 0 && <p className="mt-2 text-sm text-muted-foreground">No students yet.</p>}
          <ul className="mt-3 grid gap-2">
            {a.students.map((s) => (
              <li key={s.id} className="flex flex-col gap-2 rounded-2xl bg-background p-3 md:flex-row md:items-center md:justify-between">
                <span>
                  <span className="font-medium text-heading">{s.nickname}</span>
                  <span className="text-sm text-muted-foreground"> · {s.age_band}</span>
                  <span className="mt-1 flex flex-wrap gap-1.5">
                    {s.packages.length === 0 && <span className="text-sm text-muted-foreground">Free package</span>}
                    {s.packages.map((g) => (
                      <span key={g.id} className="inline-flex items-center gap-1 rounded-full bg-muted py-1 ps-3 pe-1 text-xs text-heading">
                        {g.name}{g.ends_at ? ` until ${day(g.ends_at)}` : ""}
                        <button onClick={() => takeBack(g.id)} aria-label={`Take back ${g.name} from ${s.nickname}`} className="grid size-6 place-items-center rounded-full hover:bg-[#444]">
                          <X aria-hidden className="size-3.5" />
                        </button>
                      </span>
                    ))}
                  </span>
                </span>
                <GiveMenu packages={sold} onGive={(p) => give(s.id, p)} who={s.nickname} />
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

function GiveMenu({ packages, onGive, who }: { packages: SitePackage[]; onGive: (id: string) => void; who: string }) {
  const [pick, setPick] = useState("");
  return (
    <span className="flex gap-2">
      <label className="sr-only" htmlFor={`give-${who}`}>Package to give {who}</label>
      <select id={`give-${who}`} value={pick} onChange={(e) => setPick(e.target.value)} className={`${input} rounded-full`}>
        <option value="">Give a package…</option>
        {packages.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
      </select>
      <Button variant="ghost" disabled={!pick} onClick={() => { onGive(pick); setPick(""); }} className="px-4">Give</Button>
    </span>
  );
}

// --------------------------------------------------------------- Codes used
type Used = { id: string; code: string; email: string; student: string; package_id: string; price_cents: number; discount_cents: number; at: string };

// -------------------------------------------------------------------- Orders
type OrderRowT = {
  id: string; ref: string; email: string; student: string; package: string; status: string; note: string;
  price_cents: number; discount_cents: number; amount_cents: number; refunded_cents: number; created_at: string; paid_at: string | null;
  usage: { percent: number; basis: string; refundable: boolean }; can_fulfil: boolean; can_refund: boolean;
};
const ORDER_STATUS: Record<string, string> = {
  pending: "Waiting for payment", paid: "Paid", paid_unfulfilled: "Paid, needs you", expired: "Expired",
  failed: "Failed", refunded: "Refunded", disputed: "Disputed",
};
const PAGE = 50;

/** Every order, newest first. Money and access are decided on the server; the buttons here only
 *  ask it to give a package or refund. Refund asks twice and carries an Idempotency-Key. */
function Orders() {
  const [status, setStatus] = useState("");
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [data, error, load] = useLoad<{ orders: OrderRowT[]; total: number }>(
    `/admin/orders?status=${encodeURIComponent(status)}&q=${encodeURIComponent(query)}&limit=${PAGE}&offset=${offset}`,
  );
  const [err, setErr] = useState<string | null>(null);
  const [sure, setSure] = useState<string | null>(null);
  const [keys] = useState<Record<string, string>>({});

  async function act(id: string, what: "fulfil" | "refund") {
    setErr(null);
    try {
      if (what === "refund") {
        keys[id] ??= newKey("refund");
        await post(`/admin/orders/${id}/refund`, {}, keys[id]);
      } else {
        await post(`/admin/orders/${id}/fulfil`, {});
      }
      setSure(null);
      await load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "That did not work. Try again.");
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <form onSubmit={(e) => { e.preventDefault(); setOffset(0); setQuery(q); }} className="flex flex-wrap gap-2">
        <label className="sr-only" htmlFor="orders-status">Status</label>
        <select id="orders-status" value={status} onChange={(e) => { setOffset(0); setStatus(e.target.value); }} className={`${input} w-auto rounded-full px-4`}>
          <option value="">All orders</option>
          {Object.entries(ORDER_STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <label className="sr-only" htmlFor="orders-search">Search by email</label>
        <input id="orders-search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search by email" className={`${input} min-w-48 flex-1 rounded-full px-5`} />
        <Button type="submit" variant="ghost"><Search aria-hidden className="size-4" /> Search</Button>
      </form>
      <ErrorNote message={err ?? error} />
      {data && data.orders.length === 0 && <p className={panel}>No orders yet.</p>}
      {data && data.orders.length > 0 && (
        <div className="overflow-x-auto rounded-[var(--radius-lg)] bg-card">
          <table className="w-full min-w-[56rem] text-start text-sm">
            <caption className="sr-only">Orders, newest first</caption>
            <thead className="text-muted-foreground">
              <tr className="border-b border-hairline">
                {["Order", "Account and student", "Package", "Status", "Paid", "Used", "Actions"].map((h) => <th key={h} scope="col" className="p-3 font-medium">{h}</th>)}
              </tr>
            </thead>
            <tbody>
              {data.orders.map((o) => (
                <tr key={o.id} className="border-b border-hairline align-top last:border-0">
                  <td className="p-3"><span className="font-mono text-heading">{o.ref}</span><br />{day(o.created_at)}</td>
                  <td className="p-3">{o.email}<br /><span className="text-muted-foreground">{o.student || "student deleted"}</span></td>
                  <td className="p-3">{o.package}</td>
                  <td className="p-3">
                    <span className={`rounded-full px-2.5 py-1 text-xs ${o.status === "paid_unfulfilled" ? "bg-primary text-primary-foreground" : "bg-muted text-heading"}`}>{ORDER_STATUS[o.status] ?? o.status}</span>
                    {o.note && <span className="mt-1 block text-xs text-muted-foreground">{o.note}</span>}
                  </td>
                  <td className="p-3 tabular-nums text-heading">
                    {usd(o.amount_cents)}
                    {o.discount_cents > 0 && <span className="block text-xs text-muted-foreground">{usd(o.discount_cents)} off</span>}
                    {o.refunded_cents > 0 && <span className="block text-xs text-muted-foreground">{usd(o.refunded_cents)} refunded</span>}
                  </td>
                  <td className="p-3 tabular-nums">
                    {o.paid_at ? (
                      <span title="The 20% rule in the Terms" className={o.usage.refundable ? "text-heading" : "text-danger"}>
                        {o.usage.percent}%{o.usage.refundable ? "" : " (over 20%)"}
                      </span>
                    ) : "–"}
                  </td>
                  <td className="p-3">
                    <span className="flex flex-wrap gap-2">
                      {o.can_fulfil && <Button variant="ghost" onClick={() => act(o.id, "fulfil")}>Give package</Button>}
                      {o.can_refund && sure !== o.id && <Button variant="ghost" onClick={() => setSure(o.id)}>Refund</Button>}
                      {o.can_refund && sure === o.id && (
                        <>
                          <Button onClick={() => act(o.id, "refund")}>Yes, refund {usd(o.amount_cents)}</Button>
                          <Button variant="ghost" onClick={() => setSure(null)}>Cancel</Button>
                        </>
                      )}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && data.total > PAGE && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <Button variant="ghost" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Newer</Button>
          <span>{offset + 1} to {Math.min(offset + PAGE, data.total)} of {data.total}</span>
          <Button variant="ghost" disabled={offset + PAGE >= data.total} onClick={() => setOffset(offset + PAGE)}>Older</Button>
        </div>
      )}
      <p className="text-sm text-muted-foreground">
        Refund returns the whole payment through Stripe and takes the package back. The usage figure follows the rule in the Terms (no refund once more than 20% is used); it is a guide, and the decision is yours.
      </p>
    </div>
  );
}

function CodesUsed() {
  const [data, error] = useLoad<{ codes_used: Used[] }>("/admin/codes-used");
  if (!data) return error ? <ErrorNote message={error} /> : <p>Loading…</p>;
  if (data.codes_used.length === 0) return <p className={panel}>No codes have been used yet.</p>;
  return (
    <div className="overflow-x-auto rounded-[var(--radius-lg)] bg-card">
      <table className="w-full min-w-[40rem] text-start text-sm">
        <thead className="text-muted-foreground">
          <tr className="border-b border-hairline">
            {["When", "Code", "Account", "Student", "Package", "Discount"].map((h) => <th key={h} scope="col" className="p-3 font-medium">{h}</th>)}
          </tr>
        </thead>
        <tbody>
          {data.codes_used.map((u) => (
            <tr key={u.id} className="border-b border-hairline last:border-0">
              <td className="p-3">{day(u.at)}</td>
              <td className="p-3 font-mono text-heading">{u.code}</td>
              <td className="p-3">{u.email}</td>
              <td className="p-3">{u.student}</td>
              <td className="p-3">{u.package_id}</td>
              <td className="p-3 tabular-nums text-heading">{usd(u.discount_cents)} of {usd(u.price_cents)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ---------------------------------------------------------- Siblings discount
type Siblings = { percent: number; rule: string; max_percent: number };

/** The percent the second and later student of a family gets off. The server applies it at
 *  payment (billing/siblings.py); this card only sets the number. */
function SiblingsDiscount() {
  const [data, error, load] = useLoad<Siblings>("/admin/siblings-discount");
  const [value, setValue] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    if (data) setValue(String(data.percent));
  }, [data]);
  if (!data) return error ? <ErrorNote message={error} /> : null;
  const n = Number(value);
  const valid = value.trim() !== "" && Number.isInteger(n) && n >= 0 && n <= data.max_percent;

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      const r = await put<Siblings>("/admin/siblings-discount", { percent: n });
      setMsg(r.percent === 0 ? "Saved. The siblings discount is switched off." : `Saved. Brothers and sisters now get ${r.percent}% off.`);
      await load();
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : "Could not save.");
    }
  }

  return (
    <form onSubmit={save} className={`${panel} flex flex-col gap-3`}>
      <h2 className="font-display text-3xl uppercase leading-none">Siblings discount</h2>
      <p className="text-sm text-muted-foreground">
        Taken off by itself at payment. The first student of a family to buy a study plan or the AI tutor pays the full price.
        Every other student on the same parent account gets this percent off any study plan and any AI tutor package.
        It never adds to a voucher code: the bigger of the two is used. Set 0 to switch it off.
      </p>
      <div className="flex flex-wrap items-end gap-3">
        <L label="Percent off">
          <input
            value={value}
            onChange={(e) => setValue(e.target.value)}
            inputMode="numeric"
            aria-describedby="siblings-range"
            className={`${input} w-28`}
          />
        </L>
        <Button type="submit" disabled={!valid || n === data.percent}>Save</Button>
        <span id="siblings-range" className="pb-3 text-sm text-muted-foreground">
          0 to {data.max_percent}. Now: {data.percent === 0 ? "switched off" : `${data.percent}%`}.
        </span>
      </div>
      <ErrorNote message={err} />
      {msg && <p role="status" className="text-sm text-primary">{msg}</p>}
    </form>
  );
}

// ------------------------------------------------------------------ helpers
function L({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="grid content-start gap-1.5 text-sm font-medium text-heading">
      {label}
      {children}
    </label>
  );
}

function Check({ label, checked, disabled, onChange }: { label: string; checked: boolean; disabled?: boolean; onChange: (v: boolean) => void }) {
  return (
    <label className="inline-flex min-h-10 items-center gap-2 text-sm text-heading">
      <input type="checkbox" checked={checked} disabled={disabled} onChange={(e) => onChange(e.target.checked)} />
      {label}
    </label>
  );
}

function IconBtn({ label, onClick, children, danger }: { label: string; onClick: () => void; children: ReactNode; danger?: boolean }) {
  return (
    <button onClick={onClick} aria-label={label} title={label} className={`grid size-10 place-items-center rounded-full [&>svg]:size-4 ${danger ? "text-danger hover:bg-danger hover:text-background" : "hover:bg-[#333]"}`}>
      {children}
    </button>
  );
}
