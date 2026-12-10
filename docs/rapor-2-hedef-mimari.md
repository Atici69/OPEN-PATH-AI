# Rapor 2 — Hedef Mimari

## 1. İlke

Tek depo (monorepo), modüler monolit backend. Mikroservis yok. Her modül kendi klasöründe, tek veritabanı, tek dağıtım birimi. Trafik artınca modül ayrıştırması kolay olsun diye sınırlar baştan çizilir.

## 2. Klasör yapısı

```
open-path-ai/
├── apps/
│   ├── web/                 Next.js 15 (App Router)
│   └── mobile/              React Native (Expo)
├── services/
│   └── api/                 FastAPI
│       ├── app/
│       │   ├── core/        ayar, güvenlik, log, hata
│       │   ├── modules/
│       │   │   ├── auth/    kayıt, giriş, token, rol
│       │   │   ├── profiles/ erişilebilirlik profili, tercihler
│       │   │   ├── places/  mekân, giriş, erişim özelliği
│       │   │   ├── evidence/ kanıt, doğrulama, güncellik
│       │   │   ├── trust/    güven puanı, çelişki, düzeltme
│       │   │   ├── routing/  rota motoru, segment, seçenek
│       │   │   ├── barriers/ engel bildirimi, canlı durum
│       │   │   ├── recovery/ alternatif rota
│       │   │   ├── agents/   orkestratör, araç kayıt defteri
│       │   │   ├── indoor/   kat planı, düğüm, kenar
│       │   │   ├── orgs/     kurum, işletme, belediye paneli
│       │   │   ├── connect/  API istemcisi, kota, sürüm
│       │   │   └── notify/   bildirim, paylaşım, refakat
│       │   └── workers/     Celery görevleri
│       ├── alembic/         migration
│       └── tests/
├── packages/
│   ├── contracts/           OpenAPI'dan üretilen tipler
│   └── i18n/                tr, en, ar metinleri
├── infra/
│   ├── compose.yml          postgres+postgis, redis, api, web
│   ├── tiles/               harita döşeme ayarı
│   └── ci/                  GitHub Actions
└── docs/
```

## 3. Backend

- Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic v2.
- PostgreSQL 16 + PostGIS. Redis: önbellek, kilit, kuyruk.
- Celery: kanıt süresi denetimi, döşeme ön hazırlığı, bildirim.
- Kimlik: e-posta + parola (Argon2id), kısa ömürlü erişim belirteci (15 dk) ve yenileme belirteci (30 gün). Rol: `user`, `org_staff`, `org_admin`, `city_admin`, `platform_admin`.
- Modül sınırı: her modül kendi `router`, `service`, `repository`, `schemas` dosyalarına sahip. Modüller birbirini yalnızca servis arayüzünden çağırır, tabloya doğrudan gitmez.
- Dış çağrılar tek kapıdan: `app/clients/` altında sarmalayıcı. Anahtar yoksa istemci `NotConfigured` döner, sahte veri üretmez.

## 4. Web ve mobil

- Web: Next.js, sunucu tarafı oturum çerezi, WCAG 2.2 AA hedefi.
- Mobil: React Native + Expo. Konum, çevrimdışı önbellek, ekran okuyucu.
- İş kuralları tek yerde: API. Web ve mobil aynı uçları kullanır.
- Ortak erişilebilirlik bileşenleri: odak halkası, 44 px dokunma alanı, kontrast teması, büyük yazı, `prefers-reduced-motion`.

## 5. Veritabanı

Şartnamedeki 24 varlık korunur. Kritik ilişkiler:

```
users 1─n access_profiles 1─n user_preferences
places 1─n place_entrances 1─n access_features 1─n evidence_records
places 1─n barrier_reports
journeys 1─n journey_segments 1─n route_options
agent_tasks 1─n agent_actions
organization_accounts 1─n organization_users
indoor_maps 1─n indoor_nodes 1─n indoor_edges
api_clients 1─n integration_connectors
```

Zorunlu alan kuralları:

