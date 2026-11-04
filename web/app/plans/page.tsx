import type { Metadata } from "next";
import { Check, Minus } from "lucide-react";
import { catalogue } from "@/lib/catalogue";
import { ClosingCta, PageHero, PrimaryButton, SectionTitle, SitePage } from "@/components/marketing";

export const metadata: Metadata = {
  title: "Study plans: Examutor",
  description: "Sprint, Prep and Mastery: day-by-day courses to your test date. Start free, pick a plan when you are ready.",
};

const NAMES: Record<string, string> = { sprint: "Sprint", prep: "Prep", mastery: "Mastery" };
const LENGTH: Record<string, string> = { sprint: "30 days", prep: "3 months", mastery: "6 months" };

// What a free account has and what a plan adds. Final inclusions and prices are not decided
// (docs/product/STUDY_PLANS.md), so this only states what the app does today.
const rows: { label: string; free: boolean; plan: boolean }[] = [
  { label: "Practice questions with explanations", free: true, plan: true },
  { label: "Lessons and short videos for every skill", free: true, plan: true },
  { label: "Skill map, streaks and flashcards", free: true, plan: true },
  { label: "Trap guide and Spot the trap", free: true, plan: true },
  { label: "A day-by-day schedule to your test date", free: false, plan: true },
  { label: "Full mocks placed at the right moments", free: false, plan: true },
  { label: "Catch-up list when you miss a day", free: false, plan: true },
];

export default function Plans() {
  return (
    <SitePage current="/plans">
      <PageHero eyebrow="Study plans" title={<>A course that fits <span className="text-pulse">your date</span></>}>
        <p>
          Start free and use the lessons, videos and practice on your own. When you want a coach, pick a plan by how long
          you have until your test. It tells you exactly what to do each day.
        </p>
      </PageHero>

      <section className="band-dark px-4 pb-20 sm:px-6 md:pb-28" aria-label="Plans">
        <div className="mx-auto grid max-w-6xl gap-4 md:grid-cols-3">
          {catalogue.plans.map((p, i) => (
            <article key={p.id} className={`flex flex-col rounded-[var(--radius-lg)] p-6 md:p-8 ${i === 1 ? "band-lilac" : "bg-card"}`}>
              <span className="eyebrow text-muted-foreground">{LENGTH[p.id]}</span>
              <h2 className="mt-3 font-display text-5xl leading-[0.9] text-heading">{NAMES[p.id] ?? p.title}</h2>
              <p className="mt-3 font-medium text-heading">{p.best_for}</p>
              <p className="mt-3 flex-1 leading-relaxed text-foreground">{p.summary}</p>
              <ul className="mt-6 grid grid-cols-3 gap-2 text-center">
                <Fig value={String(p.days)} label="days" />
                <Fig value={`${p.minutes_per_day}`} label="min a day" />
                <Fig value={String(p.mocks)} label="full mocks" />
              </ul>
              <p className="mt-6 rounded-full border-2 border-hairline px-4 py-2 text-center text-sm text-heading">Price announced at launch</p>
            </article>
          ))}
        </div>
      </section>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="compare-title">
        <div className="mx-auto max-w-4xl">
          <SectionTitle id="compare-title" eyebrow="Free or plan">What you get</SectionTitle>
          <div className="mt-12 overflow-hidden rounded-[var(--radius-lg)] bg-[#141414] text-[#e9e5dc]">
            <table className="w-full text-left">
              <caption className="sr-only">What a free account and a study plan include</caption>
              <thead>
                <tr className="border-b border-[#34322f]">
                  <th scope="col" className="p-4 font-medium md:p-5">Included</th>
                  <th scope="col" className="w-20 p-4 text-center font-medium md:w-28 md:p-5">Free</th>
                  <th scope="col" className="w-20 p-4 text-center font-medium md:w-28 md:p-5">Plan</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.label} className="border-b border-[#34322f] last:border-0">
                    <th scope="row" className="p-4 font-normal md:p-5">{r.label}</th>
                    <td className="p-4 text-center md:p-5"><Mark on={r.free} /></td>
                    <td className="p-4 text-center md:p-5"><Mark on={r.plan} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mx-auto mt-6 max-w-2xl text-center text-sm text-heading">
            The AI tutor is a separate add-on that a guardian switches on. Prices and the final list of what each plan
            includes will be announced before launch. A guardian pays for students aged 13 to 17.
          </p>
          <div className="mt-10 flex justify-center">
            <PrimaryButton href="/sign-up">Start free</PrimaryButton>
          </div>
        </div>
      </section>
      <ClosingCta title="Not sure which plan? Start with the free check" />
    </SitePage>
  );
}

function Fig({ value, label }: { value: string; label: string }) {
  return (
    <li className="rounded-[var(--radius-md)] bg-background p-2">
      <span className="block font-display text-2xl text-heading">{value}</span>
      <span className="block text-xs text-muted-foreground">{label}</span>
    </li>
  );
}

function Mark({ on }: { on: boolean }) {
  return on ? (
    <Check aria-label="Yes" className="mx-auto size-5 text-primary" strokeWidth={2.5} />
  ) : (
    <Minus aria-label="No" className="mx-auto size-5 text-[#aaa59b]" />
  );
}
