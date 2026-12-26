const origin = process.env.UNSTUCK_API_ORIGIN || "http://127.0.0.1:8000";

/** @type {import("next").NextConfig} */
module.exports = {
  async rewrites() {
    return origin ? [{ source: "/api/backend/:path*", destination: `${origin}/:path*` }] : [];
  },
};
