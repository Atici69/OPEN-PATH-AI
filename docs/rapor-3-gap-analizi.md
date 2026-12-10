# Rapor 3 — Geliştirme GAP Analizi

Mevcut durum tüm satırlarda aynıdır: **yok**. Bu yüzden tablo "ne yapılacak" listesidir.
Büyüklük: S = 1–3 gün, M = 4–10 gün, L = 11–25 gün (1 geliştirici).

## A. Temel altyapı

| # | Özellik | İhtiyaç | Dosyalar | DB | API | Güvenlik | Test | Boyut |
|---|---------|---------|----------|----|-----|----------|------|-------|
| 1 | Depo iskeleti | Monorepo, lint, CI, compose | `infra/`, `services/api/app/core/` | — | — | Sır taraması, `.env.example` | CI yeşil | S |
| 2 | Kimlik doğrulama | Kayıt, giriş, yenileme, çıkış | `modules/auth/` | `users` | `/v1/auth/*` | Argon2id, kısa token, hız sınırı | Giriş/kilit/expiry | M |
| 3 | Rol ve yetki | 5 rol, kurum izolasyonu | `core/rbac.py` | `organization_users` | tüm uçlar | Her uçta rol kontrolü | Yetkisiz erişim reddi | M |

## B. Kullanıcı profili

| # | Özellik | İhtiyaç | Dosyalar | DB | API | Güvenlik | Test | Boyut |
|---|---------|---------|----------|----|-----|----------|------|-------|
| 4 | Erişilebilirlik profili | 15 tercih, çoklu seçim | `modules/profiles/` | `access_profiles`, `user_preferences` | `/v1/me/profile` | Sağlık teşhisi istenmez | Profil CRUD | M |
| 5 | Veri silme ve dışa aktarma | KVKK/GDPR hakkı | `modules/profiles/` | `deleted_at` | `DELETE /v1/me`, `GET /v1/me/export` | Yumuşak silme + 30 gün | Silme sonrası erişim yok | M |

## C. Mekân ve kanıt

| # | Özellik | İhtiyaç | Dosyalar | DB | API | Güvenlik | Test | Boyut |
|---|---------|---------|----------|----|-----|----------|------|-------|
| 6 | Mekân kaydı | Kategori, konum, adres | `modules/places/` | `places` | `/v1/places` | Konum hassasiyeti | Arama, bbox | M |
| 7 | Giriş kaydı | Mekân başına n giriş | `modules/places/` | `place_entrances` | `/v1/places/{id}/entrances` | — | Çok girişli mekân | S |
| 8 | Erişim özellikleri | Var/yok/bilinmiyor + çalışıyor/arızalı | `modules/places/` | `access_features` | `/v1/places/{id}` | — | "Var ama arızalı" senaryosu | M |
| 9 | Kanıt kaydı | Kaynak, tarih, yöntem, fotoğraf | `modules/evidence/` | `evidence_records` | `POST /evidence` | Dosya tarama, EXIF temizliği | Kaynak/güncellik | L |
| 10 | Trust Engine | Durum hesabı, çelişki, eskitme | `modules/trust/` | `evidence_records` | iç servis | — | Çelişki ve eskitme | L |

## D. Yolculuk

| # | Özellik | İhtiyaç | Dosyalar | DB | API | Güvenlik | Test | Boyut |
|---|---------|---------|----------|----|-----|----------|------|-------|
| 11 | Harita | OSM döşeme, konum izni | `apps/web`, `apps/mobile` | — | — | Atıf, izin metni | Konum reddi | M |
| 12 | Rota motoru | Valhalla, 10 aşamalı segment | `modules/routing/` | `journeys`, `journey_segments` | `/v1/journeys/plan` | — | 3 profil × 3 rota | L |
| 13 | Rota seçenekleri | Eğim, yürüme, aktarma, asansör | `modules/routing/` | `route_options` | aynı uç | — | Seçenek sıralaması | M |
| 14 | Engel bildirimi | Kullanıcı bildirimi, süre | `modules/barriers/` | `barrier_reports` | `/v1/barriers` | Hız sınırı, kötüye kullanım | Tekrar bildirim | M |
| 15 | Alternatif rota | Engel sonrası yeniden plan | `modules/recovery/` | `route_options` | `/replan` | — | Engel senaryoları | M |

## E. Ajan

| # | Özellik | İhtiyaç | Dosyalar | DB | API | Güvenlik | Test | Boyut |
|---|---------|---------|----------|----|-----|----------|------|-------|
| 16 | Orkestratör | Görev bölme, araç çağrısı | `modules/agents/` | `agent_tasks`, `agent_actions` | `/v1/agent/tasks` | Araç izin listesi | Sahte araç reddi | L |
| 17 | Uzman ajanlar (8) | Her biri sözleşmeli | `modules/agents/specialists/` | `agent_tasks` | aynı | Sayı üretmez | Her ajan için birim test | L |
| 18 | İnsan onayı | Kritik işlemde durma | `modules/agents/` | `agent_tasks.status` | `/approve` | Onaysız gönderim yok | Onay akışı | M |

## F. Kurum ve platform

| # | Özellik | İhtiyaç | Dosyalar | DB | API | Güvenlik | Test | Boyut |
|---|---------|---------|----------|----|-----|----------|------|-------|
| 19 | Kurum paneli | CITY + BUSINESS | `modules/orgs/`, `apps/web/org` | `organization_accounts` | `/v1/org/*` | Kurum izolasyonu | A kurumu B'yi görmez | L |
| 20 | Connect API | Anahtar, kota, sürüm | `modules/connect/` | `api_clients` | `/v1/public/*` | Anahtar rotasyonu, kota | Kota aşımı | L |
| 21 | İç mekân | Kat planı, düğüm/kenar | `modules/indoor/` | `indoor_*` | `/v1/indoor/*` | — | Kat geçişi | L |
| 22 | Çok dil | TR/EN/AR, RTL | `packages/i18n/` | — | `Accept-Language` | Kritik metin özgün kalır | RTL düzen | M |
| 23 | Erişilebilir arayüz | WCAG 2.2 AA | `apps/web` | — | — | — | Ekran okuyucu, klavye | L |
| 24 | Çevrimdışı | Son rota ve kayıt önbelleği | `apps/mobile` | yerel | — | Önbellekte kişisel veri | Uçak modu | M |

## Toplam ve sıra

Aşama 1 (satır 1–15, 22, 23): yaklaşık 55–70 iş günü. Tek geliştirici ile 11–14 hafta.
Aşama 2 (16–18): 4–6 hafta. Aşama 3–4: ayrı plan.

Ölçülmemiş hiçbir değer başarı olarak raporlanmaz. Bu tablodaki süreler tahmindir, ölçüm değildir.
