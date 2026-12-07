"use client";

import { useEffect, useState } from "react";
import { CalendarClock, CreditCard, Gift, PartyPopper, Users } from "lucide-react";
import { ApiError, get, post } from "@/lib/api";
import { useMe } from "@/lib/session";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote } from "@/components/ui";
import { accessLengthKey, usd, type SitePackage } from "@/lib/packages";
import { useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";

// "Packages and codes": what each student has and until when, and a box to use a voucher code.
// The server decides whether a code works and what it unlocks (invariant 1); this page only
// shows the answer in plain words.

type Grant = { id: string; package_id: string; name: string; source: string; starts_at: string; ends_at: string | null };
type Offer = { percent: number; applies: boolean; prices: Record<string, { discount_cents: number; to_pay_cents: number }> };
type OrderRow = { id: string; package: string; status: string };
type Mine = { current: Grant[]; past: Grant[]; features: string[]; siblings_discount?: Offer };

const day = (iso: string) => new Date(iso).toLocaleDateString(typeof document === "undefined" ? undefined : document.documentElement.lang || undefined, { day: "numeric", month: "long", year: "numeric" });
const len = (days: number | null, t: (k: string, v?: Record<string, string | number>) => string) => {
  const l = accessLengthKey(days);
  return t(`pkgs.length.${l.key}`, { n: l.n });
};

export default function MyPackages() {
  const { me } = useMe();
  const t = useT();
  const students = me.students.filter((s) => s.consents.guardian_consent);
  const [packages, setPackages] = useState<SitePackage[]>([]);
  const [mine, setMine] = useState<Record<string, Mine>>({});
  const [stuck, setStuck] = useState<string[]>([]);
  const justPaid = typeof window !== "undefined" && new URLSearchParams(window.location.search).get("paid") === "1";

  async function load() {
    const all = await Promise.all(students.map(async (s) => [s.id, await get<Mine>(`/students/${s.id}/packages`)] as const));
    setMine(Object.fromEntries(all));
    // A payment that arrived but did not give a package: say so, rather than leave a buyer waiting.
    const orders = await Promise.all(students.map((s) => get<{ orders: OrderRow[] }>(`/students/${s.id}/orders`).catch(() => ({ orders: [] }))));
    setStuck(orders.flatMap((o) => o.orders).filter((o) => o.status === "paid_unfulfilled").map((o) => o.package));
  }
  useEffect(() => {
    void get<{ packages: SitePackage[] }>("/packages").then((r) => setPackages(r.packages));
    void load();
    // Coming back from Stripe: the package arrives when Stripe's confirmation reaches us, usually
    // within seconds, so look again a few times.
    if (!justPaid) return;
    let tries = 0;
    const timer = window.setInterval(() => {
      tries += 1;
      void load();
      if (tries >= 10) window.clearInterval(timer);
    }, 3000);
    return () => window.clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow={t("nav.account")} title={t("nav.packages")}>
        {t("pkgs.intro")}
      </PageTitle>

      {justPaid && (
        <p role="status" className="flex items-center gap-2 rounded-[var(--radius-md)] bg-primary px-4 py-3 font-medium text-primary-foreground">
          <PartyPopper aria-hidden className="size-5" /> {t("pkgs.paid")}
        </p>
      )}
      {stuck.length > 0 && (
        <p role="alert" className="rounded-[var(--radius-md)] border-2 border-primary px-4 py-3 text-heading">
          {t("pkgs.stuck", { packages: stuck.join(t("tracker.listJoin")) })}
        </p>
      )}
      <PayBox students={students} packages={packages} offers={Object.fromEntries(Object.entries(mine).map(([id, m]) => [id, m.siblings_discount]))} onDone={load} />
      <RedeemBox students={students} packages={packages} onDone={load} />

      {students.length === 0 && (
        <Card>{t("pkgs.needGuardian")}</Card>
      )}
      {students.map((s) => {
        const m = mine[s.id];
        return (
          <Card key={s.id} className="flex flex-col gap-4">
            <h2 className="font-display text-3xl leading-[0.9]">{s.nickname}</h2>
            {!m ? (
              <p className="text-muted-foreground">{t("common.loading")}</p>
            ) : m.current.length === 0 ? (
              <p className="text-muted-foreground">
                {t("pkgs.free")}{" "}
                <a href="/packages" className="font-medium text-primary underline underline-offset-4">{t("pkgs.whatAdds")}</a>
              </p>
            ) : (
              <ul className="grid gap-3 sm:grid-cols-2">
                {m.current.map((g) => (
                  <li key={g.id} className="rounded-[var(--radius-md)] bg-background p-4">
                    <span className="eyebrow text-primary">{t("pkgs.active")}</span>
                    <span className="mt-2 block text-lg font-semibold text-heading">{g.name}</span>
                    <span className="mt-1 flex items-center gap-1.5 text-sm text-muted-foreground">
                      <CalendarClock aria-hidden className="size-4" />
                      {g.ends_at ? t("pkgs.untilDate", { date: day(g.ends_at) }) : t("pkgs.noEnd")}
                    </span>
                    {g.package_id.startsWith("ai_") ? null : (
                      <a href={`/app/s/${s.id}/plan`} className="mt-3 inline-block text-sm font-medium text-primary underline underline-offset-4">
                        {t("pkgs.openPlan")}
                      </a>
                    )}
                  </li>
                ))}
              </ul>
            )}
            {m && m.past.length > 0 && (
              <p className="text-sm text-muted-foreground">
                {t("pkgs.ended", { list: m.past.map((g) => `${g.name} (${g.ends_at ? day(g.ends_at) : ""})`).join(t("tracker.listJoin")) })}
              </p>
            )}
          </Card>
        );
      })}
      <a href="/packages" className="text-center text-sm font-medium text-primary underline underline-offset-4">
        {t("pkgs.all")}
      </a>
    </div>
  );
}

function RedeemBox({ students, packages, onDone }: { students: { id: string; nickname: string }[]; packages: SitePackage[]; onDone: () => Promise<void> }) {
  const sold = packages.filter((p) => p.kind !== "free");
  const params = typeof window === "undefined" ? null : new URLSearchParams(window.location.search);
  const [code, setCode] = useState(() => (params?.get("code") ?? "").toUpperCase());
  const [pkg, setPkg] = useState(() => params?.get("package") ?? "");
  const [sid, setSid] = useState(students[0]?.id ?? "");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const chosen = pkg || sold.find((p) => p.highlight)?.id || sold[0]?.id || "";
  const t = useT();

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setDone(null);
    setBusy(true);
    try {
      const g = await post<{ name: string; ends_at: string | null }>(`/students/${sid}/redeem`, { code, package_id: chosen });
      const who = students.find((s) => s.id === sid)?.nickname ?? "";
      setDone(g.ends_at ? t("pkgs.nowOnUntil", { name: g.name, who, date: day(g.ends_at) }) : t("pkgs.nowOn", { name: g.name, who }));
      setCode("");
      await onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("pkgs.codeFailed"));
    } finally {
      setBusy(false);
    }
  }

  if (students.length === 0) return null;
  return (
    <form onSubmit={submit} className="flex flex-col gap-4 rounded-[var(--radius-lg)] border-2 border-dashed border-hairline p-5">
      <div className="flex items-center gap-3">
        <span aria-hidden className="grid size-11 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground">
          <Gift className="size-5" />
        </span>
        <span>
          <span className="block font-semibold text-heading">{t("plan.voucher")}</span>
          <span className="text-sm text-muted-foreground">{t("pkgs.voucherBlurb")}</span>
        </span>
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        <label className="grid gap-1.5 text-sm font-medium text-heading">
          {t("codeBox.code")}
          <input
            value={code}
            dir="ltr"
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            required
            maxLength={40}
            autoComplete="off"
            spellCheck={false}
            className="min-h-12 w-full min-w-0 rounded-full border-2 border-border bg-background px-4 font-mono uppercase tracking-wider text-heading"
          />
        </label>
        <label className="grid gap-1.5 text-sm font-medium text-heading">
          {t("pkgs.package")}
          <select value={chosen} onChange={(e) => setPkg(e.target.value)} className="min-h-12 w-full min-w-0 rounded-full border-2 border-border bg-background px-4 text-heading">
            {sold.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({usd(p.price_cents)}, {len(p.access_days, t)})
              </option>
            ))}
          </select>
        </label>
        <label className="grid gap-1.5 text-sm font-medium text-heading">
          {t("codeBox.for")}
          <select value={sid} onChange={(e) => setSid(e.target.value)} className="min-h-12 w-full min-w-0 rounded-full border-2 border-border bg-background px-4 text-heading">
            {students.map((s) => (
              <option key={s.id} value={s.id}>{s.nickname}</option>
            ))}
          </select>
        </label>
      </div>
      <ErrorNote message={error} />
      {done && (
        <p role="status" className="flex items-center gap-2 rounded-[var(--radius-md)] bg-primary px-4 py-3 font-medium text-primary-foreground">
          <PartyPopper aria-hidden className="size-5" /> {done}
        </p>
      )}
      <Button type="submit" disabled={busy || !code} className="sm:w-fit">
        {busy ? t("practice.checking") : t("codeBox.use")}
      </Button>
    </form>
  );
}

