"use client";

// Bring many questions in at once: a spreadsheet saved as CSV, or a QTI 3 package from another
// question bank. Rows that cannot be used are listed with the reason; the rest wait for a check.

import Link from "next/link";
import { use, useState } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { Select } from "@/components/ui/page";
import { PlaceFrame, useSay } from "@/components/questions/bits";
import { useT } from "@/components/i18n-provider";
import { placePath, questionsApi, type Imported, type ImportError, type Place, type Use } from "@/lib/questions";
import { camel } from "@/lib/rasikh";

export default function ImportQuestions({ params }: { params: Promise<Place> }) {
  const place = use(params);
  const t = useT();
  const say = useSay();
  const [file, setFile] = useState<File | null>(null);
  const [use_, setUse] = useState<Use>("practice");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<Imported | null>(null);
  const qti = !!file && /\.(zip|xml)$/i.test(file.name);

  async function go() {
    if (!file) return;
    setBusy(true); setError(null); setDone(null);
    try { setDone(await questionsApi.importFile(place, file, use_)); } catch (e) { setError(say(e)); }
    finally { setBusy(false); }
  }
  const reason = (e: ImportError) => (e.code === "qti" ? e.message : t(`questions.err.${camel(e.code)}`)) + (e.value ? ` (${e.value})` : "");

  return (
    <PlaceFrame place={place} tab="import" title={t("questions.importTitle")} intro={t("questions.importIntro")}>
      <Card>
        <ol className="flex list-decimal flex-col gap-2 ps-6">
          <li><a href={questionsApi.templateUrl} download className="inline-flex min-h-11 items-center underline">{t("questions.template")}</a></li>
          <li>{t("questions.importHow")}</li>
          <li>{t("questions.importSave")}</li>
        </ol>
      </Card>
      <Card>
        <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); void go(); }}>
          <label className="block">
            <span className="mb-1.5 block text-sm font-medium text-heading">{t("questions.file")}</span>
            <input type="file" accept=".csv,.zip,.xml" onChange={(e) => { setFile(e.target.files?.[0] ?? null); setDone(null); }} className="block w-full min-w-0" />
          </label>
          {qti && (
            <Select label={t("questions.useLabel")} hint={t("questions.useHint")} value={use_} onChange={(e) => setUse(e.target.value as Use)}>
              <option value="practice">{t("questions.use.practice")}</option><option value="check">{t("questions.use.check")}</option>
            </Select>
          )}
          <ErrorNote message={error} />
          <Btn type="submit" className="w-fit" disabled={!file || busy}>{t(busy ? "questions.importing" : "questions.importGo")}</Btn>
        </form>
      </Card>
      <Card>
        <h2 className="text-lg font-semibold text-heading">{t("questions.exportTitle")}</h2>
        <p className="mt-1 text-muted-foreground">{t("questions.exportIntro")}</p>
        <a href={questionsApi.exportUrl(place)} download className="inline-flex min-h-11 items-center underline">{t("questions.exportGo")}</a>
      </Card>
      {done && (
        <Card>
          <div role="status" className="flex flex-col gap-2">
            <p className="text-lg font-semibold text-heading">{t("questions.imported", { n: done.added })}</p>
            {done.already_there > 0 && <p>{t("questions.alreadyThere", { n: done.already_there })}</p>}
            {done.added > 0 && <Link href={placePath(place)} className="inline-flex min-h-11 w-fit items-center underline">{t("questions.seeWaiting")}</Link>}
          </div>
          {done.errors.length > 0 && (
            <>
              <h2 className="mt-4 font-semibold text-heading">{t("questions.leftOut", { n: done.errors.length })}</h2>
              <ul className="mt-2 flex flex-col gap-1">
                {done.errors.map((e, i) => <li key={i}>{typeof e.line === "number" ? t("questions.line", { n: e.line }) : <bdi>{e.line}</bdi>}: {reason(e)}</li>)}
              </ul>
            </>
          )}
        </Card>
      )}
    </PlaceFrame>
  );
}
