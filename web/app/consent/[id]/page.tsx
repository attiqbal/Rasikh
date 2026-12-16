"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, linkError, post } from "@/lib/api";
import { ageText } from "@/lib/age";
import { Button, ErrorNote, Shell } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";
import { SITE_NAME } from "@/lib/site";

// What the guardian sees before the one button. It follows the Guardian Consent Agreement
// (docs/legal/guardian-consent.md): who the student is, what is agreed, three separate
// switches that start off, and links to every document.

type Info = { status: "waiting" | "already_confirmed"; student: string; age_band: string; exams: string[] };

const LINK = "font-semibold text-primary underline";
const AGE_KEY: Record<string, string> = { "13-15": "age1315", "16-17": "age1617", "18+": "age18" };

function Inner() {
  const token = useSearchParams().get("token");
  const t = useT();
  const age = (band: string) => (AGE_KEY[band] ? t(`family.${AGE_KEY[band]}`) : ageText(band));
  const [info, setInfo] = useState<Info | null>(null);
  const [bad, setBad] = useState<string | null>(token ? null : t("consent.missing"));
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [ai, setAi] = useState(false);
  const [research, setResearch] = useState(false);
  const [marketing, setMarketing] = useState(false);

  useEffect(() => {
    if (!token) return;
    post<Info>("/students/consent/peek", { token })
      .then((i) => {
        setInfo(i);
        if (i.status === "already_confirmed") setDone(true);
      })
      .catch((e) => setBad(linkError(e)));
  }, [token, t]);

  async function confirm() {
    setBusy(true);
    setError(null);
    try {
      await post("/students/consent/confirm", { token, ai_tutor: ai, research, marketing });
      setDone(true);
    } catch (err) {
      // A double click: the first one worked, so say that instead of "expired".
      if (err instanceof ApiError && err.status === 400) {
        try {
          const again = await post<Info>("/students/consent/peek", { token });
          if (again.status === "already_confirmed") {
            setInfo(again);
            setDone(true);
            return;
          }
        } catch {
          // fall through to the message below
        }
      }
      setError(linkError(err));
    } finally {
      setBusy(false);
    }
  }

  if (bad) {
    return (
      <Shell title={t("consent.title")}>
        <p role="alert">{bad}</p>
        <p className="text-sm text-muted-foreground">
          {richT(t("consent.resend"), { button: <strong>{t("consent.resendButton")}</strong> })}
        </p>
        <a href="/sign-in?next=/app" className={LINK}>{t("auth.signIn")}</a>
      </Shell>
    );
  }
  if (!info) {
    return (
      <Shell title={t("consent.title")}>
        <p>{t("join.checking")}</p>
      </Shell>
    );
  }
  if (done) {
    return (
      <Shell title={t("consent.recorded")}>
        <p>
          {richT(t("consent.thanks", { name: info.student }), {
            student: <strong>{info.student}</strong>,
            retention: <a href="/legal/data-retention" className={LINK}>{t("consent.retentionPolicy")}</a>,
          })}
        </p>
        <a href="/sign-in?next=/app" className={LINK}>{t("consent.openAccount")}</a>
      </Shell>
    );
  }
  return (
    <Shell title={t("consent.forStudent")}>
      <p>
        {richT(
          info.exams.length
            ? t("consent.confirmingExams", { age: age(info.age_band), exams: info.exams.join(t("consent.and")) })
            : t("consent.confirming", { age: age(info.age_band) }),
          { student: <strong>{info.student}</strong> },
        )}
      </p>
      <section aria-labelledby="agree" className="flex flex-col gap-2 text-sm">
        <h2 id="agree" className="font-semibold text-heading">{t("consent.agreeHead")}</h2>
        <ol className="flex list-decimal flex-col gap-1.5 ps-5 text-muted-foreground">
          <li>{t("consent.agree1", { name: info.student })}</li>
          <li>
            {richT(t("consent.agree2", { name: info.student }), {
              terms: <a href="/legal/terms" target="_blank" rel="noopener" className={LINK}>{t("consent.termsOfService")}</a>,
              privacy: <a href="/legal/privacy" target="_blank" rel="noopener" className={LINK}>{t("consent.privacyPolicy")}</a>,
            })}
          </li>
          <li>{t("consent.agree3", { site: SITE_NAME })}</li>
          <li>{t("consent.agree4", { name: info.student })}</li>
          <li>{t("consent.agree5", { site: SITE_NAME })}</li>
        </ol>
        <p className="text-muted-foreground">
          {richT(t("consent.fullText", { name: info.student }), {
            agreement: <a href="/legal/guardian-consent" target="_blank" rel="noopener" className={LINK}>{t("consent.agreement")}</a>,
            notice: <a href="/legal/student-notice" target="_blank" rel="noopener" className={LINK}>{t("consent.studentNotice")}</a>,
            retention: <a href="/legal/data-retention" target="_blank" rel="noopener" className={LINK}>{t("consent.retentionPolicy")}</a>,
          })}
        </p>
      </section>
      <fieldset className="flex flex-col gap-1 border-t border-hairline pt-3">
        <legend className="mb-1 font-semibold text-heading">{t("consent.choices")}</legend>
        <label className="flex items-start gap-3 py-1 text-sm">
          <input type="checkbox" className="mt-0.5 size-5 shrink-0" checked={ai} onChange={(e) => setAi(e.target.checked)} />
          <span>
            <strong>{t("consent.aiHead")}</strong>{" "}
            {richT(t("consent.aiBody"), { terms: <a href="/legal/ai-tutor" target="_blank" rel="noopener" className={LINK}>{t("consent.aiTerms")}</a> })}
          </span>
        </label>
        <label className="flex items-start gap-3 py-1 text-sm">
          <input type="checkbox" className="mt-0.5 size-5 shrink-0" checked={research} onChange={(e) => setResearch(e.target.checked)} />
          <span><strong>{t("consent.researchHead", { site: SITE_NAME })}</strong> {t("consent.researchBody")}</span>
        </label>
        <label className="flex items-start gap-3 py-1 text-sm">
          <input type="checkbox" className="mt-0.5 size-5 shrink-0" checked={marketing} onChange={(e) => setMarketing(e.target.checked)} />
          <span><strong>{t("consent.marketingHead")}</strong> {t("consent.marketingBody")}</span>
        </label>
      </fieldset>
      <ErrorNote message={error} />
      <Button onClick={confirm} disabled={busy}>
        {busy ? t("verify.confirming") : t("consent.confirmButton")}
      </Button>
      <p className="text-sm text-muted-foreground">
        {richT(t("consent.unexpected"), {
          email: <a href="mailto:privacy@examutor.com" dir="ltr" className={LINK}>privacy@examutor.com</a>,
        })}
      </p>
    </Shell>
  );
}

export default function Consent() {
  return (
    <Suspense>
      <Inner />
    </Suspense>
  );
}
