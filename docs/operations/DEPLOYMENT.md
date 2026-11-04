# Deployment: the locked private server

Examutor runs on one private server, locked so that only approved people can open it. Everything
needed is in `deploy/`; this page is the runbook. Nothing here is a public launch: the server
serves draft questions and the tutor to everyone, which is only allowed because nobody
outside the approved list can reach it.

Current target: an Oracle Cloud VM (1 core, 8 GB RAM, Ubuntu 26.x), domain on Cloudflare.

## How it fits together

```
browser ──HTTPS──> Caddy (ports 80/443)
                     │  1. password prompt for everything (deploy/access/users.caddy)
                     │  2. HTTPS certificate from Let's Encrypt, renewed automatically
                     ├── /api/v1/*  ──> api   (FastAPI; runs migrations on start)
                     └── everything ──> web   (Next.js)
                                         api ──> postgres (data)   api ──> redis (rate limits)
```

| Piece | Where |
|---|---|
| Services | `deploy/compose.yml` (Docker Compose, project name `examutor`) |
| Images | `deploy/api.Dockerfile`, `deploy/web.Dockerfile` (built on the server from this repo) |
| Lock + HTTPS | `deploy/Caddyfile` |
| Settings and secrets | `deploy/.env` on the server only (template: `deploy/env.example`; git-ignored) |
| People allowed in | `deploy/access/users.caddy` on the server only (bcrypt hashes; git-ignored) |
| Backups | `/var/backups/examutor` on the server, nightly at 03:15 + before every deploy |

Only ports 22, 80 and 443 are open. Postgres, Redis, the API and the web app have no published
ports; they talk on a private Docker network.

### Two locks

1. **The site lock** (Caddy): a browser username/password prompt in front of every page and every
   API call. Without it you get `401` and nothing else, and search engines see nothing
   (`X-Robots-Tag: noindex` is also sent). One line per person, so access can be removed per person:
   `deploy/people.sh`.
2. **The Examutor account** inside the app, as usual. Email delivery is not set up yet (provider
   undecided), so sign-up and reset emails never arrive. The owner makes accounts with
   `deploy/account.sh` instead: verified email, one student profile with consent recorded, AI tutor
   on. It goes through the normal identity service flows, so the audit log and consent records are
   the same as a real sign-up.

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

The repo is private, so the server gets a read-only **deploy key**. SSH in (`ssh ubuntu@<ip>`) and:

```bash
sudo -i                                   # everything below runs as root
ssh-keygen -t ed25519 -N "" -f ~/.ssh/examutor_deploy -C "examutor server"
cat >> ~/.ssh/config <<'EOF'
Host github.com
  IdentityFile ~/.ssh/examutor_deploy
  IdentitiesOnly yes
EOF
cat ~/.ssh/examutor_deploy.pub            # copy this line
```

On GitHub: repo **Settings > Deploy keys > Add deploy key**, paste it, leave "Allow write access"
**off**. Then on the server:

```bash
apt-get update && apt-get install -y git
git clone git@github.com:attiqbal/examutor.git /opt/examutor
cd /opt/examutor
```

### 3. Prepare the server, settings and the first person

```bash
deploy/server-setup.sh        # Docker, firewall (Oracle iptables), security updates, nightly backup
deploy/setup-env.sh           # writes deploy/.env; asks for an email; then adds the first person
```

`setup-env.sh` with no arguments uses `<public-ip>.sslip.io` as the address. That name always
points at the IP inside it, so Caddy can get a real HTTPS certificate before any DNS is set up.
It then runs `people.sh add`: pick a username (e.g. `atif`) and **save the password it prints**,
it is shown once.

### 4. Deploy

```bash
deploy/deploy.sh --no-pull    # first build takes ~10 minutes on 1 core
deploy/account.sh create attiqbal@gmail.com Atif 18+     # prints the app password once
```

Open `https://<public-ip>.sslip.io`, enter the site username/password, then sign in to Examutor
with the email and the password `account.sh` printed.

## Day to day

All commands from `/opt/examutor` as root (`sudo -i`).

| Task | Command |
|---|---|
| Deploy the latest `main` | `deploy/deploy.sh` (backup, pull, build, restart, import questions) |
| Let someone in | `deploy/people.sh add <username>`, then `deploy/account.sh create <email> <nickname> [13-15\|16-17\|18+]` |
| New site password | `deploy/people.sh password <username>` |
| Take someone's access away | `deploy/people.sh remove <username>` (instant) |
| Forgotten app password | `deploy/account.sh reset-password <email>` (signs them out everywhere) |
| Who has access | `deploy/people.sh list` |
| Status / logs | `docker compose -f deploy/compose.yml ps` / `... logs -f --tail 100 api` |
| Restart one part | `docker compose -f deploy/compose.yml restart api` |
| Database shell | `docker compose -f deploy/compose.yml exec postgres psql -U examutor` |

Passwords are generated, printed once, and stored only as hashes. Send them to the person
privately (not in the same message as the address).

Accounts for anyone under 18 need a guardian's consent; for the private test, create the account
in the guardian's name with the student's nickname, as `account.sh` does.

Database migrations run automatically when the API container starts. Draft questions are refreshed
by the import step; approved/published questions are never changed by it (invariant 4).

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
| `NEXT_PUBLIC_DESMOS_API_KEY` | empty | Add when the key arrives, then `deploy.sh --no-pull` |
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
