# Calculator (Desmos with a built-in backup)

Math modules, in practice and in mocks, have a calculator button. It opens one of two calculators:

1. **Desmos** graphing calculator, the one the real Digital SAT uses, when a key is configured and
   Desmos can be reached.
2. **Examutor's built-in calculator** (`web/components/exam/local-calculator.tsx`, engine in
   `web/lib/calc.ts`). It runs entirely in the browser: no key, no outside script, no network. It has
   a Calculator view (a list of lines, each with its answer) and a Graph view (functions,
   inequalities, circles and other curves in x and y, with zero, turning-point, y-intercept and
   intersection points labelled), a keypad, and a Rad/Deg switch. Functions and names can be defined
   (`f(x) = x^2 - 4`, `a = 5`, then `f(3) + a`).

The panel switches to the built-in calculator **by itself** when:

- no key is set (`NEXT_PUBLIC_DESMOS_API_KEY` empty);
- the browser reports it is offline;
- the Desmos script is blocked or errors (`onerror`);
- the script has not loaded after 8 seconds;
- Desmos loads but fails to start.

A short line at the top of the panel says which happened. If a key is set, the student can also switch
by hand ("Use built-in" / "Try Desmos"). Work typed into either calculator survives closing and
reopening the panel (Desmos state in memory, built-in lines in `sessionStorage`).

The built-in calculator is our own work and is **not** Desmos: it matches the way a student types
into Desmos for SAT questions, but it does not copy its look or claim to be it.

## Putting the Desmos key in (private server)

The key is a *public* value by design (Desmos puts it in the page URL), so it is not a secret, but it
still stays out of git. It lives only in the server's `deploy/.env`.

1. On the server: `sudo nano deploy/.env`
2. Set the line `NEXT_PUBLIC_DESMOS_API_KEY=` to `NEXT_PUBLIC_DESMOS_API_KEY=<your key>`, with no quotes
   or spaces. Save.
3. Rebuild the web app so the key is baked in: `sudo deploy/deploy.sh --no-pull`
   (the key is read when the web image is built, so changing it needs this rebuild, not just a restart).
4. Open a mock, go to a Math module, tap the calculator button. If you see the Desmos graphing
   calculator, it works. If you see a line at the top saying "this is the built-in calculator", Desmos
   was not usable; the note says why. If the note says "not reachable", check the key's allowed
   domain in your Desmos account matches `EXAMUTOR_DOMAIN`.

To go back to the built-in calculator only, empty the line and run the same deploy command.

Local development: put the same value in `web/.env.local` (git-ignored), then `npm run dev`.

## Before launch

Desmos terms for a commercial product are not public; confirm them with Desmos (see
`docs/product/test-day-simulation.md`) and update `docs/legal/subprocessors.md`. The built-in
calculator remains the fallback either way.
