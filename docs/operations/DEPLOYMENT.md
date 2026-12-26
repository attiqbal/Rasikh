# Deployment: the locked private server

Examutor runs on one server. Everything needed is in `deploy/`; this page is the runbook. The
browser password lock (`deploy/people.sh`) was removed on 2026-11-11 and the script is gone: the
site is open and the app checks every session itself. `deploy/env.example` is safe by default (no
free paid features, no drafts); the private-test switches are described in
`docs/operations/GO_LIVE.md`, Part 4, and `deploy/deploy.sh` refuses to start a non-development
server with them on unless `EXAMUTOR_ALLOW_TEST_SWITCHES=1` is set.

Current target: an Oracle Cloud VM (1 core, 8 GB RAM, Ubuntu 26.x), domain on Cloudflare.

## How it fits together

```
browser ──HTTPS──> Caddy (ports 80/443)
                     │  HTTPS certificate from Let's Encrypt, renewed automatically
                     ├── /api/v1/*  ──> api   (FastAPI; runs migrations on start)
                     ├── /videos/*  ──> files in /srv/examutor/videos (lecture videos)
                     └── everything ──> web   (Next.js)
                                         api ──> postgres (data)   api ──> redis (rate limits)
```

| Piece | Where |
|---|---|
| Services | `deploy/compose.yml` (Docker Compose, project name `examutor`) |
| Images | `deploy/api.Dockerfile`, `deploy/web.Dockerfile` (built on the server from this repo) |
| HTTPS, headers, log redaction | `deploy/Caddyfile` |
| Settings and secrets | `deploy/.env` on the server only (template: `deploy/env.example`; git-ignored) |
| Backups | `/var/backups/examutor` on the server, nightly at 03:15 + before every deploy |
| Lecture videos | `/srv/examutor/videos` on the server (`<label>.mp4` + `.vtt`; never in git) |

Only ports 22, 80 and 443 are open. Postgres, Redis, the API and the web app have no published
ports; they talk on a private Docker network.

### Accounts

The site is open; people sign in with an Examutor account. When no email provider is set
(`EXAMUTOR_EMAIL_PROVIDER=console`) sign-up and reset emails are not delivered, so the owner makes
accounts with `deploy/account.sh` (verified email, one student profile with consent recorded). It
goes through the normal identity service flows, so the audit log and consent records are the same
as a real sign-up. Set `postmark` or `resend` plus its key before a public launch.

## First-time setup

About 20 minutes. Steps 1 and 4 are in web consoles; the rest is copy and paste in an SSH session.

### 1. Oracle Cloud console: open ports 80 and 443

Oracle blocks web traffic twice: in the cloud network and on the VM itself. `server-setup.sh`
handles the VM; this step handles the network.

1. Oracle Cloud console > **Compute > Instances** > your instance.
2. Under **Primary VNIC**, click the **Subnet** link, then **Security Lists** > the default list.
3. **Add Ingress Rules**, Source CIDR `0.0.0.0/0`, IP protocol TCP, destination port `80`. Add another
   for TCP `443`. (Optional: UDP `443` for HTTP/3.)

Also note the instance's **public IP address**.

### 2. Get the code onto the server

Everything runs as the normal **`ubuntu`** login, which has passwordless `sudo` on Oracle's image.
Do not use `sudo -i` or make other users: the checkout, the GitHub key and Claude Code all belong
to `ubuntu`, and only the scripts themselves run with `sudo`. (Mixing users is what locked the
first install up on 2026-11-04.)

The repo is private, so the server gets a read-only **deploy key**. SSH in (`ssh ubuntu@<ip>`) and:

```bash
ssh-keygen -t ed25519 -N "" -f ~/.ssh/examutor_deploy -C examutor-server && printf 'Host github.com\n  IdentityFile ~/.ssh/examutor_deploy\n  IdentitiesOnly yes\n' >> ~/.ssh/config && cat ~/.ssh/examutor_deploy.pub
```

