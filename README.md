# OPEN PATH AI

Erişilebilir yaşam ve hareketlilik platformu.
Access Without Barriers.

## Durum

Aşama 1 tamamlandı: hesap, kimlik doğrulama ve erişilebilirlik profili.

| Bilet | İş | Durum |
|-------|----|-------|
| OP-1 | Monorepo iskeleti, compose, `/health` | Hazır (compose denenmedi) |
| OP-2 | Migration altyapısı | Hazır (SQLite üzerinde) |
| OP-3 | CI: lint, tip kontrolü, test | Hazır |
| OP-4 | Sır yönetimi ve taraması | Hazır |
| OP-5 | Kayıt, giriş, yenileme, kilit | Hazır |
| OP-6 | Roller ve yönetici yetkisi | Hazır |
| OP-7 | Erişilebilirlik profili ve tercihler | Hazır |
| OP-8 | E-posta doğrulama, parola sıfırlama, oturumlar, veri silme ve dışa aktarma | Hazır (e-posta DEMO) |
| OP-9+ | Mekân veritabanı, kanıt, rota | Başlamadı |

40 test geçiyor. Hepsi SQLite üzerinde koşuyor.

## Belgeler

| Belge | İçerik |
|-------|--------|
| [Özet ve kararlar](docs/00-ozet-ve-kararlar.md) | Kısa özet, açık kararlar |
| [Rapor 1 — Mevcut durum](docs/rapor-1-mevcut-durum.md) | Depo denetimi |
| [Rapor 2 — Hedef mimari](docs/rapor-2-hedef-mimari.md) | Mimari ve veritabanı |
| [Rapor 3 — GAP analizi](docs/rapor-3-gap-analizi.md) | Özellik listesi ve büyüklük |
| [Rapor 4 — İlk uygulama planı](docs/rapor-4-ilk-uygulama-plani.md) | Biletler ve sprintler |
| [Rapor 5 — Risk ve güvenlik](docs/rapor-5-risk-ve-guvenlik.md) | Risk kaydı |
| [Aşama 1 teslim raporu](docs/asama-1-teslim-raporu.md) | Yapılan iş, testler, eksikler |

## Yapı

```
apps/web                 Next.js arayüzü
services/api             FastAPI backend
  app/core               ayar, veritabanı, sağlık
  app/modules/auth        kayıt, giriş, belirteç, hesap
  app/modules/profiles    erişilebilirlik profili
  app/modules/me          hesap, oturumlar, dışa aktarma
  app/modules/admin       yönetici uçları
  app/cli.py              yönetici atama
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
|----|------|-------|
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

Parola Argon2id ile saklanır. Erişim belirteci 15 dakika, yenileme 30 gün.
5 hatalı girişte hesap 15 dakika kilitlenir. Parola sıfırlama tüm oturumları kapatır.

### DEMO: e-posta gönderimi

Gerçek e-posta gönderimi yok. Doğrulama ve sıfırlama belirteci geliştirme ortamında
`debug_token` alanında döner. Üretimde bu alan boş gelir ve `delivery` değeri
`not_configured` olur.

## Test

```bash
cd services/api
pytest -q
ruff check .
mypy app
```

## İlkeler

1. Ajan sayı üretmez. Değerler hesaplama motorundan gelir.
2. "Bilinmiyor" ile "erişilemez" ayrı gösterilir.
3. Gerçek bağlantı yoksa "demo" yazar.
4. Platform resmî erişilebilirlik sertifikası vermez.
5. Kullanıcı onayı olmadan kuruma mesaj gitmez, konum paylaşılmaz.
6. Sağlık teşhisi istenmez; yalnızca ihtiyaç sorulur.

## Lisans

Henüz seçilmedi. Harita verisi için OpenStreetMap atfı zorunludur (ODbL).
