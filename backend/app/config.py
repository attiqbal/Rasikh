from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="EXAMUTOR_", env_file=".env", extra="ignore")

    env: str = "development"
    database_url: str = "postgresql+psycopg://examutor:examutor@localhost:5432/examutor"
    redis_url: str = "redis://localhost:6379/0"

    # Web app address (used in emailed links) and the origins allowed to call the API.
    public_base_url: str = "http://localhost:3000"
    allowed_origins: list[str] = ["http://localhost:3000"]
    # Optional pattern for more allowed origins, for dev setups whose address is only known at run
    # time (GitHub Codespaces: https://<name>-3000.app.github.dev). Empty = off. Only honoured when
    # env is "development"; never set it in a real environment.
    allowed_origin_pattern: str = ""

    # Sessions
    session_cookie_name: str = "examutor_session"
    session_ttl_days: int = 30
    session_idle_days: int = 7
    # A pupil who signs in with pictures or a card does so on a classroom device the whole class
    # shares, and young pupils do not sign out. That session ends after one school day, so the
    # next child to pick the device up is not inside someone else's account (26 Dec 2026 audit).
    shared_device_session_hours: int = 10

    # Email: "console" prints to the log (development); "postmark" or "resend" sends for real.
    email_provider: str = "console"
    email_from: str = "Rasikh <no-reply@examutor.com>"
    # Footer details printed in every email. Contact addresses default to the published ones; the
    # postal address stays empty (and is left out) until Atif supplies it. The
    # terms and privacy links are left out until those web pages exist. See docs/product/EMAILS.md.
    support_email: str = "support@examutor.com"
    privacy_email: str = "privacy@examutor.com"
    legal_entity: str = "Maiz AI Ltd"  # the company that runs Rasikh
    company_number: str = "17579512"  # Companies House, England and Wales
    legal_address: str = "20 Wenlock Road, London, N1 7GU, England"  # registered office
    terms_url: str = ""  # empty: <public_base_url>/legal/terms, the site's own page
    privacy_url: str = ""  # empty: <public_base_url>/legal/privacy
    # Stripe payments (docs/operations/PAYMENTS.md). Payments are open only when the secret key is
    # set. All three are secrets or switches that come only from the environment.
    stripe_secret_key: str = ""  # sk_test_... while testing, sk_live_... or rk_live_... to go live
    stripe_webhook_secret: str = ""  # whsec_..., from the webhook endpoint in the Stripe dashboard
    stripe_currency: str = "usd"  # package prices are whole USD cents (billing_packages)
    # Stripe product tax code sent with every sale. Required while Managed Payments (Stripe as
    # seller of record, which handles sales tax and VAT) is on.
    # Default: pre-recorded online courses.
    stripe_tax_code: str = "txcd_20060158"
    stripe_automatic_tax: bool = False  # turn on only after Stripe Tax is set up on the account
    postmark_server_token: str = ""  # secret: set only through the environment, never committed
    resend_api_key: str = ""  # secret: set only through the environment, never committed

    # Which questions students may be served. By default only items a human has approved.
    # A private test may set this to true to also serve drafts whose difficulty was reviewed;
    # such items are labelled "unreviewed" in the API and must never be used for public launch.
    serve_unreviewed_items: bool = False
    # Study decks (content/<exam>/flashcards) start as drafts. Only approved decks are shown,
    # unless a private review sets this to true; drafts are then labelled "Draft" in the app.
    show_draft_decks: bool = False

    # Tutor. Every student with guardian consent gets the built-in tutor, which answers from the
    # written explanations, steps, choice rationales and lesson notes (no AI, no network).
    # The AI tutor is on top of that and is decided by the server:
    #   ai_provider: "builtin" (no AI), "anthropic" (needs ai_api_key), "stub" (tests only).
    #   ai_tutor_access: "off" (nobody), "all" (private testing only); otherwise grants decide.
    # A student also needs the guardian's separate AI-tutor consent before anything goes to an AI.
    ai_provider: str = "builtin"
    ai_api_key: str = ""  # secret: set only through the environment, never committed
    ai_model: str = ""  # empty = the provider's default model
    ai_tutor_access: str = "off"
    ai_tutor_daily_cap: int = 30
    ai_tutor_monthly_cap: int = 300  # replies served per student in a rolling 30 days
    # Global spend guard: AI tokens (in + out) per UTC day across all students. Over it, every
    # turn is answered by the built-in tutor until tomorrow. 0 = no guard.
    ai_daily_token_budget: int = 2_000_000
    ai_timeout_s: float = 8.0
    # B9: true only when the configured model runs in Qatar (e.g. a Doha cloud region). Otherwise
    # Rasikh sends pupils' words to a model only where the authority has recorded the PDPPL
    # permission to process children's data outside Qatar (feedback.ai_transfer_permitted).
    ai_model_in_qatar: bool = False
    # Speech to text for oral-check transcripts that a teacher confirms (item 33):
    #   speech_engine: "off" (default), "whisper" (open-source, on this server; needs the
    #   optional `speech` extra: uv sync --extra speech), "stub" (tests only).
    #   speech_model: a Whisper size ("small", "medium", "large-v3-turbo") or a local path.
    speech_engine: str = "off"
    speech_model: str = "small"
    speech_device: str = "auto"  # "cpu", "cuda" or "auto"
    speech_threads: int = 2
    # Database pool per worker. The AI call runs while a connection is held, so give the pool
    # room for a provider slowdown.
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # Desmos graphing calculator, a paid extra on top of the free built-in calculator.
    # Until billing exists: "off" (paid students only, so nobody yet) or "all" (private testing).
    # Switch it on for testing with EXAMUTOR_DESMOS_ACCESS=all.
    desmos_access: str = "off"

    # Feedback emails that ask how an exam went (passed, not passed, prefer not to say). Off until
    # an email provider is chosen; the job in identity.service only sends when this is true.
    # The nightly privacy job (app/privacy/job.py). Off: it only reports what it would delete,
    # changes nothing and sends nothing. On (set at public launch, with the owner's go-ahead): it
    # deletes what docs/legal/data-retention-policy.md says must go.
    retention_enabled: bool = False
    # Where the database and files are kept: the cloud region's code (for example "me-central1",
    # Google Cloud's Doha region), or "qa-onprem". Shown to parents and school leaders. Empty:
    # they are told the location is not confirmed.
    data_region: str = ""
    result_email_enabled: bool = False
    result_email_days_after_exam: int = 14

    # Study plans (Sprint 30-day, Prep 3-month, Mastery 6-month) are sold as packages.
    # Until billing exists:
    # "off" (nobody can enrol; plans can still be previewed) or "all" (private testing only).
    study_plan_access: str = "off"

    # Lecture videos. Files are served from video_base_url as <label>.mp4 and <label>.vtt (for
    # example a CDN folder, or "/videos" for files in web/public/videos on a dev box). Empty =
    # every video shows as "coming". video_dir, if set, is a local folder checked for each file,
    # so only the videos actually present are offered.
    video_base_url: str = ""
    video_dir: str = ""

    # Sign in with Google (docs/product/AGE_AND_FAMILY_ACCESS.md). Empty client id = the Google
    # button is hidden and the endpoints answer 404. google_ask_birthday also asks Google for the
    # birthday on the account (a "sensitive" scope: Google must verify the app before it works
    # for the public); the birthday is turned into an age band and never stored.
    google_client_id: str = ""
    google_client_secret: str = ""  # secret: set only through the environment, never committed
    google_ask_birthday: bool = False

    # --- b2031/B4: staff sign-in with Microsoft Entra / Google Workspace, and MFA ---
    # Empty Microsoft client id = the "Sign in with Microsoft" button is hidden (404). Staff
    # Google sign-in uses the Google client above. mfa_encryption_key encrypts authenticator
    # secrets: "<key id>:<base64 of 32 random bytes>"; required outside development and tests.
    # staff_mfa_enforced is the rollout switch for the identity.staff_mfa_required setting.
    microsoft_client_id: str = ""
    microsoft_client_secret: str = ""  # secret: set only through the environment, never committed
    mfa_encryption_key: str = ""  # secret: set only through the environment, never committed
    staff_mfa_enforced: bool = True
    # Passkeys (WebAuthn): the relying party id is the web app's host name unless set here (set
    # it to the parent domain, e.g. "rasikh.qa", to share passkeys across sub-domains).
    webauthn_rp_id: str = ""
    # National digital ID (OpenID Connect). Empty issuer = not set up (the button is hidden).
    # national_id_hmac_key: secret for the keyed hash of the national subject (base64, 32+
    # bytes); required when the issuer is set. Never log or store the raw identifier.
    national_id_issuer: str = ""
    national_id_authorize_url: str = ""
    national_id_token_url: str = ""
    national_id_client_id: str = ""
    national_id_client_secret: str = ""  # secret: environment only
    national_id_scope: str = "openid"
    national_id_hmac_key: str = ""  # secret: environment only
    # --- end B4 ---

    # Rate limiting: "memory" (single process, dev/tests) or "redis".
    rate_limit_backend: str = "memory"

    # ---- B0 (Rasikh 2031) files: begin ----
    # Uploaded files (lessons, submissions, portfolios). "local" keeps bytes on disk under
    # files_local_dir (development and tests). "s3" talks to an S3-compatible bucket: in
    # production a bucket in the Doha region (Google Cloud me-central1 through its
    # S3-compatible XML API, with HMAC keys), because pupils' data is special-nature data under
    # PDPPL Art. 16 and stays in Qatar. Outside development the region must be in
    # files_allowed_regions, or the store refuses to start (docs/compliance/DATA_RESIDENCY.md).
    files_backend: str = "local"
    files_local_dir: str = "var/files"
    files_endpoint: str = "https://storage.googleapis.com"
    files_bucket: str = ""
    files_region: str = "me-central1"
    files_allowed_regions: list[str] = ["me-central1"]
    files_access_key: str = ""  # secret: set only through the environment, never committed
    files_secret_key: str = ""  # secret: set only through the environment, never committed
    # Virus check for uploads: "host:port" of a ClamAV daemon on the server's own network
    # (app/modules/files/scan.py). Empty: uploads are checked for type only.
    files_scan_clamd: str = ""
    # Signs download links. Left empty, a key is derived from files_secret_key.
    files_url_signing_key: str = ""  # secret: set only through the environment
    # ---- B0 (Rasikh 2031) files: end ----

    # ---- B10 (Rasikh 2031) open standards: begin ----
    # Signing keys come only from the environment (PEM). Empty: LTI launches answer 404 and
    # badges cannot be issued; in development a throwaway key is made at start.
    interop_lti_private_key: str = ""  # secret: RSA private key, PEM
    interop_badge_private_key: str = ""  # secret: Ed25519 private key, PEM
    # Where the API is reached from outside (LTI redirect, CASE and badge URLs). Empty: the
    # public_base_url.
    interop_api_base_url: str = ""
    # ---- B10 (Rasikh 2031) open standards: end ----

    @property
    def cookie_secure(self) -> bool:
        return self.env != "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
