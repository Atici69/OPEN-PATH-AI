import { cookies } from "next/headers";

import AgentConsole from "./agent-console";

type Locale = "tr" | "en" | "ar";

function isLocale(value: string | undefined): value is Locale {
  return value === "tr" || value === "en" || value === "ar";
}

export default async function AgentPage() {
  const cookieStore = await cookies();
  const savedLocale = cookieStore.get("op_locale")?.value;
  const initialLocale: Locale = isLocale(savedLocale) ? savedLocale : "tr";
  return <AgentConsole initialLocale={initialLocale} />;
}
