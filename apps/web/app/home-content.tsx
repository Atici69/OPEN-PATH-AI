"use client";

import { useState } from "react";

export type Locale = "tr" | "en" | "ar";

const messages = {
  tr: {
    language: "Dil / Language", eyebrow: "Erişilebilir yaşam ve hareketlilik", title: "OPEN PATH AI",
    lead: "Herkesin hedefe kendi ihtiyaçlarına uygun, güvenilir bilgiyle ulaşmasına yardımcı olur.",
    statusHeading: "Sistem durumu", apiOnline: "API çalışıyor.", apiOffline: "API şu anda yanıt vermiyor.",
    nextHeading: "Platformun çalışma alanları", profile: "Kişisel erişilebilirlik ihtiyaçları",
    places: "Mekânlar, girişler ve doğrulanmış erişim bilgileri", routes: "İhtiyaçlara göre rota önerileri",
    barriers: "Engel bildirimleri ve alternatifler",
    note: "Erişilebilirlik bilgisi doğrulanmadıysa bilinmiyor olarak gösterilir. Rota önerileri garanti değildir.",
    footer: "Access Without Barriers", skip: "Ana içeriğe geç", agent: "Yolculuk asistanını aç",
  },
  en: {
    language: "Language / Dil", eyebrow: "Accessible living and mobility", title: "OPEN PATH AI",
    lead: "Helps everyone reach their destination with reliable information suited to their access needs.",
    statusHeading: "System status", apiOnline: "The API is online.", apiOffline: "The API is not responding right now.",
    nextHeading: "Platform capabilities", profile: "Personal accessibility needs",
    places: "Places, entrances, and verified access information", routes: "Route suggestions based on individual needs",
    barriers: "Barrier reports and alternatives",
    note: "Unverified accessibility information is shown as unknown. Route suggestions are not guarantees.",
    footer: "Access Without Barriers", skip: "Skip to main content", agent: "Open journey assistant",
  },
  ar: {
    language: "اللغة / Language", eyebrow: "حياة وتنقّل يسهل الوصول إليهما", title: "OPEN PATH AI",
    lead: "يساعد الجميع على الوصول إلى وجهاتهم بمعلومات موثوقة تناسب احتياجاتهم.",
    statusHeading: "حالة النظام", apiOnline: "واجهة API تعمل.", apiOffline: "واجهة API لا تستجيب حالياً.",
    nextHeading: "إمكانات المنصة", profile: "احتياجات إمكانية الوصول الشخصية",
    places: "الأماكن والمداخل ومعلومات الوصول الموثّقة", routes: "اقتراحات مسارات وفق الاحتياجات الفردية",
    barriers: "بلاغات العوائق والبدائل",
    note: "تُعرض معلومات إمكانية الوصول غير المؤكدة على أنها غير معروفة. اقتراحات المسارات ليست ضماناً.",
    footer: "الوصول دون عوائق", skip: "انتقل إلى المحتوى الرئيسي", agent: "افتح مساعد الرحلة",
  },
} satisfies Record<Locale, Record<string, string>>;

const localeNames: Record<Locale, string> = { tr: "Türkçe", en: "English", ar: "العربية" };

export default function HomeContent({ reachable, initialLocale }: {
  reachable: boolean;
  initialLocale: Locale;
}) {
  const [locale, setLocale] = useState<Locale>(initialLocale);
  const t = messages[locale];

  function changeLocale(nextLocale: Locale) {
    setLocale(nextLocale);
    document.documentElement.lang = nextLocale;
    document.documentElement.dir = nextLocale === "ar" ? "rtl" : "ltr";
    document.cookie = `op_locale=${nextLocale}; Path=/; Max-Age=31536000; SameSite=Lax`;
  }

  return (
    <>
      <a className="skip-link" href="#main">{t.skip}</a>
      <header className="site-header">
        <p className="brand">OPEN PATH AI</p>
        <div className="language-control">
          <label htmlFor="language">{t.language}</label>
          <select id="language" name="language" value={locale}
            onChange={(event) => changeLocale(event.target.value as Locale)}>
            {(["tr", "en", "ar"] as const).map((code) => (
              <option key={code} value={code}>{localeNames[code]}</option>
            ))}
          </select>
        </div>
      </header>
      <main id="main" tabIndex={-1}>
        <p className="eyebrow">{t.eyebrow}</p>
        <h1>{t.title}</h1>
        <p className="lead">{t.lead}</p>\n        <a className="agent-link" href="/agent">{t.agent}</a>
        <section aria-labelledby="status-heading" className="panel">
          <h2 id="status-heading">{t.statusHeading}</h2>
          <p className="status" role="status" aria-live="polite" aria-atomic="true">
            <span className={reachable ? "dot dot-ok" : "dot dot-down"} aria-hidden="true" />
            {reachable ? t.apiOnline : t.apiOffline}
          </p>
        </section>
        <section aria-labelledby="capabilities-heading" className="panel">
          <h2 id="capabilities-heading">{t.nextHeading}</h2>
          <ul className="capabilities">
            <li>{t.profile}</li><li>{t.places}</li><li>{t.routes}</li><li>{t.barriers}</li>
          </ul>
        </section>
        <p className="note">{t.note}</p>
        <footer className="site-footer">{t.footer}</footer>
      </main>
    </>
  );
}
