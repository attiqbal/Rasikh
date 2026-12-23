"use client";

// Rasikh staff set up authorities and schools here, and name the first person who runs each one.
// Everything after that (classes, staff, settings) belongs to the school. The page shows names
// and reference data only; staff cannot see a school's pupils.

import { useMemo, useState, type FormEvent } from "react";
import Link from "next/link";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { PageHead, Select, Tick } from "@/components/ui/page";
import { useLocale, useT } from "@/components/i18n-provider";
import { useMe } from "@/lib/session";
import { CURRICULA, formKey, staffApi, type Authority, type StaffSchool } from "@/lib/staff-api";
import { useLoad } from "@/lib/use-load";

type Act = (action: () => Promise<unknown>) => Promise<boolean>;

export default function StaffSchools() {
  const t = useT();
  const { me } = useMe();
  if (me.role !== "admin") return <PageHead title={t("staff.schoolsTitle")} intro={t("staff.only")} />;
  return <Inner />;
}

function useName() {
  const locale = useLocale();
  return (x: { name: string; name_ar: string | null }) => (locale === "ar" && x.name_ar ? x.name_ar : x.name);
}

function Inner() {
  const t = useT();
  const name = useName();
  const { data, error, act } = useLoad(() => staffApi.directory(), []);
  const [find, setFind] = useState("");
  const schools = useMemo(() => {
    const q = find.trim().toLocaleLowerCase();
    return (data?.schools ?? []).filter((s) => !q || `${s.name} ${s.name_ar ?? ""}`.toLocaleLowerCase().includes(q));
  }, [data, find]);
  const nations = (data?.authorities ?? []).filter((a) => a.level === "nation");
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("staff.schoolsTitle")} intro={t("staff.schoolsIntro")} back={{ href: "/app/admin", label: t("admin.title") }} />
      <ErrorNote message={error} />
      {!data && !error && <p className="text-muted-foreground">{t("common.loading")}</p>}
      {data && (
        <>
          <Card>
            <h2 className="mb-3 text-xl font-semibold text-heading">{t("staff.authorities")}</h2>
            {nations.length === 0 && <p className="text-muted-foreground">{t("staff.noAuthorities")}</p>}
            <ul className="flex flex-col divide-y divide-border">
              {nations.map((n) => (
                <li key={n.id} className="py-3">
                  <AuthorityRow a={n} act={act} />
                  <ul className="ms-5 flex flex-col gap-3 border-s border-border ps-5">
                    {data.authorities.filter((a) => a.parent_id === n.id).map((r) => <li key={r.id}><AuthorityRow a={r} act={act} /></li>)}
                  </ul>
                </li>
              ))}
            </ul>
            <NewAuthority nations={nations} act={act} />
          </Card>
          <Card>
            <h2 className="mb-3 text-xl font-semibold text-heading">{t("staff.schools", { count: data.schools.length })}</h2>
            {data.schools.length > 8 && <div className="mb-3 max-w-md"><Field label={t("staff.findSchool")} type="search" value={find} onChange={(e) => setFind(e.target.value)} /></div>}
            {schools.length === 0 && <p className="text-muted-foreground">{t("staff.noSchools")}</p>}
            <ul className="flex flex-col divide-y divide-border">
              {schools.map((s) => <SchoolRow key={s.id} s={s} authorities={data.authorities} act={act} />)}
            </ul>
            {nations.length > 0 && <NewSchool authorities={data.authorities} act={act} name={name} />}
          </Card>
          <Link href="/app/admin/privacy" className="inline-flex min-h-11 w-fit items-center font-semibold text-primary underline">{t("staff.privacyTitle")}</Link>
        </>
      )}
    </div>
  );
}

