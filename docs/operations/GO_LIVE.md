# Go-live guide for Claude Code on the server

This file is written for the Claude Code session that runs on the Examutor server
(`/opt/examutor`, user `ubuntu`). Atif hands it over with a message such as "follow
docs/operations/GO_LIVE.md, Part 1". Work through one part at a time and report back at the end of
each part. The parts are in order: check, deploy, test, launch settings.

To read this guide before the pull request is merged:

```bash
cd /opt/examutor
git fetch origin claude/project-thread-mscj6f
git show origin/claude/project-thread-mscj6f:docs/operations/GO_LIVE.md
```

## Rules for every part

- Never print a secret. For a key, password or token say only "set" or "empty", plus the public
  prefix where it helps (`sk_test`, `sk_live`, `rk_live`, `whsec`).
- Never write a secret into the repository, a commit, a log or a chat message.
- Part 1 and Part 3 change nothing. Part 2 and Part 4 change the live site, so run them only when
  Atif has told you in that session to deploy or to change the launch settings.
- Do not edit code on the server. If something needs a code change, report it; the change is made
  on GitHub and deployed from `main`.
- Do not change DNS, rotate credentials or edit the database by hand.
- If a step fails, stop, copy the last 40 lines of output into your report and wait.

## Part 1: read-only check of the server (changes nothing)

Run these and put the answers in one report.

```bash
cd /opt/examutor
git log -1 --format='%h %s %ci'; git branch --show-current; git status --short | head
sudo docker compose --project-directory deploy -f deploy/compose.yml ps
df -h / ; free -m
```

Settings. List the variable names, and the values of the non-secret switches only:

```bash
sudo sed -E 's/=.*//' deploy/.env | grep -v '^#' | grep -v '^$'
sudo grep -E '^(EXAMUTOR_DOMAIN|EXAMUTOR_ENV|EXAMUTOR_EMAIL_PROVIDER|EXAMUTOR_SERVE_UNREVIEWED_ITEMS|EXAMUTOR_SHOW_DRAFT_DECKS|EXAMUTOR_AI_TUTOR_ACCESS|EXAMUTOR_STUDY_PLAN_ACCESS|EXAMUTOR_DESMOS_ACCESS|EXAMUTOR_AI_PROVIDER|EXAMUTOR_STRIPE_AUTOMATIC_TAX|EXAMUTOR_STRIPE_CURRENCY)=' deploy/.env
# Secrets: set or empty, and the Stripe mode, without showing the value.
for k in EXAMUTOR_STRIPE_SECRET_KEY EXAMUTOR_STRIPE_WEBHOOK_SECRET EXAMUTOR_AI_API_KEY EXAMUTOR_GOOGLE_CLIENT_ID EXAMUTOR_GOOGLE_CLIENT_SECRET; do
  v="$(sudo grep -E "^$k=" deploy/.env | tail -n1 | cut -d= -f2-)"
  if [ -z "$v" ]; then echo "$k: empty"; else echo "$k: set ($(printf '%s' "$v" | cut -c1-7)...)"; fi
done
```

The seven characters shown are the public prefix only (`sk_test`, `sk_live`, `rk_live`, `whsec_…`).
For the Google client id and the AI key report just "set".

The live site:

```bash
curl -s -o /dev/null -w 'home %{http_code}\n' https://examutor.com/
curl -s https://examutor.com/api/v1/health; echo
curl -s https://examutor.com/api/v1/payments/status; echo
curl -s -o /dev/null -w 'webhook without signature %{http_code} (400 is right, 503 means no webhook secret)\n' -X POST https://examutor.com/api/v1/payments/stripe/webhook -d '{}'
grep -n -i 'basic_auth\|basicauth' deploy/Caddyfile || echo 'no password lock in the Caddyfile'
```

Backups:

```bash
sudo ls -1 /var/backups/examutor | wc -l; sudo ls -1t /var/backups/examutor | head -3
cat /etc/cron.d/examutor-backup 2>/dev/null || echo 'no backup cron file'
```

Report: the commit that is running, which services are up, each switch, Stripe set or empty and
its mode (test or live), the four curl answers, whether the password lock is on, the number of
backups and the newest one, free disk and memory.

