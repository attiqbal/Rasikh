"""Guards on the shipped deployment files: safe defaults, hardening, log redaction."""

from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[2] / "deploy"


def test_env_template_has_no_free_switches() -> None:
    active = [ln for ln in (DEPLOY / "env.example").read_text().splitlines()
              if ln.strip() and not ln.lstrip().startswith("#")]
    assert "=all" not in "\n".join(active)
    assert "EXAMUTOR_SERVE_UNREVIEWED_ITEMS=false" in active


def test_deploy_script_guards_test_switches() -> None:
    assert "check_test_switches" in (DEPLOY / "deploy.sh").read_text()
    assert "EXAMUTOR_ALLOW_TEST_SWITCHES" in (DEPLOY / "lib.sh").read_text()


def test_a_new_server_can_enrol_staff_authenticators() -> None:
    # 26 Dec 2026 audit: a server set up as documented had no MFA key, so staff sign-in ended at
    # "Authenticator set-up is not available yet" (503), and nothing said why.
    template = (DEPLOY / "env.example").read_text().splitlines()
    assert "EXAMUTOR_MFA_ENCRYPTION_KEY=" in template  # empty in git: the real key is a secret
    assert "EXAMUTOR_MFA_ENCRYPTION_KEY=k1:$(openssl rand -base64 32)" in (
        DEPLOY / "setup-env.sh").read_text()
    assert "EXAMUTOR_FILES_BACKEND=s3" in "\n".join(template)
    assert "warn_school_settings" in (DEPLOY / "deploy.sh").read_text()


def test_the_server_watches_itself_and_can_scan_uploads() -> None:
    # 26 Dec 2026 audit: the health check never touched the database, nothing on the server
    # noticed an outage or errors, and uploads could not be virus-checked at all.
    watch = (DEPLOY / "watch.sh").read_text()
    assert "/api/v1/health/ready" in watch and "alert " in watch and "ping_url" in watch
    jobs = (DEPLOY / "install-jobs.sh").read_text()
    assert "*/5 * * * * root flock -n /run/examutor-watch.lock $DEPLOY_DIR/watch.sh" in jobs
    template = (DEPLOY / "env.example").read_text()
    assert "EXAMUTOR_WATCH_PING_URL=" in template.splitlines()
    assert "#   EXAMUTOR_FILES_SCAN_CLAMD=clamav:3310" in template  # off until switched on
    compose = (DEPLOY / "compose.yml").read_text()
    scanner = compose.split("  clamav:\n")[1].split("\nvolumes:")[0]
    assert 'profiles: ["scan"]' in scanner, "the scanner starts only when asked for"
    assert "ports:" not in scanner, "never reachable from outside"


def test_caddy_caps_webhook_and_redacts_logs() -> None:
    caddy = (DEPLOY / "Caddyfile").read_text()
    assert "max_size 256KB" in caddy
    for name in ("token", "code", "state"):
        assert f"replace {name} REDACTED" in caddy
    assert "nosniff" in caddy


def test_compose_hardened() -> None:
    compose = (DEPLOY / "compose.yml").read_text()
    # Five services, and the optional virus scanner (profile "scan").
    assert compose.count("<<: *hardening") == 6
    assert compose.count("mem_limit:") == 6
    assert compose.count("cap_drop: [ALL]") == 6


def test_obsolete_lock_script_removed() -> None:
    assert not (DEPLOY / "people.sh").exists()
