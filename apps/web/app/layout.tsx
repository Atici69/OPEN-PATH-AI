import type { Metadata } from "next";
import type { ReactNode } from "react";
import { cookies } from "next/headers";
import "./globals.css";

export const metadata: Metadata = {
  title: "OPEN PATH AI",
  description: "Erişilebilir yaşam ve hareketlilik platformu.",
};

export default async function RootLayout({ children }: { children: ReactNode }) {
  const cookieStore = await cookies();
  const locale = cookieStore.get("op_locale")?.value;
  const language = locale === "en" || locale === "ar" ? locale : "tr";
  const direction = language === "ar" ? "rtl" : "ltr";

  return (
    <html lang={language} dir={direction}>
      <body>{children}</body>
    </html>
  );
}
