#!/usr/bin/env bash
# Create deploy/.env (secrets + address) and the first person allowed in. Run once, as root.
#   sudo deploy/setup-env.sh [domain] [acme-email]
# Without a domain it uses <this server's public IP>.sslip.io, which gets a real HTTPS certificate
# before any DNS is set up.
source "$(dirname "$0")/lib.sh"
need_root

if [ -f .env ]; then
  echo "deploy/.env already exists; leaving it as it is. Edit it with: sudo nano deploy/.env"
else
  # A new .env gets a new random database password, which an existing database will not accept:
  # the API then fails with "password authentication failed". Stop instead of breaking the site.
  if docker volume inspect examutor_pgdata >/dev/null 2>&1; then
    die "deploy/.env is missing but the database volume (examutor_pgdata) still exists.
   Restore deploy/.env from your backup, or, ONLY if the data can be thrown away, remove the
   volume first: sudo docker compose -f deploy/compose.yml down -v"
  fi
  domain="${1:-}"
  if [ -z "$domain" ]; then
    ip="$(curl -fsS --max-time 10 https://api.ipify.org || true)"
    [ -n "$ip" ] || die "Could not find the public IP. Pass the address: sudo deploy/setup-env.sh <domain> <email>"
    domain="$ip.sslip.io"
  fi
  email="${2:-}"
  [ -n "$email" ] || read -rp "Email for HTTPS certificate notices: " email
  [ -n "$email" ] || die "An email is needed for the HTTPS certificate."

  sed -e "s|^EXAMUTOR_DOMAIN=.*|EXAMUTOR_DOMAIN=$domain|" \
      -e "s|^ACME_EMAIL=.*|ACME_EMAIL=$email|" \
      -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(openssl rand -hex 32)|" \
      env.example > .env
  chmod 600 .env
  echo "Wrote deploy/.env for https://$domain (readable by root only)."
fi

mkdir -p access && chmod 755 access
touch access/users.caddy && chmod 644 access/users.caddy
if ! grep -q . access/users.caddy; then
  say "Nobody is allowed in yet. Add the first person:"
  bash "$DEPLOY_DIR/people.sh" add
fi
say "Next: sudo deploy/deploy.sh"
