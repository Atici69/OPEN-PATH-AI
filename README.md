# OPEN PATH AI

Erişilebilir yaşam ve hareketlilik platformu.
Access Without Barriers.

## Güncel durum

Aşama 1 (hesap, kimlik doğrulama ve erişilebilirlik profili), Aşama 2 (mekân ve erişilebilirlik kayıtları), Aşama 3 (harita alanı ve demo rota üretimi) ve Aşama 4 (engel bildirimi ve alternatif rota) kodları `main` dalındadır.

| Bilet / Aşama | Kapsam | Durum ve sınır |
|---|---|---|
| OP-1–OP-4 | Monorepo, compose, migration, CI ve sır taraması | Kod mevcut; Compose/PostgreSQL canlı ortam doğrulaması ayrıca gerekir |
| OP-5–OP-8 | Kayıt, oturum, rol, profil, veri dışa aktarma/silme | Kod mevcut; e-posta gönderimi DEMO |
| Aşama 2 | Mekân, giriş, erişim özellikleri, kanıt ve durum geçmişi | API mevcut; kanıt doğrulaması rol/kurum yetkisiyle sınırlandırılır |
| Aşama 3 | Harita kutusu, rota kayıtları, geri bildirim | Demo motoru ve isteğe bağlı Valhalla yaya rota entegrasyonu main'de; gerçek Valhalla sunucusu için VALHALLA_BASE_URL gerekir. Erişilebilirlik garantisi vermez |
| Aşama 4 | Engel bildirimi, engel çözümü, rota seçenekleri ve yeniden planlama | API ve testler mevcut; gerçek yol ağı/gerçek zamanlı bildirim yok, rota DEMO |
| Aşama 5 | Güvenlik tabanı | Redis tabanlı hız sınırı, refresh-token tekrar kullanım koruması, access-token iptali ve temel üretim kontrolleri main'de; yedekleme ve operasyonel KVKK işleri açık |
| Aşama 6–7 | Erişilebilir web temeli ve TR/EN/AR | Ana sayfada dil seçimi, RTL ve temel klavye erişimi var; tüm ürün akışları çevrilmiş veya WCAG 2.2 AA onaylı değil |
| Bütünleşik denetim | Kurum izolasyonu, kanıt gizliliği, rota güvenliği | PR #9 main'de; CI başarılı |

## Önemli ürün sınırları

- Rota motoru şu anda gerçek yol ağı üzerinde güzergâh hesaplamaz. Haversine mesafesi ve kayıtlı mekânlar üzerinden demo adımları üretir.
- `no_stairs`, `ramp`, `elevator`, `accessible_toilet` ve `hearing_support` ihtiyaçları yalnızca herkese açık bir girişte ilgili özellik `accessible` olarak kayıtlıysa uygulanır.
- Henüz rota motorunda uygulanmayan ihtiyaç kodları sessizce yok sayılmaz; API bunları `422` ile reddeder.
- Erişilebilirlik verisi bilinmiyorsa sistem bunu doğrulanmış erişilebilirlik gibi sunmamalıdır.
- Aşama 4'te girişe bağlı engeller ilişkili mekânı alternatif rota adaylarından çıkarır; public engel yanıtları bildiren/çözen kullanıcı kimliklerini içermez.
- E-posta doğrulama ve parola sıfırlama için gerçek e-posta sağlayıcısı henüz bağlanmadı.
- Ajan planlama, araç yürütme ve açık rızalı model niyet adaptörü PR #16–#18 ile main'de. PR #19 üzerinde TR/EN/AR ajan web alanı, hesap girişi/kaydı ve HttpOnly token çerezli same-origin API proxy'si geliştiriliyor.
- Valhalla yapılandırılırsa gerçek yaya yol ağı güzergâhı alınabilir; boş bırakılırsa demo motoru çalışır. Valhalla yaya rotası basamaksız erişim, kaldırım veya asansör garantisi vermez; bu tür ihtiyaçlar doğrulanmadan rota sunulmaz.
- Seçili hassas uçlarda Redis tabanlı dağıtık IP hız sınırı var; geliştirmede Redis yoksa bellek içi geri dönüş kullanılır, staging/üretimde Redis erişilemezse istek 503 ile durdurulur. Reverse proxy arkasında güvenilir istemci IP yapılandırması dağıtım öncesi yapılmalıdır. Access-token iptali ve oturumla ilişkili JWT iptal kontrolü main'de; otomatik yedekleme henüz yok; refresh-token atomik rotasyon/yeniden kullanım tespiti main'de.
- Kurum oluşturma ve mevcut kullanıcılarla personel üyeliği yönetimi main'de. E-posta daveti/kurum davet akışı, dosya yükleme güvenliği ve mobil/çevrimdışı istemci henüz yok.
- `/agent` çalışma alanı PR #19 ile geliştiriliyor; oturum belirteçleri tarayıcıda localStorage yerine HttpOnly çerezlerde tutulur. Erişim ve yenileme belirteçleri aynı-origin sunucu proxy'si üzerinden yönetilir.
- Harici model kullanımı için `AGENT_MODEL_BASE_URL`, `AGENT_MODEL_API_KEY` ve `AGENT_MODEL_NAME` birlikte tanımlanmalıdır. Model isteği öncesi kullanıcı onayı zorunludur; model yalnızca niyet taslağı üretir ve araçları doğrudan çağıramaz.
- Platform resmî erişilebilirlik sertifikası vermez. Gerçek rota sağlayıcısı ve sahadaki doğrulama olmadan güvenli/erişilebilir güzergâh garantisi verilmez.

