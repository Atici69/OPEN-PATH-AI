# OPEN PATH AI

Erişilebilir yaşam ve hareketlilik platformu.
Access Without Barriers.

## Durum

Aşama 0 (denetim) tamamlandı. Aşama 1 iskeleti kuruldu.
Hiçbir özellik "tamam" sayılmaz; aşağıdaki tablo gerçek durumu gösterir.

| Bilet | İş | Durum |
|-------|----|-------|
| OP-1 | Monorepo iskeleti, compose, `/health` | Hazır (compose denenmedi) |
| OP-2 | Alembic migration altyapısı (ileri + geri) | Hazır (SQLite üzerinde) |
| OP-3 | CI: lint, tip kontrolü, test | Hazır |
| OP-4 | Sır yönetimi ve sır taraması | Hazır |
| OP-5+ | Kimlik, profil, mekân, rota, ajan | Başlamadı |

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
  app/api            uç noktalar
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

Henüz seçilmedi. Harita verisi için OpenStreetMap atıfı zorunludur (ODbL).
