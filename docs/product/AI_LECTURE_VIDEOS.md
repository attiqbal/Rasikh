# AI-made lecture videos: plan (draft, 2026-10-30)

Status: proposal for owner review. Nothing has been bought or signed up for. Prices below were read on 2026-10-30, mostly from third-party summaries; each is marked with its source and must be checked on the vendor's own page before any purchase.

Question from Atif: "can we get videos made by AI as lecture series for preparation and study?"

**Short answer: yes.** The best fit for Examutor is **animated slides and math animation with an AI voice**, built from scripts that come from our reviewed explanations and pass machine checks before anything is rendered. Talking-head AI avatars are possible but cost more per minute, are weaker for math, and add disclosure and likeness questions. A first 5-minute pilot lesson costs about **USD 0 to 40** in tools plus about 2 to 3 hours of review time.

## 1. Options compared

| Option | What it looks like | Good for | Cash cost per finished minute | Main risks |
| --- | --- | --- | --- | --- |
| **A. Code-drawn animation + AI voice** (Manim, recommended) | 3Blue1Brown-style: equations transform step by step, graphs draw themselves, passages highlight as the narrator reads | Math (every domain), R&W passage walkthroughs | About USD 0.01 to 0.30 (voice only; rendering is free on our machines) | Needs a template library up front; our reviewers must watch each video |
| **B. Slides + AI voice** (generated slide deck, narrated) | Clean slides with build-ins, highlights and arrows | R&W strategy, orientation, quick "trap" videos | Same as A | Can feel flat if it is only text on slides |
| **C. AI avatar presenter** (HeyGen, Synthesia) | A realistic human presenter beside slides | Welcome and orientation videos | About USD 3 per minute at entry plans (Synthesia Starter USD 29 for 10 min/month, Creator USD 89 for 30 min/month, per [eesel](https://eesel.ai/blog/synthesia-pricing), 2025 data). HeyGen Creator USD 29/month with 3 credits/min for Avatar III and 20 credits/min for Avatar IV, per [Creatify](https://creatify.ai/blog/heygen-pricing-(2026)-plans-and-what-you-ll-actually-pay) (a competitor; credit allowances not stated) | Avatars cannot show precise working; looks generic to Gen Z; must be labelled as AI everywhere; per-minute cost recurs on every edit |
| **D. Screen-recorded walkthrough** (AI voice over a recording of our own practice UI and a drawn solution) | "Watch me solve it" | Tool tours of Examutor's own exam screen | Same as A | Must only show Examutor screens, never Bluebook or College Board material |
| **E. Fully generative video** (text-to-video models) | Free-form scenes | B-roll only | Varies | Hallucinated visuals, maths that is wrong on screen, hard to review. Not for teaching content. |

Why A wins for SAT prep:
- **Correctness can be machine-checked.** Every equation on screen comes from a script field that SymPy verifies (section 4). A rendered avatar or generative video cannot be checked that way.
- **Edits are cheap.** A fixed typo is a re-render of one scene, not a paid re-generation.
- **Small files.** Flat-colour animation compresses far better than camera-like footage, which matters for phone and data use (section 6).
- **It matches the design system.** We can use the violet/lime/coral palette and fonts directly (`DESIGN_SYSTEM.md`).
- Claude can write the Manim scene code from the approved script; a human still watches the result before publishing.

Tools in option A:
- **Manim Community Edition**, a Python animation library (MIT licence, from general knowledge; confirm in the repo's LICENSE before use).
- **manim-voiceover** plugin: narration in Python, animations timed to words using Whisper alignment; supports Azure TTS, Coqui, gTTS and pyttsx3, and recording your own voice ([plugin page](https://www.manim.community/plugin/manim-voiceover/)). Licence to confirm in its repo.
- **Voice (text to speech), pick one:**
  - ElevenLabs: Starter USD 5/month (30,000 characters, about 30 minutes, commercial licence), Creator USD 22/month (100,000 characters, about 100 minutes). The free plan has no commercial licence. Per a [May 2026 summary](https://dev.to/techsifted/elevenlabs-pricing-2026-plans-credits-and-api-costs-explained-1549), not the vendor page.
  - Azure AI Speech neural voices: free tier 0.5 million characters a month ([Azure pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/speech-services); paid rates did not display, so not verified). Roughly 8 hours of narration a month would fit in the free tier.
  - Rule: use only stock synthetic voices. Never clone a real person's voice unless that person signs a written consent, and never imitate a known teacher or celebrity.
- Alternatives considered: Motion Canvas (MIT, TypeScript), Remotion (React; needs a paid company licence above a small team size, check before use). Manim is preferred because the math pipeline is already Python and SymPy.

## 2. Which format for which section

- **Math:** option A for every skill. Graphs (lines, parabolas, circles, scatterplots) are drawn by Manim from the same numbers SymPy checked. We do not show Desmos in videos until we have Desmos's commercial terms (`BUILD_PLAN.md`, Desmos); a separate "Using the calculator" video waits for that.
- **Reading and Writing:** option A/B. An original short passage appears on screen; the narrator reads the question, highlights the evidence, crosses out distractors one by one with the reason taken from our stored distractor rationales.
- **Orientation:** option B or D, optionally with one avatar intro if the pilot shows students like it.

## 3. Curriculum outline

Mapped to `content/sat/blueprint/skills.json` (`spec_version cb-2026-10-30`). Each skill gets three video types:
- **Concept** (5 to 7 min): the idea, one built-up example.
- **Worked examples** (about 5 min): two or three original examples, rising through the skill's difficulty bands.
- **Traps** (about 2 min): the common distractor patterns already listed in `skills.json` under `authoring.common_distractor_patterns`.

`MVP_SCOPE.md` puts "one lesson per skill" in the first release and "lessons beyond one per skill" later. So: **release 1 = the Concept video for each skill (30 videos, about 3 hours)**; Worked examples and Traps follow.

### Unit 0: Orientation (5 videos, about 20 min)
How the digital SAT is built (two sections, two adaptive modules each, timing); using Examutor's exam tools (flag, eliminate, review page); pacing and guessing (no penalty for wrong answers); how to review a mistake; how Examutor's mock differs from the real test (the "not allowed on the real SAT" items in `test-day-simulation.md`). No score promises (invariant 9).

### Reading and Writing
| Domain | Skill | Extra concept videos |
| --- | --- | --- |
| Information and Ideas | RW-IAI-01 Central ideas and details | |
| | RW-IAI-02 Command of evidence: textual | |
| | RW-IAI-03 Command of evidence: quantitative (tables and graphs) | |
| | RW-IAI-04 Inferences | |
| Craft and Structure | RW-CAS-01 Words in context | |
| | RW-CAS-02 Text structure and purpose | |
| | RW-CAS-03 Cross-text connections | |
| Expression of Ideas | RW-EOI-01 Transitions | |
| | RW-EOI-02 Rhetorical synthesis (notes questions) | |
| Standard English Conventions | RW-SEC-01 Boundaries | +1: split into "sentences and clauses" and "commas, semicolons, colons, dashes" |
| | RW-SEC-02 Form, structure and sense | +2: agreement (subject-verb, pronoun); verb tense and form; modifiers and possessives |

### Math
| Domain | Skill | Extra concept videos |
| --- | --- | --- |
| Algebra | MATH-ALG-01 Linear equations in one variable | |
| | MATH-ALG-02 Linear equations in two variables | |
| | MATH-ALG-03 Linear functions | |
| | MATH-ALG-04 Systems of two linear equations | |
| | MATH-ALG-05 Linear inequalities | |
| Advanced Math | MATH-ADV-01 Equivalent expressions | |
| | MATH-ADV-02 Nonlinear equations and systems | +1: quadratic formula and discriminant |
| | MATH-ADV-03 Nonlinear functions | +2: quadratics (vertex, roots); exponential growth and decay vs linear |
| Problem-Solving and Data Analysis | MATH-PSD-01 Ratios, rates, proportions, units | |
| | MATH-PSD-02 Percentages | |
| | MATH-PSD-03 One-variable data | |
| | MATH-PSD-04 Two-variable data and scatterplots | |
| | MATH-PSD-05 Probability and conditional probability | |
| | MATH-PSD-06 Sample statistics and margin of error | |
| | MATH-PSD-07 Evaluating statistical claims | |
| Geometry and Trigonometry | MATH-GEO-01 Area and volume | |
| | MATH-GEO-02 Lines, angles, triangles | |
| | MATH-GEO-03 Right triangles and trigonometry | +1: unit circle, radians and signs by quadrant |
| | MATH-GEO-04 Circles (including equation of a circle) | |

Size of the full series: 30 skills x 3 types = 90, plus 7 extra concept videos, plus 5 orientation = **about 102 videos, about 6.5 hours**.

## 4. Script-first pipeline

Nothing is rendered until the script has passed every check. The LLM drafts; deterministic code checks; a human approves (invariants 1 and 3).

```
lesson spec -> draft script (LLM) -> machine checks -> human script review
  -> render (Manim + TTS) -> captions/transcript from script -> human watch QA -> publish version
```

1. **Lesson spec** (human or Claude, reviewed): `skill_id`, learning objective, prerequisites, and the example items to use. Examples come only from items with status `approved`, and **never from mock-form or pretest pools** (showing them in a video would expose them). New examples written for a lesson go through the normal item review (`REVIEW_WORKFLOW.md`).
2. **Draft script** as JSON, not free text: an ordered list of scenes, each with `narration`, `on_screen` (text or LaTeX), and `claims` (every mathematical statement as a machine-readable expression, for example each step of a solution, and the final answer). Inputs are the approved item, its stored explanation and distractor rationales, and the skill description. The prompt and model are versioned and the `prompt_version` is stored on the script.
3. **Machine checks** (fail closed; a failed script goes back to drafting):
   - **Math:** SymPy checks that each step is equivalent to the one before it, that every final answer equals the item's stored key (using the same SPR normaliser as marking), that graphs are drawn from checked values, and that numbers spoken in `narration` match the `on_screen` values.
   - **Consistency:** answer letters and option text quoted in the script match the item version exactly.
   - **Originality:** `scripts/originality_check.py` against the College Board PDFs (no shared 7-word runs beyond standard task wording). No Bluebook screenshots, no College Board passages, no copied question text (invariant 9). The ebooks in the project files folder have unknown provenance and are not used as sources.
   - **Claims list:** no official-score claims, no "College Board approved", no guaranteed score gains.
   - **Length and reading level:** word count fits the target length (about 150 spoken words per minute); narration readable at about grade 9.
   - **Accessibility lint:** no colour-only references ("the red line" must also say "the steeper line"), on-screen text size and contrast pass.
4. **Human script review:** a subject reviewer approves the script (Math scripts by a math reviewer, R&W by an R&W reviewer). Same two-person rule as items for anything that teaches a method.
5. **Render:** Manim scene templates (equation step, graph, passage highlight, option elimination) filled from the approved script; TTS narration; word timing from alignment. Render code and template versions are pinned.
6. **Captions and transcript:** generated from the approved script text, so they are exact (no speech-recognition errors); timing from the alignment step. Output WebVTT plus a transcript page.
7. **Watch QA:** a reviewer watches the full video at 1x and signs off with a checklist (on-screen maths matches narration, pacing, pronunciation of symbols, captions in sync).
8. **Publish:** a published lesson version is immutable; any fix makes a new version (same rule as invariant 4). Stored on each version: `script_version`, `prompt_version`, LLM model id, `tts_provider` and voice id, `render_pipeline_version`, reviewer ids and dates, source item versions.
9. **When an item changes:** if a source item gets a new version or is retired, lessons that cite it are flagged for review automatically.

The learning loop (`BUILD_PLAN.md` 3A) can later add: completion rate and drop-off point per video, and whether watching a Concept video is followed by better practice accuracy on that skill. Only watch events per learner (lesson version, percent watched), no extra personal data.

## 5. Disclosure and licensing

- **Label every video "AI-narrated. Written and checked by Examutor reviewers."** at the start and in the player. This is honest, fits the UK Children's Code spirit we already follow, and covers the rules below even where they might not strictly apply.
- **EU AI Act Article 50** applies from 2 August 2026: deepfakes (content that resembles real people, places or events and would falsely appear authentic) must be disclosed clearly at first exposure; clearly fantastical content falls outside the definition ([summary](https://artificialintelligenceact.eu/?p=6131)). Animated maths with a stock synthetic voice is very likely not a deepfake; a realistic avatar is closer to the line, so it would need a persistent label. Not legal advice; add to the lawyer review list.
- **YouTube** (if we ever post there): realistic synthetic content and synthetic versions of a real person's voice must be disclosed; clearly unrealistic content and AI used only for scripts are exempt ([Engadget](https://www.engadget.com/youtube-lays-out-new-rules-for-realistic-ai-generated-videos-154248008.html)).
- **Commercial use:** use only paid plans that grant commercial rights (ElevenLabs' free plan does not). Before buying an avatar plan, read its terms for output ownership, off-platform hosting and use with minors' education.
- **No real likeness:** no avatars or voices based on a real person without signed consent.
- **Music and fonts:** none, or licensed for commercial use, recorded in `source_register.json`.
- **Students' data never goes into production:** scripts are made from content only; no student names, answers or questions appear in videos.

## 6. Accessibility and mobile data

- **Captions on by default option**, exact (from the script), WebVTT; **transcript** below every video and downloadable.
- **Playback speed** 0.75x to 2x; keyboard controls; visible focus; screen-reader labels; no autoplay (`DESIGN_SYSTEM.md`: light on data, no autoplay video).
- **Described visuals:** the narration says what changes on screen (WCAG audio description), so a blind student or someone listening only loses nothing.
- **Reduced motion:** honour the setting by offering the "lesson cards" version (below) instead of animation.
- **Data saver:**
  - Adaptive streaming (HLS) with 360p, 480p and 720p; default to 480p on mobile data.
  - Rough sizes for flat animation (estimate, to measure in the pilot): 480p at about 0.4 Mbit/s is about 3 MB a minute, so a 5-minute lesson is about 15 MB; 720p about 30 MB.
  - **Audio + transcript mode**: about 0.5 MB a minute.
  - **Lesson cards** (later): the same approved script shown in the app as step-by-step cards with the equations, using almost no data.

## 7. Hosting and streaming

Inside the app we host the files ourselves rather than embedding YouTube: no ads, no recommendations to other channels, no third-party tracking of minors, and access can be limited to signed-in students. A public YouTube channel for free videos is covered in section 7A.

| Host | Price (vendor page, 2026-10-30) | Example: 400 min stored, 1,000 students watching 60 min/month |
| --- | --- | --- |
| **Cloudflare Stream** (recommended to start) | USD 5 per 1,000 minutes stored (prepaid), USD 1 per 1,000 minutes delivered, encoding free ([docs](https://developers.cloudflare.com/stream/pricing/index.md)) | USD 5 storage + USD 60 delivery = about USD 65/month; 10,000 students about USD 605/month |
| **Bunny Stream** (cheaper at scale) | From USD 0.01/GB stored, from USD 0.005/GB delivered, free encoding, USD 1 minimum ([pricing](https://bunny.net/pricing/stream/)); the "from" prices are the lowest tier and region | About 180 GB delivered at 480p: roughly USD 1 to 10/month depending on tier and region |

Cloudflare Stream bills by minute, so cost is easy to predict, and it has signed URLs and caption tracks built in. Bunny becomes much cheaper as viewing grows. The code uses a `VideoHost` interface, so switching is a config change plus an adapter. Account creation is Atif's step.

## 7A. YouTube as a public channel (added 2026-10-31)

Question from Atif: keep the videos on YouTube for side income and link them to the app?

**Recommendation: do both, with a split.** Publish the free funnel on a public Examutor YouTube channel. Inside the app, play our own ad-free copies from our own host. The same MP4 goes to both, so there's no extra production cost.

| | Public YouTube channel | In the app (our host) |
| --- | --- | --- |
| Which videos | 5 orientation + all concept videos (about 42, R1) | All 102, including worked examples and traps (app-only extras) |
| Purpose | Discovery, trust, sign-ups, possible ad income later | Teaching inside the study plan, linked to practice |
| Ads | Yes, once monetised | None |
| Tracking | YouTube's | Only our own watch progress (lesson version, percent watched) |

### Monetisation: what it takes and what to expect
- **YouTube Partner Programme today:** 1,000 subscribers plus 4,000 watch hours in 12 months (or 10M Shorts views in 90 days). A lower tier at 500 subscribers and 3,000 hours unlocks fan funding only, not ad revenue.
- **From 1 February 2027, new applicants** need 1,000 subscribers plus **8,000** watch hours in 12 months (or 20M Shorts views in 90 days); existing partners are unaffected ([PPC Land, 12 Aug 2026](https://ppc.land/new-youtube-creators-face-8-000-hour-bar-for-ad-revenue-from-february-2027/), reporting YouTube's announcement; confirm on YouTube's help page before relying on it). A new channel is very unlikely to qualify before that date, so plan on the 8,000-hour bar.
- **Expect small income at first.** Ad income for a niche channel builds slowly. Treat the channel as marketing that may become a side income, not as a revenue line in the business plan.
- **AI content rules:** AI-assisted videos can be monetised. What YouTube refuses to pay for is "inauthentic" mass-produced or repetitive content, for example videos that differ only superficially or reuse the same narration ([summary of the July 2025 update](https://www.netinfluencer.com/youtube-clarifies-july-15-policy-update-repetitious-content-rebranded-as-inauthentic-content/)). Our videos each teach different, reviewed content, which is the allowed case, but a channel of ~40 videos with one template and one AI voice is a **real review risk**. To lower it: vary the openings and the examples; publish at a steady pace, not all at once; add Shorts cut from the traps videos; and consider a human voice-over for the YouTube versions later.
- **AI disclosure:** YouTube requires its "altered or synthetic content" label for realistic content and for synthetic versions of a real person's voice. Our animations with a stock voice are clearly not realistic, so the toggle is likely not required, but our on-screen "AI-narrated" label stays in every video, and we say "AI-narrated" in each description too.
- **Audience setting:** our videos are for ages 13 and up, so the channel and each video are set to **"No, it's not made for kids"**. "Made for kids" is meant for children under 13 and would switch off comments and personalised ads. YouTube has its own limits on ads and features for signed-in users under 18; we don't control those.

### Why the app should not just embed YouTube
- **Ads would play inside a paid product.** If the channel is monetised, embedded videos show the same ads; YouTube says the only way to stop ads on embeds is to turn embedding off ([YouTube Help](https://support.google.com/youtube/answer/132596)). Students who pay us, many of them minors, would see ads mid-lesson.
- **Tracking of minors.** An embed loads YouTube's player and storage on our pages. "Privacy-enhanced mode" (youtube-nocookie.com) reduces this but does not remove it; one developer found storage set before the video was played ([test write-up](https://www.stefanjudis.com/blog/the-lie-of-youtubes-privacy-enhanced-embed-mode)). That conflicts with our "no third-party tracking" promise (`BUILD_PLAN.md` 1.6) and would need adding to `docs/legal/subprocessors.md` and the cookie notice.
- **Less control:** recommended videos from other channels, no data-saver or audio-only mode of ours, no exact link between a video and practice results, and YouTube can remove or demonetise a video at any time.
- **What an embed would save:** hosting at about USD 5 to 65 a month at our early scale (section 7). That is small next to the costs above.

If Atif still prefers embedding to save cost early on, the minimum is: privacy-enhanced embeds, click-to-load (nothing from YouTube loads until the student taps play), the channel left un-monetised, and the notices updated.

### Channel structure and SEO
- **Channel name:** "Examutor". The SAT name goes in titles and descriptions, never in the channel name or logo.
- **Playlists** by section and domain, in curriculum order: Orientation; R&W: Information and Ideas, Craft and Structure, Expression of Ideas, Standard English Conventions; Math: Algebra, Advanced Math, Problem-Solving and Data Analysis, Geometry and Trigonometry.
- **Titles:** describe the skill, then the context, for example "Systems of Linear Equations Explained | Digital SAT Math | Examutor". No "official", no score promises.
- **Descriptions:** a 2-line summary; chapter timestamps (one per scene); "Practise this skill free on Examutor" plus a link; "AI-narrated. Written and checked by Examutor reviewers."; the College Board disclaimer.
- **Captions:** upload our exact WebVTT files instead of YouTube's auto-captions, which are better for accessibility and for search.
- **Shorts:** 30 to 60-second vertical cuts of the traps videos and "Your turn" moments. They need a vertical render (one more output setting).
- **Comments:** many viewers will be 13 to 17. Hold comments for review or allow only approved ones until someone can moderate them.

### Legal and naming caveats (not legal advice)
- "SAT" is a College Board trademark. Using it to describe what the videos cover ("for the digital SAT") is the normal practice, together with the disclaimer already in every video. Don't use College Board or Bluebook logos, screenshots or real questions in videos or thumbnails, and don't imply endorsement ("official", "approved").
- The channel must be owned by Atif's own Google account (or a brand account Atif controls), never by a contractor.
- Add YouTube to the lawyer review list: privacy notice wording on links to YouTube, and AdSense tax and payment terms when the channel is monetised.

### Decisions for Atif
1. Approve the split: concept and orientation videos public on YouTube; all 102 in the app from our own host.
2. Channel name ("Examutor" recommended) and which Google account owns it.
3. Comment setting at launch (held for review recommended).
4. Whether to make Shorts (needs vertical renders).
5. Apply for monetisation when eligible: yes or no (it can wait).

## 8. Where it fits in the code and build order

- **Owner module:** `curriculum` owns `lesson`, `lesson_version` and `media_asset` (host, asset id, duration, captions and transcript). `learner_intelligence` stores watch events through its service interface. `ai_gateway` is not involved at runtime: script drafting is offline authoring tooling, so no student ever triggers an LLM call for a video.
- **Content:** scripts live in `content/sat/lessons/<skill_id>/<lesson_id>.json`, validated by a JSON schema in CI like items. Render tooling lives in `tools/lessons/`, outside the backend runtime.
- **Build order** (fits after `BUILD_PLAN.md` section 3):
  1. **Now, in parallel (offline):** the pilot (section 9). It uses no product code and does not block anything.
  2. **With PR 4 (question bank and practice):** add lesson tables and the import command.
  3. **New PR after PR 7 (practice UI): lesson player** (captions, speed, transcript, data saver, AI label) and "Watch the lesson" links from practice results and the study plan.
  4. **Content track:** 30 Concept videos for release 1, then Worked examples and Traps.
- **Reviewer time** is the real cost and competes with item review, which is the critical path. Estimate: about 30 minutes script review plus 15 minutes watch QA per 5-minute video, so release 1 (30 videos) is about 25 reviewer-hours and the full series about 75.

## 9. Recommendation and pilot

**Recommendation:** option A (Manim animation + stock AI voice), self-hosted on Cloudflare Stream, with the script-first pipeline above. Skip avatars unless the pilot shows students clearly prefer a presenter for orientation.

**Pilot: one 5-minute Concept video for MATH-ALG-04, Systems of two linear equations.** It shows everything the pipeline needs: graph of two lines meeting, substitution and elimination steps checked by SymPy, a "no solution / infinitely many" contrast, and one approved practice item worked through.

Deliverables: the lesson JSON script, the machine-check report, the rendered MP4 (480p and 720p), WebVTT captions and transcript, measured file sizes, and a cost log.

| Item | Cost |
| --- | --- |
| Script drafting, SymPy checks, Manim code | USD 0 (Claude, in this repo) |
| Voice | USD 0 with an offline open-source voice for a first draft, or USD 5 for one month of ElevenLabs Starter (commercial licence), or USD 0 on the Azure free tier |
| Rendering | USD 0 (runs on our machines or CI) |
| Hosting for review | USD 0 (share the MP4 file); USD 5 if we also test Cloudflare Stream |
| Optional avatar comparison (30-second intro) | USD 29 for one month of HeyGen or Synthesia Starter |
| **Cash total** | **USD 0 to 40** |
| Review time | About 2 to 3 hours: Atif or the math reviewer checks the script and watches the video |

Success criteria for the pilot: zero maths errors found in review; captions exactly match narration; 480p file under 20 MB; at least a few students or friends in the age group say they would rather watch it than read the explanation (informal feedback only, no data collected from them).

### Decisions for Atif
1. Approve option A and the pilot topic (MATH-ALG-04), or pick another.
2. Voice for the pilot: free offline draft voice first (recommended), or a paid account (Atif signs up; Claude never holds the credentials).
3. Whether to test an avatar intro (adds about USD 29).
4. Hosting account (Cloudflare Stream recommended) when the lesson player is built, not before.
