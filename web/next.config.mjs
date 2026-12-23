// The browser talks to the API through the web app's own address, so the session cookie is
// first-party. Set EXAMUTOR_API_URL where the API runs.
const api = process.env.EXAMUTOR_API_URL ?? "http://localhost:8000";

// Content-Security-Policy, enforced since 2026-12-03 (it was report-only, but with no report
// address nothing ever came back). Every page was checked in a browser with it switched on and
// nothing was refused: the site loads only its own scripts, styles, fonts, images and videos.
// Stripe Checkout and Google sign-in are full-page moves to their sites, which this policy does
// not limit. Next's own inline scripts need 'unsafe-inline' until nonces are wired in.
// Desmos is allowed only when its key is set at build time (it is read at build, like the key);
// if it is ever refused, the calculator falls back to the built-in one by itself.
const desmos = process.env.NEXT_PUBLIC_DESMOS_API_KEY ? " https://www.desmos.com https://*.desmos.com" : "";
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${desmos}`,
  `style-src 'self' 'unsafe-inline'${desmos}`,
  `img-src 'self' data: blob:${desmos}`,
  "media-src 'self' blob:",
  `font-src 'self' data:${desmos}`,
  `connect-src 'self'${desmos}`,
  "worker-src 'self' blob:",
  // Approved lesson simulations (D6): PhET and GeoGebra only, in sandboxed frames.
  "frame-src https://phet.colorado.edu https://www.geogebra.org",
  "object-src 'none'",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
].join("; ");

// Basic security headers on every page; see docs/project/AUDIT_2026-10-31.md.
const securityHeaders = [
  { key: "Content-Security-Policy", value: csp },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  // Our own pages use the camera (QR class sign-in) and the microphone (voice notes, reading aloud).
  { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=(), interest-cohort=()" },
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
    return [{ source: "/plans", destination: "/packages", permanent: true }];
  },
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${api}/api/v1/:path*` }];
  },
};
