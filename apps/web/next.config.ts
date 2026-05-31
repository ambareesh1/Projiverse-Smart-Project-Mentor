import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  transpilePackages: ["@projiverse/shared"],
  output: "standalone",
};

export default nextConfig;
