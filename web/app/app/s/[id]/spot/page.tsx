"use client";

import { use, useCallback, useEffect, useRef, useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { ApiError, get, newKey, post, put, type SpotRound } from "@/lib/api";
import { choiceLetter, Choices, QuestionBody } from "@/components/question-view";
import { Button, Card, ErrorNote, useTabTitle } from "@/components/ui";
import { DraftNote, SafetyCard } from "@/components/traps";
import { BackLink } from "@/components/app-nav";
import { itemLang } from "@/lib/item-lang";
import { useT } from "@/components/i18n-provider";

// Spot the trap: answer the question, then name the trap behind each wrong choice. The server
// marks both steps; the key and trap codes arrive only after each step is answered.
export default function SpotTheTrap({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [round, setRound] = useState<SpotRound | null>(null);
  useTabTitle(t("hub.spot"));
  const [pick, setPick] = useState<string | null>(null);
  const [guesses, setGuesses] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [score, setScore] = useState({ spotted: 0, out_of: 0, rounds: 0 });
  const starting = useRef(false);

  const start = useCallback(async () => {
    if (starting.current) return;
    starting.current = true;
    setError(null);
    setPick(null);
    setGuesses({});
    try {
      const key = sessionStorage.getItem(`spot-key-${id}`) ?? newKey("spot");
      sessionStorage.setItem(`spot-key-${id}`, key);
      const r = await post<SpotRound>(`/students/${id}/spot-trap`, undefined, key);
      // A finished round under a stored key means the last round is done: start a fresh one.
      if (r.named) {
        sessionStorage.removeItem(`spot-key-${id}`);
        starting.current = false;
        return start();
      }
      setRound(r.answered ? await get<SpotRound>(`/spot-trap/${r.id}`) : r);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("spot.startFailed"));
    } finally {
      starting.current = false;
    }
  }, [id, t]);

  useEffect(() => {
    void start();
  }, [start]);

  async function answer() {
    if (!round || !pick || busy) return;
    setBusy(true);
    setError(null);
    try {
      setRound(await put<SpotRound>(`/spot-trap/${round.id}/answer`, { answer: pick }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("practice.saveFailed"));
    } finally {
      setBusy(false);
    }
  }

  async function name() {
    if (!round || busy) return;
    setBusy(true);
    setError(null);
    try {
      const r = await put<SpotRound>(`/spot-trap/${round.id}/traps`, { traps: guesses });
      setRound(r);
      setScore((s) => ({ spotted: s.spotted + (r.spotted ?? 0), out_of: s.out_of + (r.out_of ?? 0), rounds: s.rounds + 1 }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("spot.picksFailed"));
    } finally {
      setBusy(false);
    }
  }

  function next() {
    sessionStorage.removeItem(`spot-key-${id}`);
    setRound(null);
    void start();
  }

  if (error && !round) return <ErrorNote message={error} />;
  if (!round) return <p role="status">{t("spot.finding")}</p>;
  const q = round.question;
  const menus = round.menus ?? {};
  const allNamed = Object.keys(menus).every((l) => guesses[l]);
  const lang = itemLang(q).lang;
  const letter = (code: string | null | undefined) => (code ? choiceLetter(code, lang) : "");
  return (
    <div className="flex flex-col gap-5">
      <BackLink label={t("skills.practice")} href={`/app/s/${id}/practice`} />
      <div className="flex items-baseline justify-between">
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("hub.spot")}</h1>
        {score.rounds > 0 && (
          <p className="text-sm font-semibold tabular-nums" aria-live="polite">
            {t("spot.score", { n: score.spotted, of: score.out_of })}
          </p>
        )}
      </div>
      {q.unreviewed && <DraftNote what="question" />}
      <p className="text-sm text-muted-foreground">
        {round.answered ? t("spot.nameNow") : t("spot.step1")}
      </p>
      <QuestionBody q={q} />
      <div className="contents" {...itemLang(q)}>
      <Choices
        options={q.options ?? []}
        math={q.section === "math"}
        lang={lang}
        value={round.answered ? (round.your_answer ?? null) : pick}
        disabled={round.answered}
        correct={round.answered ? round.correct_answer : undefined}
        onPick={setPick}
      />
      </div>
      <ErrorNote message={error} />
      {round.answered && (
        <p className="flex items-center gap-2 font-display text-2xl leading-[0.95]" role="status">
          {round.correct ? (
            <>
              <CheckCircle2 aria-hidden className="text-success" /> {t("spot.correctWhy")}
            </>
          ) : (
            <>
              <XCircle aria-hidden className="text-danger" /> {t("spot.answerWhy", { answer: letter(round.correct_answer) })}
            </>
          )}
        </p>
      )}
      {round.answered &&
        Object.entries(menus).map(([code, options]) => {
          const result = round.results?.[code];
          return (
            <Card key={code} className="flex flex-col gap-2">
              <p className="font-semibold">{t("spot.whichTrap", { letter: letter(code) })}</p>
              <div role="radiogroup" aria-label={t("spot.trapFor", { letter: letter(code) })} className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {options.map((o) => {
                  const chosen = (result?.guess ?? guesses[code]) === o.code;
                  const isTrue = result?.code === o.code;
                  return (
                    <button
                      key={o.code}
                      role="radio"
                      aria-checked={chosen}
                      disabled={round.named}
                      onClick={() => setGuesses({ ...guesses, [code]: o.code })}
                      className={`min-h-11 rounded-md border-2 px-3 py-2 text-start text-sm font-medium ${chosen ? "border-primary bg-muted" : "border-border bg-card"} ${round.named && isTrue ? "border-success" : ""}`}
                    >
                      {o.name}
                      {round.named && isTrue && <span className="ms-1 font-semibold"> {t("spot.theTrap")}</span>}
                    </button>
                  );
                })}
              </div>
              {result && (
                <p className={`text-sm font-semibold ${result.right ? "text-success" : "text-danger"}`}>
                  {result.right ? t("spot.spotted") : t("spot.notQuite", { name: result.trap?.name ?? result.code })}
                </p>
              )}
              {result?.trap && !result.right && <SafetyCard card={result.trap} />}
            </Card>
          );
        })}
      {round.named && round.feedback?.explanation && (
        <Card>
          <p className="font-semibold">{t("spot.whyWorks", { answer: letter(round.correct_answer) })}</p>
          <p>{round.feedback.explanation}</p>
        </Card>
      )}
      <div data-action-bar="" className="sticky bottom-[4.75rem] z-10 -mx-4 bg-background/90 px-4 py-2 backdrop-blur sm:-mx-6 sm:px-6 md:bottom-0">
        {!round.answered ? (
          <Button className="w-full" onClick={answer} disabled={!pick || busy}>{t("practice.checkAnswer")}</Button>
        ) : !round.named ? (
          <Button className="w-full" onClick={name} disabled={!allNamed || busy}>{t("spot.checkTraps")}</Button>
        ) : (
          <Button className="w-full" onClick={next}>{t("spot.nextRound")}</Button>
        )}
      </div>
      <a href={`/app/s/${id}/traps`} className="text-center font-semibold text-primary underline">{t("hub.myTraps")}</a>
    </div>
  );
}
