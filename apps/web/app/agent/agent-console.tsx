"use client";

import { useEffect, useState, type FormEvent } from "react";

type Locale = "tr" | "en" | "ar";
type Goal = "find_places" | "plan_route" | "report_barrier" | "contact_provider";
type BarrierType =
  | "stairs"
  | "broken_elevator"
  | "broken_ramp"
  | "closed_entrance"
  | "construction"
  | "temporary_closure"
  | "other";

type AgentAction = {
  tool: string;
  status: string;
  summary: string;
  requires_user_consent: boolean;
  requires_human_approval: boolean;
};

type AgentPlan = {
  plan_id: string;
  goal: Goal;
  actions: AgentAction[];
  safety_notice: string;
};

type AgentRun = {
  id: string;
  goal: Goal;
  status: string;
  created_at: string;
  executed_at: string | null;
  result: Record<string, unknown> | null;
};

type AgentIntentResponse = {
  model_backed: boolean;
  intent: {
    goal: Goal | null;
    query?: string | null;
    origin_text?: string | null;
    destination_text?: string | null;
    place_reference?: string | null;
    barrier_type?: BarrierType | null;
    description?: string | null;
    provider_reference?: string | null;
  };
  needs_clarification: boolean;
  clarification_question: string | null;
};

const copy = {
  tr: {
    title: "Yolculuk asistanı",
    intro: "İhtiyacınızı anlatın veya görevi seçin. Planı inceleyip onaylamadan hiçbir yazma işlemi yapılmaz.",
    login: "Giriş", register: "Hesap oluştur", createAccount: "Hesap oluştur", switchToRegister: "Yeni hesabınız yok mu? Kayıt olun", switchToLogin: "Zaten hesabınız var mı? Giriş yapın",
    email: "E-posta",
    password: "Parola",
    signIn: "Giriş yap",
    signOut: "Çıkış yap",
    language: "Dil",
    modelHeading: "Doğal dille anlatın (isteğe bağlı)",
    modelMessage: "Nasıl yardımcı olmamızı istersiniz?",
    modelConsent: "Bu mesajın, niyetimi anlamak için harici yapay zekâ sağlayıcısına gönderilmesini kabul ediyorum.",
    interpret: "Talebimi yorumla",
    taskHeading: "Görev oluştur",
    goal: "Görev türü",
    findPlaces: "Mekân ara",
    planRoute: "Rota planla",
    reportBarrier: "Engel bildir",
    contactProvider: "Hizmet sağlayıcıyla iletişim",
    query: "Mekân araması",
    originLat: "Başlangıç enlemi",
    originLon: "Başlangıç boylamı",
    destLat: "Hedef enlemi",
    destLon: "Hedef boylamı",
    profile: "Erişilebilirlik profili ID (isteğe bağlı)",
    placeId: "Mekân ID (koordinat yerine)",
    latitude: "Engel enlemi",
    longitude: "Engel boylamı",
    barrierType: "Engel türü",
    description: "Açıklama",
    provider: "Hizmet sağlayıcı referansı",
    createPlan: "Plan oluştur",
    planHeading: "Planı incele",
    executeConsent: "Bu planı yürütmeyi ve gerekli kayıt işlemini yapmayı açıkça onaylıyorum.",
    execute: "Onayla ve yürüt",
    result: "İşlem sonucu",
    history: "Son işlemlerim",
    noHistory: "Henüz işlem yok.",
    loading: "Yükleniyor…",
    logout: "Oturum kapatılıyor…",
    loginHint: "Erişilebilirlik asistanını kullanmak için hesabınızla giriş yapın.",
    modelHint: "Harici model yapılandırılmamışsa doğal dil yorumu kullanılamaz. Yapılandırılmış görev formu çalışmaya devam eder.",
    routeHint: "Başlangıç ve hedef koordinatlarını haritada doğrulayarak girin. Rota önerisi erişilebilirlik garantisi değildir.",
    barrierHint: "Mekân ID'si veya enlem-boylam girin. Bildirim doğrulama gerektirir.",
    noExecution: "Plan oluşturmak tek başına işlem yapmaz.",
    error: "İşlem tamamlanamadı.", signedIn: "Oturum açık", clarification: "Netleştirme gerekli", interpreted: "Yorumlanan talep", draftNote: "Bu yorum yalnızca taslaktır. Aşağıdaki görev alanlarını kontrol edip düzeltin.",
  },
  en: {
    title: "Journey assistant",
    intro: "Describe your need or choose a task. No write action occurs before you review and approve the plan.",
    login: "Sign in", register: "Create an account", createAccount: "Create account", switchToRegister: "New here? Create an account", switchToLogin: "Already registered? Sign in",
    email: "Email",
    password: "Password",
    signIn: "Sign in",
    signOut: "Sign out",
    language: "Language",
    modelHeading: "Describe in natural language (optional)",
    modelMessage: "How can we help?",
    modelConsent: "I agree to send this message to an external AI provider to interpret my intent.",
    interpret: "Interpret request",
    taskHeading: "Create a task",
    goal: "Task type",
    findPlaces: "Find places",
    planRoute: "Plan a route",
    reportBarrier: "Report a barrier",
    contactProvider: "Contact a service provider",
    query: "Place search",
    originLat: "Origin latitude",
    originLon: "Origin longitude",
    destLat: "Destination latitude",
    destLon: "Destination longitude",
    profile: "Accessibility profile ID (optional)",
    placeId: "Place ID (instead of coordinates)",
    latitude: "Barrier latitude",
    longitude: "Barrier longitude",
    barrierType: "Barrier type",
    description: "Description",
    provider: "Provider reference",
    createPlan: "Create plan",
    planHeading: "Review plan",
    executeConsent: "I explicitly approve executing this plan and making the required record.",
    execute: "Approve and execute",
    result: "Execution result",
    history: "Recent activity",
    noHistory: "No activity yet.",
    loading: "Loading…",
    logout: "Signing out…",
    loginHint: "Sign in to use the accessibility assistant.",
    modelHint: "Natural-language interpretation is unavailable until an external model is configured. Structured tasks remain available.",
    routeHint: "Enter origin and destination coordinates verified on the map. A route suggestion is not an accessibility guarantee.",
    barrierHint: "Enter a place ID or latitude/longitude. Reports require verification.",
    noExecution: "Creating a plan does not execute an action.",
    error: "The operation could not be completed.", signedIn: "Signed in", clarification: "Clarification needed", interpreted: "Interpreted request", draftNote: "This is a draft only. Review and correct the task fields below.",
  },
  ar: {
    title: "مساعد الرحلة",
    intro: "صف احتياجك أو اختر مهمة. لا يتم تنفيذ أي إجراء يغيّر البيانات قبل مراجعة الخطة والموافقة عليها.",
    login: "تسجيل الدخول", register: "إنشاء حساب", createAccount: "إنشاء حساب", switchToRegister: "ليس لديك حساب؟ أنشئ حساباً", switchToLogin: "لديك حساب بالفعل؟ سجّل الدخول",
    email: "البريد الإلكتروني",
    password: "كلمة المرور",
    signIn: "دخول",
    signOut: "تسجيل الخروج",
    language: "اللغة",
    modelHeading: "صف طلبك بلغة طبيعية (اختياري)",
    modelMessage: "كيف يمكننا مساعدتك؟",
    modelConsent: "أوافق على إرسال هذه الرسالة إلى مزود ذكاء اصطناعي خارجي لفهم قصدي.",
    interpret: "فسّر الطلب",
    taskHeading: "إنشاء مهمة",
    goal: "نوع المهمة",
    findPlaces: "البحث عن أماكن",
    planRoute: "تخطيط مسار",
    reportBarrier: "الإبلاغ عن عائق",
    contactProvider: "التواصل مع مزود خدمة",
    query: "بحث عن مكان",
    originLat: "خط عرض البداية",
    originLon: "خط طول البداية",
    destLat: "خط عرض الوجهة",
    destLon: "خط طول الوجهة",
    profile: "معرّف ملف إمكانية الوصول (اختياري)",
    placeId: "معرّف المكان بدلاً من الإحداثيات",
    latitude: "خط عرض العائق",
    longitude: "خط طول العائق",
    barrierType: "نوع العائق",
    description: "الوصف",
    provider: "مرجع مزود الخدمة",
    createPlan: "إنشاء خطة",
    planHeading: "مراجعة الخطة",
    executeConsent: "أوافق صراحةً على تنفيذ الخطة وإنشاء السجل المطلوب.",
    execute: "الموافقة والتنفيذ",
    result: "نتيجة التنفيذ",
    history: "النشاط الأخير",
    noHistory: "لا يوجد نشاط بعد.",
    loading: "جارٍ التحميل…",
    logout: "جارٍ تسجيل الخروج…",
    loginHint: "سجّل الدخول لاستخدام مساعد إمكانية الوصول.",
    modelHint: "لن يتوفر تفسير اللغة الطبيعية حتى يتم إعداد مزود نموذج خارجي. تبقى المهام المنظمة متاحة.",
    routeHint: "أدخل إحداثيات البداية والوجهة بعد التحقق منها على الخريطة. اقتراح المسار ليس ضماناً لإمكانية الوصول.",
    barrierHint: "أدخل معرّف المكان أو خط العرض والطول. تتطلب البلاغات التحقق.",
    noExecution: "إنشاء الخطة لا ينفذ أي إجراء.",
    error: "تعذر إكمال العملية.", signedIn: "تم تسجيل الدخول", clarification: "يلزم التوضيح", interpreted: "الطلب الذي تم تفسيره", draftNote: "هذه مسودة فقط. راجع حقول المهمة أدناه وصححها.",
  },
} satisfies Record<Locale, Record<string, string>>;

