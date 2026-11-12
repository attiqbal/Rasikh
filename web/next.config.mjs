// The browser talks to the API through the web app's own address, so the session cookie is
// first-party. Set EXAMUTOR_API_URL where the API runs.
const api = process.env.EXAMUTOR_API_URL ?? "http://localhost:8000";

// Report-only Content-Security-Policy: browsers log what it would block (see the console) without
// blocking anything. Once a week of real use shows no needed source is missing, and Desmos is
// added to script-src and frame-src when its key arrives, change the header name to enforce it.
// Next's own inline scripts need 'unsafe-inline' until nonces are wired in.
const csp = [
  "default-src 'self'",
  "script-src 'self' 'unsafe-inline'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "media-src 'self' blob:",
  "font-src 'self' data:",
  "connect-src 'self'",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
].join("; ");

// Basic security headers on every page; see docs/project/AUDIT_2026-10-31.md.
const securityHeaders = [
  { key: "Content-Security-Policy-Report-Only", value: csp },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), interest-cohort=()" },
];

export default {
  poweredByHeader: false,
  // The server image (deploy/web.Dockerfile) sets EXAMUTOR_STANDALONE=1 to get a small
  // self-contained server. Local dev, CI and the browser checks keep the normal `next start` build.
  ...(process.env.EXAMUTOR_STANDALONE === "1" ? { output: "standalone" } : {}),
  // `next dev` inside a GitHub codespace is reached through its forwarded *.app.github.dev address.
  allowedDevOrigins: ["*.app.github.dev"],
  async headers() {
    return [
      { source: "/:path*", headers: securityHeaders },
      // The service worker (docs/product/PWA.md) must always be fetched fresh, or a fix to it
      // could take a day to reach installed apps.
      { source: "/sw.js", headers: [{ key: "Cache-Control", value: "no-cache, max-age=0" }] },
    ];
  },
  // The Plans page became Packages (2026-11-05); old links still work.
  async redirects() {
    return [{ source: "/plans", destination: "/packages", permanent: false }];
  },
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${api}/api/v1/:path*` }];
  },
};
