import type { NextConfig } from "next";

const INTERNAL_API_BASE = (process.env.INTERNAL_API_BASE ||
  "http://127.0.0.1:8000"
).replace(/\/$/, "");

const nextConfig: NextConfig = {
  eslint: {
    // Skip ESLint blocking production builds; lint during CI/dev instead.
    ignoreDuringBuilds: true,
  },
  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "images.unsplash.com",
        port: "",
        pathname: "/**",
      },
      {
        protocol: "https",
        hostname: "**.ticketmaster.com",
        port: "",
        pathname: "/**",
      },
      {
        protocol: "https",
        hostname: "**.eventbrite.com",
        port: "",
        pathname: "/**",
      },
    ],
  },
  webpack: (config) => {
    // Add parent directory to module resolution for workspace dependencies
    config.resolve.modules = [
      ...(config.resolve.modules || []),
      require("path").resolve(__dirname, "../node_modules"),
    ];
    return config;
  },
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${INTERNAL_API_BASE}/:path*`,
      },
    ];
  },
};

export default nextConfig;