const barrierTypes: BarrierType[] = [
  "stairs",
  "broken_elevator",
  "broken_ramp",
  "closed_entrance",
  "construction",
  "temporary_closure",
  "other",
];

async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const response = await fetch(`/api/backend/${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init.headers,
    },
    cache: "no-store",
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail =
      typeof data.detail === "string" ? data.detail : `HTTP ${response.status}`;
    throw new Error(detail);
  }
  return data as T;
}

export default function AgentConsole({ initialLocale }: { initialLocale: Locale }) {
  const [locale, setLocale] = useState<Locale>(initialLocale);
  const t = copy[locale];
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authenticated, setAuthenticated] = useState(false);
  const [registering, setRegistering] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [goal, setGoal] = useState<Goal>("find_places");
  const [query, setQuery] = useState("");
  const [originLat, setOriginLat] = useState("");
  const [originLon, setOriginLon] = useState("");
  const [destLat, setDestLat] = useState("");
  const [destLon, setDestLon] = useState("");
  const [profileId, setProfileId] = useState("");
  const [placeId, setPlaceId] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [barrierType, setBarrierType] = useState<BarrierType>("stairs");
  const [description, setDescription] = useState("");
  const [providerReference, setProviderReference] = useState("");
  const [modelMessage, setModelMessage] = useState("");
  const [modelConsent, setModelConsent] = useState(false);
  const [interpretation, setInterpretation] = useState<AgentIntentResponse | null>(null);
  const [plan, setPlan] = useState<AgentPlan | null>(null);
  const [executeConsent, setExecuteConsent] = useState(false);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [runs, setRuns] = useState<AgentRun[]>([]);

  async function loadRuns() {
    const data = await apiRequest<AgentRun[]>("agent/runs");
    setRuns(data);
  }

  useEffect(() => {
    let active = true;
    apiRequest<AgentRun[]>("agent/runs")
      .then((data) => {
        if (active) {
          setRuns(data);
          setAuthenticated(true);
        }
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, []);

  function changeLocale(next: Locale) {
    setLocale(next);
    document.documentElement.lang = next;
    document.documentElement.dir = next === "ar" ? "rtl" : "ltr";
    document.cookie = `op_locale=${next}; Path=/; Max-Age=31536000; SameSite=Lax`;
  }

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (registering) {
        await apiRequest("auth/register", {
          method: "POST",
          body: JSON.stringify({ email, password }),
        });
      }
      await apiRequest<{ authenticated: boolean }>("auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setAuthenticated(true);
      setPassword("");
      await loadRuns();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t.error);
    } finally {
      setBusy(false);
    }
  }

  async function signOut() {
    setBusy(true);
    try {
      await apiRequest("auth/logout", { method: "POST", body: "{}" });
    } catch {
      // Proxy logout clears its HttpOnly cookies even if the API is unavailable.
    }
    setAuthenticated(false);
    setPlan(null);
    setResult(null);
    setRuns([]);
    setBusy(false);
  }

  async function interpret() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const data = await apiRequest<AgentIntentResponse>("agent/interpret", {
        method: "POST",
        body: JSON.stringify({
          message: modelMessage,
          locale,
          model_consent_granted: modelConsent,
        }),
      });
      setInterpretation(data);
      if (data.intent.goal) setGoal(data.intent.goal);
      if (data.intent.query) setQuery(data.intent.query);
      if (data.intent.barrier_type) setBarrierType(data.intent.barrier_type);
      if (data.intent.description) setDescription(data.intent.description);
      if (data.intent.provider_reference) setProviderReference(data.intent.provider_reference);
      setNotice(data.clarification_question ?? "");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t.error);
    } finally {
      setBusy(false);
    }
  }

  function buildPlanPayload(): Record<string, unknown> {
    if (goal === "find_places") {
      return { goal, query, locale };
    }
    if (goal === "plan_route") {
      return {
        goal,
        origin: { latitude: Number(originLat), longitude: Number(originLon) },
        destination: { latitude: Number(destLat), longitude: Number(destLon) },
        ...(profileId ? { profile_id: profileId } : {}),
        locale,
      };
    }
    if (goal === "report_barrier") {
      return {
        goal,
        ...(placeId ? { place_id: placeId } : {}),
        ...(!placeId ? { latitude: Number(latitude), longitude: Number(longitude) } : {}),
        barrier_type: barrierType,
        description: description || null,
        locale,
      };
    }
    return { goal, provider_reference: providerReference, locale };
  }

  async function createPlan(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    setPlan(null);
    setExecuteConsent(false);
    try {
      const data = await apiRequest<AgentPlan>("agent/plan", {
        method: "POST",
        body: JSON.stringify(buildPlanPayload()),
      });
      setPlan(data);
      await loadRuns();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t.error);
    } finally {
      setBusy(false);
    }
  }

  async function executePlan() {
    if (!plan) return;
    setBusy(true);
    setError("");
    try {
      const data = await apiRequest<{
        status: string;
        execution_performed: boolean;
        result: Record<string, unknown>;
      }>(`agent/runs/${plan.plan_id}/execute`, {
        method: "POST",
        body: JSON.stringify({ consent_granted: executeConsent }),
      });
      setResult(data.result);
      setPlan(null);
      await loadRuns();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t.error);
    } finally {
      setBusy(false);
    }
  }

  const action = plan?.actions[0];
  const needsExecutionConsent = action?.requires_user_consent ?? false;

  return (
    <>
      <a className="skip-link" href="#agent-main">
        {locale === "tr" ? "Ana içeriğe geç" : locale === "en" ? "Skip to main content" : "انتقل إلى المحتوى الرئيسي"}
      </a>
      <header className="site-header">
        <a className="brand agent-brand" href="/">OPEN PATH AI</a>
        <div className="language-control">
          <label htmlFor="agent-language">{t.language}</label>
          <select
            id="agent-language"
            value={locale}
            onChange={(event) => changeLocale(event.target.value as Locale)}
          >
            <option value="tr">Türkçe</option>
            <option value="en">English</option>
            <option value="ar">العربية</option>
          </select>
        </div>
      </header>
      <main id="agent-main" className="agent-main" tabIndex={-1}>
        <p className="eyebrow">OPEN PATH AI</p>
        <h1>{t.title}</h1>
        <p className="lead">{t.intro}</p>

        {!authenticated ? (
          <section className="panel" aria-labelledby="login-heading">
            <h2 id="login-heading">{registering ? t.register : t.login}</h2>
            <p>{t.loginHint}</p>
            <form className="agent-form" onSubmit={signIn}>
              <label>
                {t.email}
                <input
                  type="email"
                  autoComplete="username"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                />
              </label>
              <label>
                {t.password}
                <input
                  type="password"
                  autoComplete="current-password"
                  required
                  minLength={registering ? 10 : 1}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </label>
              <button type="submit" disabled={busy}>{busy ? t.loading : registering ? t.createAccount : t.signIn}</button>
              <button type="button" className="button-secondary" onClick={() => setRegistering((value) => !value)} disabled={busy}>
                {registering ? t.switchToLogin : t.switchToRegister}
              </button>
            </form>
          </section>
        ) : (
          <>
            <div className="agent-toolbar">
              <span role="status">{t.signedIn}</span>
              <button type="button" className="button-secondary" onClick={signOut} disabled={busy}>
                {t.signOut}
              </button>
            </div>

            <section className="panel" aria-labelledby="model-heading">
              <h2 id="model-heading">{t.modelHeading}</h2>
              <p className="agent-hint">{t.modelHint}</p>
              <label>
                {t.modelMessage}
                <textarea
                  rows={3}
                  maxLength={2000}
                  value={modelMessage}
                  onChange={(event) => setModelMessage(event.target.value)}
                />
              </label>
              <label className="agent-check">
                <input
                  type="checkbox"
                  checked={modelConsent}
                  onChange={(event) => setModelConsent(event.target.checked)}
                />
                <span>{t.modelConsent}</span>
              </label>
              <button
                type="button"
                onClick={interpret}
                disabled={busy || modelMessage.trim().length < 2 || !modelConsent}
              >
                {busy ? t.loading : t.interpret}
              </button>
              {interpretation && (
                <div className="agent-result" aria-live="polite">
                  <strong>{interpretation.needs_clarification ? t.clarification : t.interpreted}</strong>
                  <pre>{JSON.stringify(interpretation.intent, null, 2)}</pre>
                  {interpretation.clarification_question && <p>{interpretation.clarification_question}</p>}
                  <p className="agent-hint">{t.draftNote}</p>
                </div>
              )}
            </section>

            <section className="panel" aria-labelledby="task-heading">
              <h2 id="task-heading">{t.taskHeading}</h2>
              <form className="agent-form" onSubmit={createPlan}>
                <label>
                  {t.goal}
                  <select value={goal} onChange={(event) => setGoal(event.target.value as Goal)}>
                    <option value="find_places">{t.findPlaces}</option>
                    <option value="plan_route">{t.planRoute}</option>
                    <option value="report_barrier">{t.reportBarrier}</option>
                    <option value="contact_provider">{t.contactProvider}</option>
                  </select>
                </label>

                {goal === "find_places" && (
                  <label>
                    {t.query}
                    <input required minLength={2} value={query} onChange={(event) => setQuery(event.target.value)} />
                  </label>
                )}

                {goal === "plan_route" && (
                  <>
                    <div className="agent-grid">
                      <label>{t.originLat}<input type="number" step="any" required value={originLat} onChange={(event) => setOriginLat(event.target.value)} /></label>
                      <label>{t.originLon}<input type="number" step="any" required value={originLon} onChange={(event) => setOriginLon(event.target.value)} /></label>
                      <label>{t.destLat}<input type="number" step="any" required value={destLat} onChange={(event) => setDestLat(event.target.value)} /></label>
                      <label>{t.destLon}<input type="number" step="any" required value={destLon} onChange={(event) => setDestLon(event.target.value)} /></label>
                    </div>
                    <label>{t.profile}<input value={profileId} onChange={(event) => setProfileId(event.target.value)} /></label>
                    <p className="agent-hint">{t.routeHint}</p>
                  </>
                )}

                {goal === "report_barrier" && (
                  <>
                    <label>{t.placeId}<input value={placeId} onChange={(event) => setPlaceId(event.target.value)} /></label>
                    {!placeId && (
                      <div className="agent-grid">
                        <label>{t.latitude}<input type="number" step="any" required value={latitude} onChange={(event) => setLatitude(event.target.value)} /></label>
                        <label>{t.longitude}<input type="number" step="any" required value={longitude} onChange={(event) => setLongitude(event.target.value)} /></label>
                      </div>
                    )}
                    <label>
                      {t.barrierType}
                      <select value={barrierType} onChange={(event) => setBarrierType(event.target.value as BarrierType)}>
                        {barrierTypes.map((item) => <option key={item} value={item}>{item}</option>)}
                      </select>
                    </label>
                    <label>{t.description}<textarea rows={2} maxLength={1000} value={description} onChange={(event) => setDescription(event.target.value)} /></label>
                    <p className="agent-hint">{t.barrierHint}</p>
                  </>
                )}

                {goal === "contact_provider" && (
                  <label>{t.provider}<input required value={providerReference} onChange={(event) => setProviderReference(event.target.value)} /></label>
                )}

                <button type="submit" disabled={busy}>{busy ? t.loading : t.createPlan}</button>
              </form>
            </section>

            {plan && action && (
              <section className="panel" aria-labelledby="plan-heading">
                <h2 id="plan-heading">{t.planHeading}</h2>
                <p><strong>{action.tool}</strong> · {action.status}</p>
                <p>{action.summary}</p>
                <p className="agent-hint">{plan.safety_notice}</p>
                {action.requires_user_consent && (
                  <label className="agent-check">
                    <input
                      type="checkbox"
                      checked={executeConsent}
                      onChange={(event) => setExecuteConsent(event.target.checked)}
                    />
                    <span>{t.executeConsent}</span>
                  </label>
                )}
                <p className="agent-hint">{t.noExecution}</p>
                <button
                  type="button"
                  onClick={executePlan}
                  disabled={busy || (needsExecutionConsent && !executeConsent) || action.status === "unavailable"}
                >
                  {busy ? t.loading : t.execute}
                </button>
              </section>
            )}

            {result && (
              <section className="panel" aria-labelledby="result-heading" aria-live="polite">
                <h2 id="result-heading">{t.result}</h2>
                <pre className="agent-result">{JSON.stringify(result, null, 2)}</pre>
              </section>
            )}

            <section className="panel" aria-labelledby="history-heading">
              <h2 id="history-heading">{t.history}</h2>
              {runs.length === 0 ? (
                <p>{t.noHistory}</p>
              ) : (
                <ul className="agent-history">
                  {runs.map((run) => (
                    <li key={run.id}>
                      <strong>{run.goal}</strong>
                      <span>{run.status}</span>
                      <time dateTime={run.created_at}>{new Date(run.created_at).toLocaleString(locale)}</time>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </>
        )}

        {error && <p className="agent-error" role="alert">{error}</p>}
        {notice && <p className="agent-notice" role="status">{notice}</p>}
        <footer className="site-footer"><a href="/">OPEN PATH AI</a> · Access Without Barriers</footer>
      </main>
    </>
  );
}
