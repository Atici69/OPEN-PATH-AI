import { cookies } from "next/headers";
import HomeContent, { type Locale } from "./home-content";

const API_BASE_URL = process.env.API_INTERNAL_BASE_URL ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function apiIsReachable(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/health`, { cache: "no-store" });
    return response.ok;
  } catch {
    return false;
  }
}

function isLocale(value: string | undefined): value is Locale {
  return value === "tr" || value === "en" || value === "ar";
}

export default async function HomePage() {
  const cookieStore = await cookies();
  const savedLocale = cookieStore.get("op_locale")?.value;
  const initialLocale: Locale = isLocale(savedLocale) ? savedLocale : "tr";
  const reachable = await apiIsReachable();

  return <HomeContent reachable={reachable} initialLocale={initialLocale} />;
}
