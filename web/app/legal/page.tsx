import type { Metadata } from "next";
import { ArrowRight } from "lucide-react";
import { SitePage } from "@/components/marketing";
import { legalDocs, legalHref } from "@/lib/legal";
import { pageMeta } from "@/lib/site";

export const metadata: Metadata = pageMeta("/legal", "Legal", "Examutor's terms of service, privacy policy, cookie notice and the other documents that cover your account, in one place.");

export default function Legal() {
  return (
    <SitePage current="/legal">
      <div className="mx-auto max-w-3xl px-4 pb-20 pt-10 sm:px-6 md:pt-14">
        <p className="eyebrow text-primary">Legal</p>
        <h1 className="mt-4 font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em] text-heading md:text-6xl">The small print, in plain words</h1>
        <p className="mt-4 text-muted-foreground">
          Everything you agree to when you use Examutor, and how we look after your information. We do not show ads, sell
          personal information or use tracking cookies.
        </p>
        <ul className="mt-8 grid gap-3">
          {legalDocs.map((d) => (
            <li key={d.slug}>
              <a href={legalHref(d.slug)} className="flex min-h-16 items-center gap-4 rounded-[var(--radius-md)] bg-card px-4 py-4 ring-2 ring-transparent hover:ring-primary">
                <span className="min-w-0 flex-1">
                  <span className="block font-semibold text-heading">{d.title}</span>
                  <span className="block text-sm text-muted-foreground">{d.summary}</span>
                </span>
                <ArrowRight aria-hidden className="size-5 shrink-0 text-primary" />
              </a>
            </li>
          ))}
        </ul>
        <p className="mt-8 text-sm text-muted-foreground">
          Questions? Write to{" "}
          <a href="mailto:support@examutor.com" className="font-medium text-primary underline underline-offset-4">support@examutor.com</a>. For privacy requests use{" "}
          <a href="mailto:privacy@examutor.com" className="font-medium text-primary underline underline-offset-4">privacy@examutor.com</a>.
        </p>
      </div>
    </SitePage>
  );
}
