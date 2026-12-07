import type { Metadata } from "next";
import { pageMeta } from "@/lib/site";
import { ArrowRight, BookOpen, ClipboardCheck, PlayCircle, Timer } from "lucide-react";
import { catalogue, courseHasVideos, courseHref, exams, outlineOf } from "@/lib/catalogue";
import { MyCourses } from "@/components/my-courses";
import { ClosingCta, PageHero, SectionTitle, SitePage } from "@/components/marketing";
import { GuidesBand } from "@/components/blog-view";
import { getPost } from "@/lib/blog-data";

export const metadata: Metadata = pageMeta("/courses", "SAT, GRE and GMAT prep courses", "Exam courses with practice tests, mock exams, lessons, videos, a tutor and a study plan. The Digital SAT, the GRE and the GMAT are live now.");

// Signed-out course list. Each exam in content/exams.json that is live, or planned and listed,
// gets a card; every course follows the same Test, Learn, Practise, Re-test shape
// (docs/architecture/ADDING_AN_EXAM.md).
const SAME = [
  { icon: <ClipboardCheck />, label: "Practice tests by skill" },
  { icon: <Timer />, label: "Timed mock exams" },
  { icon: <BookOpen />, label: "Lessons for every skill" },
  { icon: <PlayCircle />, label: "Short videos", videos: true },
] as { icon: React.ReactNode; label: string; videos?: boolean }[];

/** "30 skills · 30 lessons · 102 videos" from the catalogue; videos only for courses that have them. */
function courseCounts(id: string): string {
  const t = outlineOf(id)?.totals ?? catalogue.totals;
  return [`${t.skills} skills`, `${t.lessons} lessons`, courseHasVideos(id) ? `${t.videos} videos` : ""].filter(Boolean).join(" · ");
}

export default function Courses() {
  const live = exams.filter((e) => e.status === "live");
  const planned = exams.filter((e) => e.status === "planned");
  return (
    <SitePage current="/courses">
      <PageHero eyebrow="Courses" title={<>Pick your <span className="text-pulse">exam</span></>}>
        <p>
          Every course works the same way: find out where you stand, learn the skills that hold you back, practise them,
          and re-test with full mocks until your score moves.
        </p>
      </PageHero>

      <section className="band-cream px-4 py-20 sm:px-6 md:py-28" aria-labelledby="live-title">
        <div className="mx-auto max-w-5xl">
          <MyCourses />
          <SectionTitle id="live-title" eyebrow="Available now">
            Open courses
          </SectionTitle>
          <ul className="mt-12 grid gap-3">
            {live.map((e) => (
              <li key={e.id}>
                <a href={courseHref(e.id)} className="group flex flex-col gap-4 rounded-[var(--radius-lg)] bg-card p-6 text-foreground ring-2 ring-transparent transition hover:ring-primary md:p-8">
                  <span className="eyebrow text-muted-foreground">{e.audience}</span>
                  <span className="flex items-center justify-between gap-3 font-display text-4xl uppercase leading-[0.9] text-heading md:text-6xl">
                    {e.name}
                    <ArrowRight aria-hidden className="size-8 shrink-0 text-primary transition group-hover:translate-x-1 rtl:group-hover:-translate-x-1" />
                  </span>
                  <span className="text-muted-foreground">{e.tagline} Scored {e.score_label}.</span>
                  <span className="text-sm text-heading">{courseCounts(e.id)}</span>
                  <ul className="flex flex-wrap gap-2">
                    {SAME.filter((s) => !s.videos || courseHasVideos(e.id)).map((s) => (
                      <li key={s.label} className="inline-flex items-center gap-1.5 rounded-full border-2 border-hairline px-3 py-1.5 text-sm text-heading">
                        <span aria-hidden className="text-primary [&>svg]:size-4">{s.icon}</span>
                        {s.label}
                      </li>
                    ))}
                  </ul>
                </a>
              </li>
            ))}
          </ul>
          <div className="mt-6 rounded-[var(--radius-lg)] border-2 border-dashed border-hairline p-6 text-center">
            <p className="font-display text-2xl text-heading">More exams are on the way</p>
            {planned.length > 0 ? (
              <ul className="mt-3 flex flex-wrap justify-center gap-2">
                {planned.map((e) => (
                  <li key={e.id} className="rounded-full border-2 border-hairline px-4 py-2 text-sm">
                    <span className="font-medium text-heading">{e.name}</span> · Coming later
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-muted-foreground">We add a new exam once its questions and lessons are ready.</p>
            )}
          </div>
          <ul className="mt-8 flex flex-col gap-1 text-center text-xs text-muted-foreground">
            {exams.map((e) => (
              <li key={e.id}>{e.disclaimer}</li>
            ))}
          </ul>
        </div>
      </section>
      <GuidesBand posts={["gre-or-gmat", "digital-sat-format", "parents-guide-to-test-prep", "learn-from-your-mistakes"].map(getPost).filter((p) => !!p)} title="Not sure where to start?" />
      <ClosingCta />
    </SitePage>
  );
}