function Admins({ emails, onAdd }: { emails: string[]; onAdd: (email: string) => Promise<boolean> }) {
  const t = useT();
  const [email, setEmail] = useState("");
  async function add(e: FormEvent) {
    e.preventDefault();
    if (await onAdd(email.trim())) setEmail("");
  }
  return (
    <div className="flex flex-col gap-2">
      <p className="text-sm text-muted-foreground">
        {emails.length ? <>{t("staff.runBy")} {emails.map((e, i) => <span key={e}>{i > 0 && ", "}<bdi dir="ltr" className="break-all text-heading">{e}</bdi></span>)}</> : t("staff.noAdmin")}
      </p>
      <details>
        <summary className="inline-flex min-h-11 cursor-pointer items-center text-sm underline">{t("staff.addAdmin")}</summary>
        <form onSubmit={add} className="flex flex-wrap items-end gap-3">
          <div className="min-w-56 flex-1"><Field label={t("staff.adminEmail")} hint={t("staff.adminHint")} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></div>
          <Button type="submit" disabled={!email}>{t("staff.add")}</Button>
        </form>
      </details>
    </div>
  );
}

function AuthorityRow({ a, act }: { a: Authority; act: Act }) {
  const t = useT();
  const name = useName();
  return (
    <div>
      <h3 className="font-semibold text-heading">{name(a)} <span className="text-sm font-normal text-muted-foreground">({t(`staff.kind.${a.kind}`)})</span></h3>
      <Admins emails={a.admins} onAdd={(email) => act(() => staffApi.addAuthorityAdmin(a.id, email))} />
    </div>
  );
}

function NewAuthority({ nations, act }: { nations: Authority[]; act: Act }) {
  const t = useT();
  const name = useName();
  const [kind, setKind] = useState(nations.length ? "region" : "nation");
  const [parent, setParent] = useState("");
  const [en, setEn] = useState("");
  const [ar, setAr] = useState("");
  const [key, setKey] = useState(formKey);
  async function submit(e: FormEvent) {
    e.preventDefault();
    const nation = kind === "nation";
    const ok = await act(() => staffApi.addAuthority({ level: nation ? "nation" : "region", kind, name: en, name_ar: ar || null, parent_id: nation ? null : parent || nations[0]?.id }, key));
    if (ok) { setEn(""); setAr(""); setKey(formKey()); }
  }
  return (
    <details className="mt-4 border-t border-border pt-3" open={nations.length === 0}>
      <summary className="inline-flex min-h-11 cursor-pointer items-center font-semibold underline">{t("staff.newAuthority")}</summary>
      <form onSubmit={submit} className="mt-2 grid gap-3 sm:grid-cols-2">
        <Select label={t("staff.kindLabel")} value={kind} onChange={(e) => setKind(e.target.value)}>
          {(nations.length ? ["nation", "region", "group"] : ["nation"]).map((k) => <option key={k} value={k}>{t(`staff.kind.${k}`)}</option>)}
        </Select>
        {kind !== "nation" && (
          <Select label={t("staff.partOf")} value={parent || nations[0]?.id} onChange={(e) => setParent(e.target.value)}>
            {nations.map((n) => <option key={n.id} value={n.id}>{name(n)}</option>)}
          </Select>
        )}
        <Field label={t("staff.nameEn")} dir="ltr" required maxLength={120} value={en} onChange={(e) => setEn(e.target.value)} />
        <Field label={t("staff.nameAr")} dir="rtl" maxLength={120} value={ar} onChange={(e) => setAr(e.target.value)} />
        <Button type="submit" className="w-fit" disabled={!en.trim()}>{t("staff.add")}</Button>
      </form>
    </details>
  );
}

function RegionPick({ nation, authorities, value, onChange }: { nation: string; authorities: Authority[]; value: string; onChange: (v: string) => void }) {
  const t = useT();
  const name = useName();
  return (
    <Select label={t("staff.region")} value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">{t("staff.noRegion")}</option>
      {authorities.filter((a) => a.parent_id === nation).map((a) => <option key={a.id} value={a.id}>{name(a)}</option>)}
    </Select>
  );
}

