"use client";

// A pupil asks the school's welfare team for help, in their own words, or finds who to call. It
// says before sending who will read it, and promises no secrecy the school could not keep.

import { useMemo, useState } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { PageHead, TextArea, Tick } from "@/components/ui/page";
import { Contacts, OfficerList } from "@/components/support/protection";
import { useT } from "@/components/i18n-provider";
import { newKey } from "@/lib/api";
import { camel } from "@/lib/rasikh";
import { protectionApi } from "@/lib/protection";
import { useLoad } from "@/lib/use-load";

export default function PupilHelp() {
  const t = useT();
  const { data, error } = useLoad(protectionApi.mine, []);
  return (
    <div className="flex flex-col gap-6">
      <PageHead title={t("protection.pupil.title")} intro={t("protection.pupil.intro")} back={{ href: "/app/pupil", label: t("protection.pupil.back") }} />
      <ErrorNote message={error} />
      {!data ? !error && <p className="text-muted-foreground">{t("common.loading")}</p> : (
        <>
          {data.contacts.length > 0 && (
            <Card>
              <h2 className="text-xl font-semibold text-heading">{t("protection.callTitle")}</h2>
              <p className="mb-2 text-muted-foreground">{t("protection.pupil.callNow")}</p>
              <Contacts rows={data.contacts} />
            </Card>
          )}
          {data.can_ask && <AskForm worries={data.worries} />}
          {data.officers.length > 0 && (
            <Card>
              <h2 className="mb-2 text-xl font-semibold text-heading">{t("protection.pupil.talkTo")}</h2>
              <OfficerList rows={data.officers} />
            </Card>
          )}
        </>
      )}
    </div>
  );
}

function AskForm({ worries }: { worries: string[] }) {
  const t = useT();
  const [about, setAbout] = useState("");
  const [danger, setDanger] = useState(false);
  const [words, setWords] = useState("");
  const [state, setState] = useState<"write" | "busy" | "sent" | "unread" | "failed">("write");
  // One key per form, so a double tap sends one message.
  const key = useMemo(() => newKey("ask"), []);
  if (state === "sent") return <Card><p role="status" className="text-lg text-heading">{t("protection.pupil.sent")}</p>{danger && <p className="mt-2 font-semibold text-danger">{t("protection.pupil.sentDanger")}</p>}</Card>;
  if (state === "unread") return <Card><p role="alert" className="text-lg font-semibold text-danger">{t("protection.pupil.unread")}</p></Card>;
  async function send() {
    setState("busy");
    try { const r = await protectionApi.ask({ category: about, danger_now: danger, words }, key); setState(r.told ? "sent" : "unread"); }
    catch { setState("failed"); }
  }
  return (
    <Card>
      <h2 className="mb-2 text-xl font-semibold text-heading">{t("protection.pupil.tellTitle")}</h2>
      <div className="flex flex-col gap-4">
        <fieldset>
          <legend className="mb-1 font-medium text-heading">{t("protection.pupil.about")}</legend>
          {worries.map((w) => (
            <label key={w} className="flex min-h-11 items-center gap-3">
              <input type="radio" name="about" checked={about === w} onChange={() => setAbout(w)} className="size-5 shrink-0 accent-[var(--primary)]" />
              {t(`protection.worry.${camel(w)}`)}
            </label>
          ))}
        </fieldset>
        <TextArea label={t("protection.pupil.words")} hint={t("protection.pupil.wordsHint")} maxLength={4000} value={words} onChange={(e) => setWords(e.target.value)} />
        <Tick label={t("protection.pupil.danger")} checked={danger} onChange={setDanger} />
        {danger && <p role="alert" className="font-semibold text-danger">{t("protection.pupil.dangerNote")}</p>}
        <p className="text-muted-foreground">{t("protection.pupil.whoReads")}</p>
        <ErrorNote message={state === "failed" ? t("protection.pupil.failed") : null} />
        <span><Btn disabled={!about || !words.trim() || state === "busy"} onClick={send}>{t("protection.pupil.send")}</Btn></span>
      </div>
    </Card>
  );
}