type Checkout = { url?: string; free?: boolean; grant?: { name: string; ends_at: string | null } };

/** Pay by card. The server sets the price and the code's discount; Stripe takes the payment. */
function PayBox({ students, packages, offers, onDone }: { students: { id: string; nickname: string }[]; packages: SitePackage[]; offers: Record<string, Offer | undefined>; onDone: () => Promise<void> }) {
  const sold = packages.filter((p) => p.kind !== "free");
  const params = typeof window === "undefined" ? null : new URLSearchParams(window.location.search);
  const [enabled, setEnabled] = useState(false);
  const t = useT();
  const [pkg, setPkg] = useState(() => params?.get("package") ?? "");
  const [sid, setSid] = useState(students[0]?.id ?? "");
  const [code, setCode] = useState(() => (params?.get("code") ?? "").toUpperCase());
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // UK and EU buyers have 14 days to cancel digital content unless they ask for access to start
  // now and accept losing that right. The server refuses a paid checkout without this tick and
  // keeps the wording's version with the order (START_NOW_TERMS in backend billing/payments.py).
  const [startNow, setStartNow] = useState(false);
  // What the code takes off, asked of the server when the box loses focus (codes are rate-limited,
  // so not on every key).
  const [quote, setQuote] = useState<{ to_pay_cents: number; discount_cents: number; price_cents: number; free: boolean } | null>(null);
  const [codeNote, setCodeNote] = useState<string | null>(null);
  useEffect(() => {
    void get<{ enabled: boolean }>("/payments/status").then((r) => setEnabled(r.enabled)).catch(() => setEnabled(false));
  }, []);
  const chosen = sold.find((p) => p.id === pkg) ?? sold.find((p) => p.highlight) ?? sold[0];
  // The siblings discount for the chosen student, as the server worked it out. The server sets
  // the amount again at payment, so this is only what the page shows.
  const offer = offers[sid]?.applies ? offers[sid] : undefined;
  const family = (id: string) => offer?.prices[id];
  const familyPay = chosen ? (family(chosen.id)?.to_pay_cents ?? chosen.price_cents) : 0;
  // A code never stacks with the siblings discount: the bigger of the two applies.
  const toPay = quote && code ? Math.min(familyPay, quote.to_pay_cents) : familyPay;

  async function checkCode(c = code, pid = chosen?.id) {
    setQuote(null);
    setCodeNote(null);
    if (!c.trim() || !pid) return;
    try {
      setQuote(await post(`/packages/check-code`, { code: c, package_id: pid }));
    } catch (err) {
      setCodeNote(err instanceof ApiError ? err.message : t("pkgs.checkFailed"));
    }
  }

  async function pay(e: React.FormEvent) {
    e.preventDefault();
    if (!chosen) return;
    setError(null);
    setDone(null);
    setBusy(true);
    try {
      const r = await post<Checkout>(`/students/${sid}/checkout`, { package_id: chosen.id, code, start_now: startNow });
      if (r.url) {
        window.location.assign(r.url); // off to Stripe; the page is left on purpose
        return;
      }
      setDone(r.grant?.ends_at ? t("pkgs.onAccountUntil", { name: r.grant?.name ?? chosen.name, date: day(r.grant.ends_at) }) : t("pkgs.onAccount", { name: r.grant?.name ?? chosen.name }));
      setCode("");
      await onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("pkgs.payFailed"));
    } finally {
      setBusy(false);
    }
  }

  if (students.length === 0 || !enabled || !chosen) return null;
  return (
    <form onSubmit={pay} className="flex flex-col gap-4 rounded-[var(--radius-lg)] border-2 border-primary p-5">
      <div className="flex items-center gap-3">
        <span aria-hidden className="grid size-11 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground">
          <CreditCard className="size-5" />
        </span>
        <span>
          <span className="block font-semibold text-heading">{t("pkgs.buy")}</span>
          <span className="text-sm text-muted-foreground">{t("pkgs.buyBlurb")}</span>
        </span>
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        <label className="grid gap-1.5 text-sm font-medium text-heading">
          {t("pkgs.package")}
          <select value={chosen.id} onChange={(e) => { setPkg(e.target.value); void checkCode(code, e.target.value); }} className="min-h-12 w-full min-w-0 rounded-full border-2 border-border bg-background px-4 text-heading">
            {sold.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({usd(family(p.id)?.to_pay_cents ?? p.price_cents)}, {len(p.access_days, t)})
              </option>
            ))}
          </select>
        </label>
        <label className="grid gap-1.5 text-sm font-medium text-heading">
          {t("codeBox.for")}
          <select value={sid} onChange={(e) => setSid(e.target.value)} className="min-h-12 w-full min-w-0 rounded-full border-2 border-border bg-background px-4 text-heading">
            {students.map((s) => (
              <option key={s.id} value={s.id}>{s.nickname}</option>
            ))}
          </select>
        </label>
        <label className="grid gap-1.5 text-sm font-medium text-heading">
          {t("pkgs.codeOptional")}
          <input
            value={code}
            dir="ltr"
            onChange={(e) => { setCode(e.target.value.toUpperCase()); setQuote(null); setCodeNote(null); }}
            onBlur={() => void checkCode()}
            maxLength={40}
            autoComplete="off"
            spellCheck={false}
            className="min-h-12 w-full min-w-0 rounded-full border-2 border-border bg-background px-4 font-mono uppercase tracking-wider text-heading"
          />
        </label>
      </div>
      {codeNote && <p role="status" className="text-sm text-danger">{codeNote}</p>}
      {quote && code && (
        <p role="status" className="rounded-[var(--radius-md)] bg-background px-4 py-3 text-sm text-heading">
          {t("pkgs.codeApplied", { name: chosen.name, price: quote.free ? t("pkgs.freeWord") : usd(quote.to_pay_cents), was: usd(quote.price_cents) })}
        </p>
      )}
      {offer && (
        <p role="status" className="flex items-start gap-2 rounded-[var(--radius-md)] bg-background px-4 py-3 text-sm text-heading">
          <Users aria-hidden className="mt-0.5 size-4 shrink-0 text-primary" />
          <span>
            {t("pkgs.siblings", { who: students.find((s) => s.id === sid)?.nickname ?? t("pkgs.thisStudent"), percent: offer.percent })}{" "}
            {family(chosen.id)
              ? t("pkgs.siblingsPrice", { name: chosen.name, price: usd(toPay), was: usd(chosen.price_cents) })
              : t("pkgs.siblingsNot", { name: chosen.name })}
            {" "}{t("pkgs.siblingsAuto")}
          </span>
        </p>
      )}
      <ErrorNote message={error} />
      {done && (
        <p role="status" className="flex items-center gap-2 rounded-[var(--radius-md)] bg-primary px-4 py-3 font-medium text-primary-foreground">
          <PartyPopper aria-hidden className="size-5" /> {done}
        </p>
      )}
      <label className="flex items-start gap-3 text-sm text-heading">
        <input
          type="checkbox"
          required
          checked={startNow}
          onChange={(e) => setStartNow(e.target.checked)}
          className="mt-0.5 size-5 shrink-0"
        />
        <span>
          {t("pkgs.startNow")}{" "}
          <a href="/legal/terms#9-payments" className="font-medium text-primary underline underline-offset-4">
            {t("pkgs.refundTerms")}
          </a>
        </span>
      </label>
      <p className="text-sm text-muted-foreground">
        {richT(t("pkgs.buying", { access: chosen.access_days === null ? t("pkgs.noEndLower") : t("pkgs.ofAccess", { length: len(chosen.access_days, t) }) }), {
          name: <strong className="text-heading">{chosen.name}</strong>,
          who: <strong className="text-heading">{students.find((s) => s.id === sid)?.nickname ?? t("pkgs.thisStudentLower")}</strong>,
        })}
      </p>
      <Button type="submit" disabled={busy} className="sm:w-fit">
        {busy ? t("pkgs.openingStripe") : quote?.free && code ? t("pkgs.getFree", { name: chosen.name }) : t("pkgs.pay", { price: usd(toPay) })}
      </Button>
    </form>
  );
}