function CurriculumPick({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const t = useT();
  return (
    <Select label={t("staff.curriculum")} value={value} onChange={(e) => onChange(e.target.value)}>
      {CURRICULA.map((c) => <option key={c} value={c}>{t(`school.curriculum.${c}`)}</option>)}
    </Select>
  );
}

function SchoolRow({ s, authorities, act }: { s: StaffSchool; authorities: Authority[]; act: Act }) {
  const t = useT();
  const name = useName();
  const [region, setRegion] = useState(s.region_id ?? "");
  const [curriculum, setCurriculum] = useState(s.curriculum_type);
  const [voucher, setVoucher] = useState(s.voucher);
  const area = authorities.find((a) => a.id === s.region_id) ?? authorities.find((a) => a.id === s.nation_id);
  const dirty = region !== (s.region_id ?? "") || curriculum !== s.curriculum_type || voucher !== s.voucher;
  return (
    <li className="py-4">
      <h3 className="font-semibold text-heading">{name(s)}</h3>
      <p className="text-sm text-muted-foreground">
        {area && <>{name(area)} · </>}
        {t("school.facts", { curriculum: t(`school.curriculum.${s.curriculum_type}`), voucher: s.voucher ? t("school.voucherYes") : t("school.voucherNo"), controller: s.data_controller })}
      </p>
      <Admins emails={s.admins} onAdd={(email) => act(() => staffApi.addSchoolAdmin(s.id, email))} />
      <details>
        <summary className="inline-flex min-h-11 cursor-pointer items-center text-sm underline">{t("staff.change")}</summary>
        <div className="grid gap-3 sm:grid-cols-2">
          <RegionPick nation={s.nation_id ?? ""} authorities={authorities} value={region} onChange={setRegion} />
          <CurriculumPick value={curriculum} onChange={setCurriculum} />
          <Tick label={t("staff.voucher")} checked={voucher} onChange={setVoucher} />
          <Button className="w-fit" disabled={!dirty} onClick={() => void act(() => staffApi.changeSchool(s.id, { region_id: region || null, clear_region: !region, curriculum_type: curriculum, voucher }))}>{t("school.save")}</Button>
        </div>
        <p className="mt-2 text-sm text-muted-foreground">{t("staff.changeHint")}</p>
      </details>
    </li>
  );
}

function NewSchool({ authorities, act, name }: { authorities: Authority[]; act: Act; name: (a: Authority) => string }) {
  const t = useT();
  const nations = authorities.filter((a) => a.level === "nation");
  const [nation, setNation] = useState(nations[0].id);
  const [region, setRegion] = useState("");
  const [en, setEn] = useState("");
  const [ar, setAr] = useState("");
  const [controller, setController] = useState("");
  const [curriculum, setCurriculum] = useState("national");
  const [voucher, setVoucher] = useState(false);
  const [key, setKey] = useState(formKey);
  async function submit(e: FormEvent) {
    e.preventDefault();
    const ok = await act(() => staffApi.addSchool({ name: en, name_ar: ar || null, nation_id: nation, region_id: region || null, curriculum_type: curriculum, voucher, controller_name: controller }, key));
    if (ok) { setEn(""); setAr(""); setController(""); setKey(formKey()); }
  }
  return (
    <details className="mt-4 border-t border-border pt-3">
      <summary className="inline-flex min-h-11 cursor-pointer items-center font-semibold underline">{t("staff.newSchool")}</summary>
      <form onSubmit={submit} className="mt-2 grid gap-3 sm:grid-cols-2">
        <Field label={t("staff.nameEn")} dir="ltr" required maxLength={160} value={en} onChange={(e) => setEn(e.target.value)} />
        <Field label={t("staff.nameAr")} dir="rtl" maxLength={160} value={ar} onChange={(e) => setAr(e.target.value)} />
        <Select label={t("staff.nation")} value={nation} onChange={(e) => { setNation(e.target.value); setRegion(""); }}>
          {nations.map((n) => <option key={n.id} value={n.id}>{name(n)}</option>)}
        </Select>
        <RegionPick nation={nation} authorities={authorities} value={region} onChange={setRegion} />
        <CurriculumPick value={curriculum} onChange={setCurriculum} />
        <Field label={t("staff.controller")} hint={t("staff.controllerHint")} dir="auto" required maxLength={200} value={controller} onChange={(e) => setController(e.target.value)} />
        <Tick label={t("staff.voucher")} checked={voucher} onChange={setVoucher} />
        <Button type="submit" className="w-fit" disabled={!en.trim() || !controller.trim()}>{t("staff.addSchool")}</Button>
      </form>
    </details>
  );
}
