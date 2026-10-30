# Cookie and Storage Notice (DRAFT)

We use only what the service needs. We do not use advertising, analytics-tracking or cross-site cookies.

| Name (planned) | Type | Purpose | Lifetime |
| --- | --- | --- | --- |
| session | Cookie, HttpOnly, Secure, SameSite=Lax | Keeps you signed in | Up to [30] days, or until sign-out |
| csrf | Cookie | Protects forms from forgery | Session |
| preferences | Local storage | Theme, reduced motion, timer-hide choice | Until cleared |
| offline outbox | IndexedDB | Holds in-progress answers until they sync | Until synced, max [14] days |

Because these are strictly necessary, consent banners are not required in most places (**LAWYER** to confirm for each market). If we later add measurement tools, they will be off by default, cookieless where possible, and added here first.

Browser settings can block these, but sign-in and offline saving will then not work.
