#!/usr/bin/env bash
# One-time preparation of a fresh Ubuntu server (tested target: Oracle Cloud, Ubuntu 24.04+/26.x).
# Run as root (sudo) after cloning the repo. Safe to run again.
#
#   - Docker Engine + Compose (Ubuntu's own packages, so it works on brand-new Ubuntu releases)
#   - firewall: only SSH (22), HTTP (80) and HTTPS (443) reach the server
#   - automatic security updates, fail2ban for SSH
#   - a nightly database backup at 03:15 server time (deploy/backup.sh)
source "$(dirname "$0")/lib.sh"
need_root

say "Installing Docker, Compose and security tools"
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y docker.io docker-compose-v2 unattended-upgrades fail2ban git curl openssl
systemctl enable --now docker
dpkg-reconfigure -f noninteractive unattended-upgrades || true
docker compose version

say "Opening ports 80 and 443"
if [ -f /etc/iptables/rules.v4 ] && systemctl list-unit-files | grep -q netfilter-persistent; then
  # Oracle Cloud's Ubuntu images ship their own iptables rules that reject everything but SSH.
  # Open web ports above that reject rule and save, so it survives reboots. (Do not enable ufw on
  # Oracle; it fights these rules.)
  for rule in "-p tcp --dport 80" "-p tcp --dport 443" "-p udp --dport 443"; do
    # shellcheck disable=SC2086
    if ! iptables -C INPUT -m state --state NEW $rule -j ACCEPT 2>/dev/null; then
      pos=$(iptables -L INPUT --line-numbers -n | awk '$2 == "REJECT" {print $1; exit}')
      # shellcheck disable=SC2086
      iptables -I INPUT "${pos:-1}" -m state --state NEW $rule -j ACCEPT
    fi
  done
  netfilter-persistent save
  echo "iptables updated (Oracle-style image)."
elif command -v ufw >/dev/null; then
  ufw allow OpenSSH
  ufw allow 80/tcp
  ufw allow 443
  ufw --force enable
  echo "ufw enabled: 22, 80, 443."
fi
echo "On Oracle Cloud you must ALSO allow 80 and 443 in the VCN security list (see the runbook)."

say "Nightly database backup"
cat > /etc/cron.d/examutor-backup <<CRON
# Examutor: nightly Postgres backup, keeps 14 days in /var/backups/examutor
15 3 * * * root $DEPLOY_DIR/backup.sh >> /var/log/examutor-backup.log 2>&1
CRON
chmod 644 /etc/cron.d/examutor-backup
mkdir -p /var/backups/examutor && chmod 700 /var/backups/examutor
mkdir -p /srv/examutor/videos && chmod 755 /srv/examutor/videos   # lecture videos (deploy/videos.sh)

say "Done. Next: sudo deploy/setup-env.sh"
