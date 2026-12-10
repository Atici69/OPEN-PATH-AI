const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function apiIsReachable(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/health`, { cache: "no-store" });
    return response.ok;
  } catch {
    return false;
  }
}

export default async function HomePage() {
  const reachable = await apiIsReachable();

  return (
    <main id="main">
      <p className="eyebrow">Aşama 1 · İskelet</p>
      <h1>OPEN PATH AI</h1>
      <p className="lead">
        Erişilebilir yaşam ve hareketlilik platformu. Herkesin hedefine engelsiz ulaşması için
        çalışır.
      </p>

      <section aria-labelledby="status-heading">
        <h2 id="status-heading">Sistem durumu</h2>
        <p>
          <span className={reachable ? "dot dot-ok" : "dot dot-down"} aria-hidden="true" />
          {reachable ? "API çalışıyor." : "API şu anda yanıt vermiyor."}
        </p>
      </section>

      <section aria-labelledby="next-heading">
        <h2 id="next-heading">Sıradaki adımlar</h2>
        <ul>
          <li>Kayıt ve giriş (OP-5)</li>
          <li>Erişilebilirlik profili (OP-7)</li>
          <li>Mekân ve kanıt kaydı (OP-9 – OP-12)</li>
          <li>Rota motoru (OP-14)</li>
        </ul>
      </section>

      <p className="note">
        Bu sayfa iskelet sürümüdür. Henüz rota, mekân ve ajan özellikleri yoktur.
      </p>
    </main>
  );
}