**Stripe is ready for real payments only if all of these are true:** the secret key starts with
`sk_live` or `rk_live`, the webhook secret is set, `payments/status` says payments are enabled,
and the webhook answers 400 to an unsigned call. If the key is empty or starts with `sk_test`,
say so plainly: Atif then has to paste the live values into `deploy/.env` himself (the steps are in
`docs/operations/PAYMENTS.md`, "Going live").

## Part 2: deploy (only when Atif says "deploy" in your session)

Before you start, confirm that pull request #104 is merged into `main` on GitHub
(`git fetch origin && git log origin/main --oneline | head -5` should show its merge).

```bash
cd /opt/examutor
git status --short            # must be empty; if not, stop and report
sudo deploy/deploy.sh         # backup, pull main, build, restart, import the question bank
```

The build takes several minutes on this server. Migrations run by themselves when the API starts.
When it ends with "Live at https://examutor.com", go straight to Part 3.

If the deploy fails after the backup, the old containers usually keep running. Report the output.
Do not restore a backup unless Atif asks; the steps are in `docs/operations/BACKUP_RESTORE.md`.

## Part 3: tests after a deploy (changes nothing)

```bash
cd /opt/examutor
git log -1 --format='%h %s'
sudo docker compose --project-directory deploy -f deploy/compose.yml ps
sudo docker compose --project-directory deploy -f deploy/compose.yml logs --tail 30 api | grep -i -E 'error|traceback' || echo 'no errors in the last api log lines'

# Public pages: every line must say 200.
for p in / /courses /courses/sat /courses/gre /courses/gmat /packages /about /how-it-works \
         /legal /legal/terms /legal/privacy /legal/cookies /legal/guardian-consent \
         /legal/student-notice /legal/ai-tutor /legal/data-retention /legal/subprocessors \
         /sign-in /sign-up /sitemap.xml /robots.txt /llms.txt; do
  printf '%s %s\n' "$(curl -s -o /dev/null -w '%{http_code}' "https://examutor.com$p")" "$p"
done

# A page that does not exist must say 404, and the legal pages must show version 1.0.
curl -s -o /dev/null -w 'missing page %{http_code}\n' https://examutor.com/no-such-page
curl -s https://examutor.com/legal/terms | grep -o 'Version: [0-9.a-z-]*' | head -1
curl -s https://examutor.com/legal/privacy | grep -o 'Version: [0-9.a-z-]*' | head -1

# API.
curl -s https://examutor.com/api/v1/health; echo
curl -s https://examutor.com/api/v1/payments/status; echo
curl -s -o /dev/null -w 'signed-out API call %{http_code} (401 or 403 is right)\n' https://examutor.com/api/v1/me
```

Report each line that is not what it should be. A pass is: all public pages 200, the missing page
404, both legal pages "Version: 1.0", health ok, the signed-out call 401 or 403, no errors in the log.

Then ask Atif to do the one test a script cannot do: sign in on his phone, open the GRE course
from the account menu, start a quick practice set, and open the Packages page.

## Part 4: launch settings (only when Atif says so)

The server has run with private-test switches. They are changed together at launch, after
Atif's go-ahead, because they decide what is free and what is paid:

| Variable in `deploy/.env` | Private test | Public launch |
|---|---|---|
| `EXAMUTOR_SERVE_UNREVIEWED_ITEMS` | `true` | `false` (only released content is shown) |
| `EXAMUTOR_SHOW_DRAFT_DECKS` | `true` or unset | `false` |
| `EXAMUTOR_AI_TUTOR_ACCESS` | `all` | `off` (the AI add-on is bought or granted) |
| `EXAMUTOR_STUDY_PLAN_ACCESS` | `all` | `off` (plans come with a package or a code) |
| `EXAMUTOR_DESMOS_ACCESS` | `all` | `off` |

Do not switch `EXAMUTOR_SERVE_UNREVIEWED_ITEMS` to `false` until the release of the GRE and GMAT
lessons and decks has been deployed, or those courses lose their lessons. This guide is updated on
the branch when that release lands; read it again before Part 4.

After a change to `deploy/.env`:

```bash
cd /opt/examutor/deploy && sudo docker compose up -d --no-deps api
```

then run Part 3 again.
