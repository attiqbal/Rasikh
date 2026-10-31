// The browser talks to the API through the web app's own address, so the session cookie is
// first-party. Set EXAMUTOR_API_URL where the API runs.
const api = process.env.EXAMUTOR_API_URL ?? "http://localhost:8000";

export default {
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${api}/api/v1/:path*` }];
  },
};
