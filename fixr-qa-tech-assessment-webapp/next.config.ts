import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Pin the workspace root so Turbopack doesn't infer it from a parent
  // lockfile (e.g. /Users/gam/FIXR/yarn.lock).
  turbopack: { root: __dirname },
};

export default nextConfig;