- `evidence_records`: `source_type`, `collected_at`, `verified_at`, `method`, `confidence`, `superseded_by`.
- `access_features`: `status` (present / absent / unknown / unavailable) ve `operational_status` (working / out_of_service / unknown) ayrı kolonlar. "Var" ile "çalışıyor" ayrımı şemada korunur.
- `places`: `is_certified` alanı yoktur ve eklenmez. Platform sertifika vermez.
- Tüm tablolarda `created_at`, `updated_at`; kişisel veri içerenlerde `deleted_at` (yumuşak silme).

Mekân araması: `geography(Point, 4326)` + GiST indeksi. Rota grafiği ilk sürümde Valhalla'da tutulur, uygulama veritabanında kopyalanmaz.

## 6. API

Sürüm kökü: `/v1`. Yanıt zarfı: `{ data, meta, error }`.

| Alan | Uçlar |
|------|-------|
| Kimlik | `POST /v1/auth/register`, `/login`, `/refresh`, `/logout` |
| Profil | `GET/PUT /v1/me/profile`, `GET/PUT /v1/me/preferences`, `DELETE /v1/me` |
| Mekân | `GET /v1/places`, `GET /v1/places/{id}`, `GET /v1/places/{id}/entrances` |
| Kanıt | `POST /v1/places/{id}/evidence`, `POST /v1/evidence/{id}/verify` |
| Engel | `POST /v1/barriers`, `GET /v1/barriers?bbox=` |
| Yolculuk | `POST /v1/journeys/plan`, `GET /v1/journeys/{id}`, `POST /v1/journeys/{id}/replan` |
| Ajan | `POST /v1/agent/tasks`, `GET /v1/agent/tasks/{id}`, `POST /v1/agent/tasks/{id}/approve` |
| Kurum | `GET /v1/org/places`, `POST /v1/org/places/{id}/claims`, `GET /v1/org/reports` |
| Connect | `GET /v1/public/places/{id}` (API anahtarı + kota) |

Her yanıtta `data_status` alanı bulunur: `verified`, `provider_confirmed`, `user_reported`, `needs_verification`, `outdated`, `conflicting`, `unknown`, `unavailable`.

## 7. Ajan mimarisi

Master Agent + 8 uzman ajan. Ajan LLM'i serbest metin üretir; **sayı üretmez.** Mesafe, süre, eğim, asansör durumu yalnızca araçlardan gelir.

Her ajan tanımı şu alanları taşır:

```yaml
name: journey_agent
goal: Erişilebilirlik profiline uygun rota seçenekleri üretmek
tools: [routing.plan, places.get, evidence.get]
denied: [db.write, org.send_message, payment.*]
output_schema: RouteOptionList
on_error: return_partial_with_status
requires_approval: false
```

Araç izin listesi çalışma zamanında denetlenir; kayıtlı olmayan araç çağrısı reddedilir ve `agent_actions` tablosuna yazılır. Kuruma mesaj gönderme ve profil değiştirme gibi işlemler `requires_approval: true` ile işaretlidir.

## 8. Veri entegrasyonları

| Kaynak | İlk sürüm | Not |
|--------|-----------|-----|
| OpenStreetMap | Evet | Atıf zorunlu (ODbL) |
| GTFS Schedule | Evet (İBB/İETT) | Durak ve hat |
| GTFS Pathways | Sonra | İstasyon içi |
| GTFS Realtime | Sonra | Canlı gecikme |
| Kurum API'leri | Hayır | Anlaşma yoksa "demo" etiketi |
| Kullanıcı bildirimi | Evet | Ana kanıt kaynağı |

## 9. Ortamlar

`dev` (yerel compose), `staging`, `prod`. Üçü ayrı veritabanı, ayrı anahtar seti. Migration yalnızca ileri yönlü ve geri alma betiğiyle birlikte yazılır.

## 10. Gözlemlenebilirlik

OpenTelemetry izleme, yapılandırılmış JSON log, istek kimliği, hata izleme. Kişisel veri log'a yazılmaz; konum koordinatı log'da maskelenir.
