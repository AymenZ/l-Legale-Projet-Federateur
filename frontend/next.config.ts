import type { NextConfig } from "next";

// En ligne et dans Docker, le navigateur n'appelle que le frontend, qui relaie /api vers le backend (BACKEND_URL).
// Même adresse pour les deux : le cookie de session (SameSite=Strict) fonctionne même si le backend est ailleurs.
const backendUrl = process.env.BACKEND_URL?.replace(/\/$/, "");

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // Serveur autonome, seulement pour l'image Docker (incompatible avec `npm run start`).
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
  env: {
    NEXT_PUBLIC_API_URL: backendUrl ? "" : (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"),
  },
  experimental: { proxyTimeout: 150_000 }, // une analyse synchrone peut durer plus que les 30 s par défaut
  async rewrites() {
    return backendUrl ? [{ source: "/api/:path*", destination: `${backendUrl}/api/:path*` }] : [];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
