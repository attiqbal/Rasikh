// The browser talks to the API through the web app's own address, so the session cookie is
// first-party. Set EXAMUTOR_API_URL where the API runs.
const api = process.env.EXAMUTOR_API_URL ?? "http://localhost:8000";

// Basic security headers on every page. A full Content-Security-Policy is still to do (it has to
// allow the Desmos calculator once its key arrives); see docs/project/AUDIT_2026-10-31.md.
const securityHeaders = [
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
