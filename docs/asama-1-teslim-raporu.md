# Aşama 1 — Teslim Raporu

Tarih: 10 Aralık 2026
Kapsam: hesap, kimlik doğrulama, erişilebilirlik profili.

## Tamamlanan

| # | Özellik | Durum |
|---|---------|-------|
| 1 | Kayıt, giriş, çıkış, yenileme | Hazır |
| 2 | E-posta doğrulama | Hazır, gönderim DEMO |
| 3 | Parola sıfırlama | Hazır, gönderim DEMO |
| 4 | Kullanıcı profili ve tercihler | Hazır |
| 5 | Rol ve yetkilendirme | Hazır, 5 rol |
| 6 | Yönetici hesabı | Hazır, CLI ile atanır |
| 7 | Hesap silme ve veri dışa aktarma | Hazır |
| 8 | Oturum ve cihaz yönetimi | Hazır |
| 9 | Güvenlik kayıtları | Hazır |
| 10 | Erişilebilirlik profili | Hazır, 15 ihtiyaç kodu |

## Dosyalar

Yeni: `app/modules/auth/deps.py`, `app/modules/profiles/`, `app/modules/me/`,
`app/modules/admin/`, `app/cli.py`, `alembic/versions/0003_account_stage1.py`,
`tests/helpers.py`, `tests/test_profiles.py`, `tests/test_account.py`, `tests/test_admin.py`.

Değişen: `app/models/__init__.py`, `app/modules/auth/`, `app/main.py`,
`pyproject.toml`, `tests/conftest.py`, `README.md`.

## Veritabanı

Migration `0003_account_stage1`: `users.email_verified_at`, üç oturum alanı ve
`auth_tokens` tablosu. Geri alma betiği testte çalıştırıldı.

## Testler

`ruff`, `mypy` (strict) ve `pytest`: 40 test geçti. Temiz sanal ortamda tekrar koşuldu.
Kapsam: kayıt, giriş, kilit, yenileme, oturum iptali, e-posta doğrulama, parola sıfırlama,
profil, tercihler, yetki, rol değiştirme, hesap silme, dışa aktarma, migration ileri/geri.
Başarısız test yok.

## Güvenlik

Parola Argon2id ile saklanır. Erişim belirteci 15 dakika, yenileme 30 gün.
Tek kullanımlık döndürme var. Doğrulama ve sıfırlama belirteçleri süreli ve tek kullanımlık.
Kullanıcı yoklaması engellendi. Her uçta yetki kontrolü var. Hesap silme veriyi kaldırır.

## Açık işler

- Gerçek e-posta servisi yok (DEMO).
- Hız sınırı yok.
- E-posta doğrulaması giriş için zorunlu değil.
- Refresh token yeniden kullanım tespiti ve atomik rotasyon için ek düzeltme PR #9 ile main'e birleştirildi; access-token iptal listesi ve hız sınırı açık iş.

## Kurulum

```bash
cd services/api
pip install -e ".[dev]"
alembic upgrade head
python -m app.cli promote-admin kisi@example.com
uvicorn app.main:app --reload
```

## Geri alma

`alembic downgrade 0002_auth_tokens` ve kod için önceki commit.

## Commitler

`0da2e2b`, `f6316d3`, `7775c72`, `df0612a`.

## Yayın

Yayına alınmadı. Yalnızca `main` dalında.
