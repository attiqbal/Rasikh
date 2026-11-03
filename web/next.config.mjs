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
  // `next dev` inside a GitHub codespace is reached through its forwarded *.app.github.dev address.
  allowedDevOrigins: ["*.app.github.dev"],
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${api}/api/v1/:path*` }];
  },
};
