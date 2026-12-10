# OPEN PATH AI

Erişilebilir yaşam ve hareketlilik platformu.
Access Without Barriers.

## Durum

Aşama 0 (denetim) tamamlandı. Aşama 1 başladı.
Hiçbir özellik "tamam" sayılmaz; aşağıdaki tablo gerçek durumu gösterir.

| Bilet | İş | Durum |
|-------|----|-------|
| OP-1 | Monorepo iskeleti, compose, `/health` | Hazır (compose denenmedi) |
| OP-2 | Alembic migration altyapısı (ileri + geri) | Hazır (SQLite üzerinde) |
| OP-3 | CI: lint, tip kontrolü, test | Hazır |
| OP-4 | Sır yönetimi ve sır taraması | Hazır |
| OP-5 | Kayıt, giriş, yenileme belirteci, kilit | Hazır (18 test geçiyor) |
| OP-6+ | Rol, profil, mekân, rota, ajan | Başlamadı |

## Belgeler

| Belge | İçerik |
|-------|--------|
| [Özet ve kararlar](docs/00-ozet-ve-kararlar.md) | Kısa özet, açık kararlar |
| [Rapor 1 — Mevcut durum](docs/rapor-1-mevcut-durum.md) | Depo denetimi ve bulgular |
| [Rapor 2 — Hedef mimari](docs/rapor-2-hedef-mimari.md) | Klasör, backend, veritabanı, API, ajan mimarisi |
| [Rapor 3 — GAP analizi](docs/rapor-3-gap-analizi.md) | 24 özellik, ihtiyaç ve büyüklük |
| [Rapor 4 — İlk uygulama planı](docs/rapor-4-ilk-uygulama-plani.md) | Biletler, sprintler, kabul kriterleri |
| [Rapor 5 — Risk ve güvenlik](docs/rapor-5-risk-ve-guvenlik.md) | Risk kaydı, güvenlik tabanı, lisans |

## Yapı

```
apps/web            Next.js arayüzü
services/api         FastAPI backend
  app/core           ayar, veritabanı, hata
  app/api            sağlık uçları
  app/modules/auth   kayıt, giriş, belirteç
  alembic            migration
docs                raporlar
```

## Çalıştırma

### Docker ile

```bash
cp .env.example .env
docker compose up --build
```

- API: http://localhost:8000/health
- Web: http://localhost:3000

### Docker olmadan (API)

```bash
cd services/api
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

## API

| Uç | Amaç |
|----|------|
| `POST /v1/auth/register` | Kayıt |
| `POST /v1/auth/login` | Giriş, erişim + yenileme belirteci |
| `POST /v1/auth/refresh` | Yenileme (eski belirteç iptal olur) |
| `POST /v1/auth/logout` | Yenileme belirtecini iptal et |
| `GET /health` | Canlılık |
| `GET /health/ready` | Veritabanı hazır mı |

Giriş kuralları: parola Argon2id ile saklanır. Erişim belirteci 15 dakika yaşar. Yenileme belirteci 30 gün yaşar ve her kullanımda yenilenir. 5 hatalı girişte hesap 15 dakika kilitlenir.

## Test

```bash
cd services/api
pytest -q
ruff check .
mypy app
```

## İlkeler

1. Ajan sayı üretmez. Mesafe, süre ve durum hesaplama motorundan gelir.
2. "Bilinmiyor" ile "erişilemez" ayrı gösterilir.
3. Gerçek bağlantı yoksa "demo" yazar, çalışıyor gibi gösterilmez.
4. Platform resmî erişilebilirlik sertifikası vermez.
5. Kullanıcı onayı olmadan kuruma mesaj gitmez, konum paylaşılmaz.

## Lisans

Henüz seçilmedi. Harita verisi için OpenStreetMap atfı zorunludur (ODbL).
