#!/usr/bin/env bash
# Who may open the site at all (the browser password prompt in front of everything).
#   sudo deploy/people.sh add [username]      new person; prints a generated password once
#   sudo deploy/people.sh password <username> new password for someone
#   sudo deploy/people.sh remove <username>   takes their access away at once
#   sudo deploy/people.sh list
# Passwords are stored only as bcrypt hashes in deploy/access/users.caddy (never in git).
# This is separate from their Examutor account (deploy/account.sh).
source "$(dirname "$0")/lib.sh"
need_root
file="$DEPLOY_DIR/access/users.caddy"
mkdir -p "$DEPLOY_DIR/access"; touch "$file"

caddy_image() { awk '/image: caddy/ {print $2; exit}' "$DEPLOY_DIR/compose.yml"; }
hash_of() { docker run --rm "$(caddy_image)" caddy hash-password --plaintext "$1"; }
reload() {
  if dc ps --status running caddy 2>/dev/null | grep -q caddy; then
    dc exec -T caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null 2>&1
    echo "Caddy reloaded; the change is live."
  fi
}
valid() { [[ "$1" =~ ^[a-z0-9][a-z0-9._-]{1,31}$ ]] || die "Username: 2-32 lowercase letters, digits, . _ -"; }
exists() { grep -qE "^$1 " "$file"; }
new_password() { openssl rand -base64 24 | tr -d '/+=' | cut -c1-20; }

set_password() {  # set_password <username>
  local user=$1 pw tmp
  pw="$(new_password)"
  tmp="$(mktemp)"
  grep -vE "^$user " "$file" > "$tmp" || true
  echo "$user $(hash_of "$pw")" >> "$tmp"
  cat "$tmp" > "$file"; rm -f "$tmp"
  printf '\n  Site username: %s\n  Site password: %s\n  (shown once; send it privately)\n\n' "$user" "$pw"
}

case "${1:-}" in
  add)
    user="${2:-}"; [ -n "$user" ] || read -rp "Username (e.g. atif): " user
    user="${user,,}"  # usernames are lowercase; accept "Atif" as "atif"
    valid "$user"; exists "$user" && die "$user already has access. Use: people.sh password $user"
    set_password "$user"; reload ;;
  password)
    user="${2:?username}"; exists "$user" || die "No such person: $user"
    set_password "$user"; reload ;;
  remove)
    user="${2:?username}"; exists "$user" || die "No such person: $user"
    tmp="$(mktemp)"; grep -vE "^$user " "$file" > "$tmp" || true; cat "$tmp" > "$file"; rm -f "$tmp"
    grep -q . "$file" || echo "Note: nobody is left; Caddy will refuse to start until someone is added."
    echo "Removed $user."; reload ;;
  list) cut -d' ' -f1 "$file" ;;
  *) sed -n '2,8p' "$0"; exit 2 ;;
esac
