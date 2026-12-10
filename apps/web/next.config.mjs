import { initOpenNextCloudflareForDev } from "@opennextjs/cloudflare";

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
};

// Enables Cloudflare bindings during local Next.js development.
initOpenNextCloudflareForDev();

export default nextConfig;
