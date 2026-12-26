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


def test_caddy_caps_webhook_and_redacts_logs() -> None:
    caddy = (DEPLOY / "Caddyfile").read_text()
    assert "max_size 256KB" in caddy
    for name in ("token", "code", "state"):
        assert f"replace {name} REDACTED" in caddy
    assert "nosniff" in caddy


def test_compose_hardened() -> None:
    compose = (DEPLOY / "compose.yml").read_text()
    assert compose.count("<<: *hardening") == 5
    assert compose.count("mem_limit:") == 5
    assert compose.count("cap_drop: [ALL]") == 5


def test_obsolete_lock_script_removed() -> None:
    assert not (DEPLOY / "people.sh").exists()