## Belgeler

| Belge | İçerik |
|---|---|
| [Özet ve kararlar](docs/00-ozet-ve-kararlar.md) | Kısa özet, açık kararlar |
| [Rapor 1 — Mevcut durum](docs/rapor-1-mevcut-durum.md) | Depo denetimi |
| [Rapor 2 — Hedef mimari](docs/rapor-2-hedef-mimari.md) | Mimari ve veritabanı |
| [Rapor 3 — GAP analizi](docs/rapor-3-gap-analizi.md) | Özellik listesi ve büyüklük |
| [Rapor 4 — İlk uygulama planı](docs/rapor-4-ilk-uygulama-plani.md) | Biletler ve sprintler |
| [Rapor 5 — Risk ve güvenlik](docs/rapor-5-risk-ve-guvenlik.md) | Risk kaydı |
| [Bütünleşik teknik denetim](docs/denetim-2026-12-10.md) | Bulunan hatalar, düzeltilenler ve açık işler |
| [Kamu tanıtım ve pilot işbirliği dosyası](docs/kamu/OPEN_PATH_AI_KAMU_TANITIM_VE_PILOT_PROJESI.md) | Kamu kurumlarına sunulacak proje ve pilot önerisi |
| [Aşama 1 teslim raporu](docs/asama-1-teslim-raporu.md) | Hesap ve profil |
| [Aşama 2 teslim raporu](docs/asama-2-teslim-raporu.md) | Mekân ve erişilebilirlik verisi |
| [Aşama 3 planı](docs/asama-3-harita-rota-plani.md) | Harita ve rota kapsamı |
| [Aşama 3 teslim raporu](docs/asama-3-teslim-raporu.md) | Demo rota altyapısı ve sınırlar |
| [Aşama 4 teslim raporu](docs/asama-4-teslim-raporu.md) | Engel bildirimi ve alternatif rota |

## Yapı

```
apps/web                 Next.js arayüzü ve /agent çalışma alanı
services/api             FastAPI backend
  app/core               ayar, veritabanı, sağlık
  app/modules/auth        kayıt, giriş, belirteç, hesap
  app/modules/profiles    erişilebilirlik profili
  app/modules/me          hesap, oturumlar, dışa aktarma
  app/modules/admin       yönetici uçları
  app/modules/organizations kurum ve personel üyelik yönetimi
  app/modules/agent       izin listeli ajan planlama, yürütme ve model niyet adaptörü
  app/modules/places      mekân, giriş, kanıt ve erişim özellikleri
  app/modules/routes      harita kutusu ve demo rota
  app/modules/barriers    engel bildirimleri ve çözümü
  alembic                 migration
docs                     raporlar
```

## Çalıştırma

```bash
cp .env.example .env
docker compose up --build
```

Docker olmadan:

```bash
cd services/api
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

İlk yönetici:

```bash
python -m app.cli promote-admin kisi@example.com
```

## API

| Uç | Amaç | Giriş |
|---|---|---|
| `POST /v1/auth/register` | Kayıt | Yok |
| `POST /v1/auth/login` | Giriş | Yok |
| `POST /v1/auth/refresh` | Belirteç yenileme | Yok |
| `POST /v1/auth/logout` | Çıkış | Yok |
| `POST /v1/auth/email/request` | Doğrulama belirteci üret | Gerekli |
| `POST /v1/auth/email/confirm` | E-postayı doğrula | Yok |
| `POST /v1/auth/password/forgot` | Sıfırlama belirteci üret | Yok |
| `POST /v1/auth/password/reset` | Parolayı değiştir | Yok |
| `GET/PUT /v1/me/profile` | Erişilebilirlik profili | Gerekli |
| `GET/PUT /v1/me/preferences` | Dil ve görünüm | Gerekli |
| `GET /v1/access-needs` | İhtiyaç kodları | Yok |
| `GET /v1/me` | Hesap bilgisi | Gerekli |
| `GET /v1/me/sessions` | Açık oturumlar | Gerekli |
| `DELETE /v1/me/sessions/{id}` | Oturumu kapat | Gerekli |
| `DELETE /v1/me` | Hesabı sil | Gerekli |
| `GET /v1/me/export` | Verileri indir | Gerekli |
| `GET /v1/admin/users` | Kullanıcı listesi | platform_admin |
| `PATCH /v1/admin/users/{id}/role` | Rol değiştir | platform_admin |
| `GET/POST /v1/admin/organizations` | Kurumları listele / kurum oluştur ve ilk yöneticiyi ata | platform_admin |
| `GET /v1/organizations/me` | Kendi kurumunu görüntüle | org_admin, org_staff |
| `GET /v1/organizations/me/members` | Kurum üyelerini listele | Kurum üyesi |
| `POST/DELETE /v1/organizations/me/members` | Personel ekle / çıkar | org_admin |
| `GET /v1/agent/tools` | Ajan araç izin listesini görüntüle | Gerekli |
| `POST /v1/agent/interpret` | Açık onayla doğal dil talebini yapılandırılmış niyete dönüştür | Gerekli |
| `POST /v1/agent/plan` | Kalıcı ajan planı oluştur | Gerekli |
| `GET /v1/agent/runs` | Kendi ajan yürütme geçmişini listele | Gerekli |
| `POST /v1/agent/runs/{id}/execute` | Açık rıza ile izinli aracı yürüt | Gerekli |
| `POST /v1/agent/plan` | Kalıcı ajan planı oluştur | Gerekli |
| `GET /v1/agent/runs` | Kendi ajan planı/yürütme geçmişini listele | Gerekli |
| `POST /v1/agent/runs/{id}/execute` | Açık rıza ile izinli aracı yürüt | Gerekli |
| `GET /v1/places` ve `GET /v1/places/{id}` | Mekânları listele / görüntüle | Yok |
| `GET /v1/map/places` | Koordinat kutusunda mekânlar | Yok |
| `POST /v1/routes` | Demo rota üret | Gerekli |
| `GET /v1/routes` ve `GET /v1/routes/{id}` | Kişisel rota geçmişi | Gerekli |
| `POST /v1/routes/{id}/feedback` | Rota geri bildirimi | Gerekli |
| `POST/GET /v1/barriers` | Engel bildir / listele | Oluşturma için gerekli |
| `GET /v1/barriers/{id}` | Engel ayrıntısı | Yok |
| `PATCH /v1/barriers/{id}/resolve` | Engeli çöz / reddet | Kurum kapsamı veya şehir/platform yöneticisi |
| `POST /v1/routes/{id}/options` | Rota seçenekleri | Gerekli |
| `POST /v1/routes/{id}/replan` | Engel sonrası demo yeniden planlama | Gerekli |

Parolalar Argon2id ile saklanır. Erişim belirteci 15 dakika, yenileme 30 gün.
5 hatalı girişte hesap 15 dakika kilitlenir. Parola sıfırlama tüm oturumları kapatır.

### DEMO: e-posta gönderimi

Gerçek e-posta gönderimi yok. Doğrulama ve sıfırlama belirteci geliştirme ortamında
`debug_token` alanında döner. Üretimde bu alan boş gelir ve `delivery` değeri
`not_configured` olur.

## Test ve kalite

API testleri SQLite üzerinde çalışır. PostgreSQL/PostGIS ile migration, veri tipi,
foreign-key ve gerçek ortam entegrasyon testleri ayrıca yapılmalıdır.

```bash
cd services/api
pytest -q
ruff check .
mypy app
```

GitHub Actions CI; API lint, tip kontrolü, testler, web tip kontrolü/derlemesi ve sır
tarama adımlarını çalıştırır. Başarılı CI, tek başına üretim dağıtımı veya canlı servis
doğrulaması anlamına gelmez.

## İlkeler

1. Ajan sayı üretmez. Değerler hesaplama motorundan gelir.
2. "Bilinmiyor" ile "erişilemez" ayrı gösterilir.
3. Gerçek bağlantı yoksa "demo" yazar.
4. Platform resmî erişilebilirlik sertifikası vermez.
5. Kullanıcı onayı olmadan kuruma mesaj gitmez, konum paylaşılmaz.
6. Sağlık teşhisi istenmez; yalnızca ihtiyaç sorulur.

## Lisans

Henüz seçilmedi. Harita verisi için OpenStreetMap atfı zorunludur (ODbL).
