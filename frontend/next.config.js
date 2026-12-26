const origin = process.env.UNSTUCK_API_ORIGIN;

/** @type {import("next").NextConfig} */
module.exports = {
  async rewrites() {
    return origin ? [{ source: "/api/backend/:path*", destination: `${origin}/:path*` }] : [];
  },
};
