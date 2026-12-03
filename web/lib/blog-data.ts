// Every blog post, newest first, and the lookups the pages use. See blog.ts for the rules.
import type { BlogExam, BlogPost } from "./blog.ts";
import { post as digitalSatFormat } from "./blog-posts/digital-sat-format.ts";
import { post as satTimePerQuestion } from "./blog-posts/sat-time-per-question.ts";
import { post as satScoreExplained } from "./blog-posts/sat-score-explained.ts";
import { post as choosingTarget } from "./blog-posts/choosing-a-target-sat-score.ts";
import { post as satReadingWriting } from "./blog-posts/sat-reading-writing-mistakes.ts";
import { post as satMath } from "./blog-posts/sat-math-mistakes.ts";
import { post as satPlan } from "./blog-posts/sat-study-plan-8-weeks.ts";
import { post as greFormat } from "./blog-posts/gre-format-and-timing.ts";
import { post as greQuant } from "./blog-posts/gre-quant-whats-tested.ts";
import { post as gmatFormat } from "./blog-posts/gmat-focus-format.ts";
import { post as gmatDi } from "./blog-posts/gmat-data-insights-question-types.ts";
import { post as greOrGmat } from "./blog-posts/gre-or-gmat.ts";
import { post as errorLog } from "./blog-posts/learn-from-your-mistakes.ts";
import { post as parents } from "./blog-posts/parents-guide-to-test-prep.ts";
import { post as cfa } from "./blog-posts/cfa-level-1-at-a-glance.ts";

const ALL: BlogPost[] = [
  digitalSatFormat, satTimePerQuestion, satScoreExplained, choosingTarget, satReadingWriting, satMath, satPlan,
  greFormat, greQuant, gmatFormat, gmatDi, greOrGmat, errorLog, parents, cfa,
];

/** Newest first; ties keep the order above, which is the order a newcomer should read. */
export const POSTS: BlogPost[] = [...ALL].sort((a, b) => (a.published < b.published ? 1 : a.published > b.published ? -1 : 0));

export const postHref = (slug: string) => `/blog/${slug}`;
export const getPost = (slug: string): BlogPost | undefined => POSTS.find((p) => p.slug === slug);
export const postsFor = (exam: BlogExam): BlogPost[] => POSTS.filter((p) => p.exam === exam);
export const relatedPosts = (p: BlogPost): BlogPost[] => p.related.map(getPost).filter((x): x is BlogPost => !!x);