On GitHub: repo **Settings > Deploy keys > Add deploy key**, paste the line it printed, leave
"Allow write access" **off**. Then (answer `yes` to GitHub's host key):

```bash
sudo mkdir -p /opt/examutor && sudo chown ubuntu:ubuntu /opt/examutor && git clone git@github.com:attiqbal/examutor.git /opt/examutor && cd /opt/examutor
```

### 3. Prepare the server, settings and the first person

```bash
sudo deploy/server-setup.sh && sudo usermod -aG docker ubuntu   # Docker, firewall, updates, nightly backup
sudo deploy/setup-env.sh "" you@example.com                      # deploy/.env
```

`setup-env.sh` with an empty first argument uses `<public-ip>.sslip.io` as the address. That name
always points at the IP inside it, so Caddy can get a real HTTPS certificate before any DNS is set
up. `deploy/.env` stays root-only on purpose.

### 4. Deploy

```bash
sudo deploy/deploy.sh --no-pull && sudo deploy/account.sh create attiqbal@gmail.com Atif 18+
```

The first build takes about 10 minutes on 1 core. Open `https://<public-ip>.sslip.io`, then sign in to Examutor with the email and the password
`account.sh` printed.

### 5. Claude Code on the server (optional)

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Log out and back in, then `cd /opt/examutor && claude`. Running as `ubuntu`, it can edit the
checkout, `git pull`, and run the deploy scripts with `sudo`.

## Day to day

All commands from `/opt/examutor` as `ubuntu`. The scripts need `sudo` in front, e.g.
`sudo deploy/deploy.sh`; the table leaves it out for space.

| Task | Command |
|---|---|
| Deploy the latest `main` | `deploy/deploy.sh` (backup, pull, build, restart, import questions) |
| Make an account | `deploy/account.sh create <email> <nickname> [13-15\|16-17\|18+]` |
| Forgotten app password | `deploy/account.sh reset-password <email>` (signs them out everywhere) |
| Open Admin (packages, prices, voucher codes) to an account | `deploy/account.sh make-admin <email>`, then sign out and in again |
| Status / logs | `docker compose -f deploy/compose.yml ps` / `... logs -f --tail 100 api` |
| Restart one part | `docker compose -f deploy/compose.yml restart api` |
| Database shell | `docker compose -f deploy/compose.yml exec postgres psql -U examutor` |

Passwords are generated, printed once, and stored only as hashes. Send them to the person
privately (not in the same message as the address).

Accounts for anyone under 18 need a guardian's consent; for the private test, create the account
in the guardian's name with the student's nickname, as `account.sh` does.

Database migrations run automatically when the API container starts. Draft questions are refreshed
by the import step; approved/published questions are never changed by it (invariant 4).

## Lecture videos

The 203 rendered videos (about 1 GB) are served from the server itself, behind the same
password lock as the app. Caddy serves `/videos/<label>.mp4` with range requests (seeking works
without downloading the whole file) and `Cache-Control: private`. The API marks a video "ready"
only when its file is in the folder, so missing ones show as "coming".

**1. From your Mac** (Terminal). This copies only `.mp4` and `.vtt` files from the Examutor folder,
keeping any subfolders. It resumes if interrupted, so just run it again:

```bash
rsync -av --partial --progress --prune-empty-dirs \
  --exclude='*_vertical.mp4' --exclude='*_480p.mp4' --exclude='*_1080p.mp4' \
  --include='*/' --include='*.mp4' --include='*.vtt' --exclude='*' \
  ~/AgenticAI/Examutor/video/ ubuntu@<server-ip>:videos-upload/
```

(Use the same user and key you SSH in with. If the videos are in a subfolder, you can point at it
directly, e.g. `~/AgenticAI/Examutor/video/`.)

**2. On the server:**

```bash
sudo /opt/examutor/deploy/videos.sh /home/ubuntu/videos-upload   # renames + copies, checks disk
sudo /opt/examutor/deploy/videos.sh status                       # e.g. "203 of 204", disk free
rm -rf /home/ubuntu/videos-upload
```

It accepts the render names (`examutor_<label>_720p.mp4`, `examutor_<label>.vtt`) in any
subfolder, takes only labels in `content/sat/plans/video_catalogue.json`, and lists any it could
not find. No restart is needed. To replace a video, upload and run it again; the newer file wins.

A server set up before this section existed needs one `sudo deploy/deploy.sh` first, so Caddy and
the API see the folder.

**Space and bandwidth.** Oracle's default boot volume is about 47 GB, so 1 GB is small
(`videos.sh` refuses if less than the upload + 2 GB would be left). Oracle includes 10 TB a month
of outbound traffic. One full watch of every video is about 1 GB, so even 100 people watching
everything is about 100 GB, far below that. If the series gets much bigger, or the site goes
public, move the files to a video host or CDN and point `EXAMUTOR_VIDEO_BASE_URL` at it.

## Moving to the real domain (Cloudflare)

1. Cloudflare dashboard > the domain > **DNS > Records > Add record**: type `A`, name `@`, IPv4 =
   the server's public IP, **Proxy status: DNS only (grey cloud)**. Grey cloud keeps things simple:
   Caddy gets the certificate directly and the password prompt works unchanged. (Orange-cloud
   proxying can come later; it needs SSL mode "Full (strict)".)
2. Wait until `dig +short examutor.com` shows the server's IP (usually a few minutes).
3. On the server: set `EXAMUTOR_DOMAIN=examutor.com` in `deploy/.env` (`nano deploy/.env`), then
   `deploy/deploy.sh --no-pull`. Caddy fetches the new certificate on its own; sessions from the old
   address end, so sign in again.

`www.examutor.com` is not served yet; add it when the site goes public.

Status: done on 2026-11-04. The private server answers at https://examutor.com (A record, grey
cloud, Let's Encrypt certificate from Caddy).

Keep a copy of `deploy/.env` somewhere safe (a password manager). If it is lost and recreated,
`setup-env.sh` makes a new database password that the existing database will not accept, so it now
refuses to run while the `examutor_pgdata` volume exists.

## Backups and restore

See `docs/operations/BACKUP_RESTORE.md`.

## Settings in deploy/.env

| Setting | Private server value | Why |
|---|---|---|
| `EXAMUTOR_ENV` | `staging` | Secure cookies; the dev-only origin pattern is ignored |
| `EXAMUTOR_EMAIL_PROVIDER` | `console` | No provider chosen yet; logs recipient + subject only |
| `EXAMUTOR_SERVE_UNREVIEWED_ITEMS` | `true` | Private test only. Must be `false` before any public launch |
| `EXAMUTOR_AI_TUTOR_ACCESS` | `all` | AI tutor for everyone whose guardian allowed it; private test only |
| `EXAMUTOR_AI_PROVIDER` | `builtin` | Built-in tutor, no AI and no key. `anthropic` adds Claude on top (see `docs/ai/AI_GATEWAY.md`). An old `stub` value now also means the built-in tutor |
| `EXAMUTOR_AI_API_KEY` / `EXAMUTOR_AI_MODEL` | empty | The AI key (secret, only in `deploy/.env`) and an optional model name |
| `EXAMUTOR_STUDY_PLAN_ACCESS` | `all` | No billing yet; private test only |
| `EXAMUTOR_DESMOS_ACCESS` | `all` | Desmos is a paid extra; until billing exists this flag stands in for it. `off` = nobody has it. Restart the API after changing |
| `NEXT_PUBLIC_DESMOS_API_KEY` | empty | Paste the Desmos key, then `deploy.sh --no-pull` (steps in `CALCULATOR.md`). Optional: adds a "Try Desmos" button. Empty = built-in calculator only |
| `POSTGRES_PASSWORD` | random | Made by `setup-env.sh`. To change it later, change it in Postgres first (`ALTER ROLE examutor PASSWORD ...`), then here |

The compose file sets the database/Redis addresses, `EXAMUTOR_PUBLIC_BASE_URL` and
`EXAMUTOR_ALLOWED_ORIGINS` from `EXAMUTOR_DOMAIN`, so they cannot drift apart.

## Before any public launch (not now)

Not part of the private server; listed so it is not forgotten: email provider, real AI provider,
`SERVE_UNREVIEWED_ITEMS=false`, billing-based access, lawyer review of `docs/legal`, off-site
encrypted backups with a restore drill, monitoring/alerting, removing the site lock. Production
deploys need Atif's explicit approval (CLAUDE.md).

## Notes for Oracle Cloud

- Always Free VMs that stay almost idle for a week can be reclaimed by Oracle. A paid
  (Pay As You Go) account is not affected. Keep backups copied off the server either way.
- Do not enable `ufw` on Oracle's Ubuntu image; it conflicts with the image's own iptables rules,
  which `server-setup.sh` edits and saves instead.
- Both x86 and Arm (Ampere) shapes work; every image used is multi-architecture.

## Monitoring

Nothing in the stack pages anyone by itself; set these up once (no credentials belong in the repo).

- **Uptime, from outside:** add an external monitor (UptimeRobot, Better Stack or similar, free
  tiers are enough) on `https://<domain>/api/v1/health/ready` every minute, expecting HTTP 200 and
  the text `"status":"ok"`, with email or phone alerts to the owner. That address answers 503 when
  the API is up but cannot reach its database or its rate-limit store, so it catches a server that
  is running and serving nothing. (`/api/v1/health` only says the API process is alive.) Add a
  second monitor on `https://<domain>/` for the web app.
- **Uptime and errors, from the server:** `deploy/watch.sh` runs every 5 minutes
  (`deploy/install-jobs.sh` installs it). It asks the same readiness check and the web app, counts
  unhandled errors in the API log, and mails `EXAMUTOR_ALERT_EMAIL` when the service stops
  answering, when it is back, and at most hourly while errors keep coming. Set
  `EXAMUTOR_WATCH_PING_URL` to a dead-man's-switch address so that silence from the server is
  noticed too. It reads and sends nothing about a person.
- **Payments:** in the Stripe dashboard turn on webhook failure emails (Developers, Webhooks, the
  endpoint, alerts). A failing webhook means paid customers are not unlocked.
- **Backups:** a dead-man's-switch check (healthchecks.io style) per job; see
  `docs/operations/BACKUP_RESTORE.md`.
- **Errors:** the watch job above mails a count; read the errors themselves with
  `docker compose -f deploy/compose.yml logs --since 15m api | grep -i -E -A 20 'traceback'`.
  A hosted error tracker is a later step and must scrub personal data before sending anything
  off the server.
- **Virus check for uploads:** off by default. Every upload is always checked to be the kind of
  file it claims; to scan for viruses as well set `COMPOSE_PROFILES=scan` and
  `EXAMUTOR_FILES_SCAN_CLAMD=clamav:3310` in `deploy/.env` (see `deploy/env.example`) and deploy.
  The scanner (ClamAV) needs about 2 GB of memory.
- The API's interactive docs (`/api/v1/docs`, `/api/v1/openapi.json`) exist only when
  `EXAMUTOR_ENV=development`.
