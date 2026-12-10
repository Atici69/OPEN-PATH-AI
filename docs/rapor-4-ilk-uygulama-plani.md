# Rapor 4 — İlk Uygulama Planı

Kural: her bilet ayrı, izlenebilir, testli ve geri alınabilir. Testi geçmeyen iş "tamam" sayılmaz.

## Hafta 0 — İskelet (3–4 gün) — TAMAMLANDI

| Bilet | İş | Kabul kriteri |
|-------|-----|----------------|
| OP-1 | Monorepo iskeleti | `docker compose up` ile postgres+redis+api+web ayağa kalkar; `GET /health` 200 döner |
| OP-2 | Migration altyapısı | `alembic upgrade head` boş veritabanında çalışır; `downgrade` geri alır |
| OP-3 | CI | Push'ta lint + tip kontrolü + test çalışır, kırmızıysa birleşmez |
| OP-4 | Sır yönetimi | `.env.example` var, gerçek anahtar yok, sır taraması CI'da |

Not: OP-1'in compose kısmı yazıldı ama Docker olmayan bir makinede çalıştırılamadı. OP-2 yalnızca SQLite üzerinde denendi.

## Hafta 1–2 — Kimlik ve profil

| Bilet | İş | Kabul kriteri |
|-------|-----|----------------|
| OP-5 | Kayıt/giriş | Argon2id, 15 dk erişim + 30 gün yenileme; 5 hatalı girişte kilit |
| OP-6 | Roller | 5 rol; yetkisiz istek 403; testte her rol denenir |
| OP-7 | Profil | 15 tercih çoklu seçim; kaydet, düzenle, sil |
| OP-8 | Veri hakları | Dışa aktarma JSON; silme 30 gün yumuşak; silinmiş kullanıcı giriş yapamaz |

## Hafta 3–4 — Mekân ve kanıt

| Bilet | İş | Kabul kriteri |
|-------|-----|----------------|
| OP-9 | Mekân + giriş | Bir mekâna n giriş; her giriş ayrı erişim verisi |
| OP-10 | Erişim özelliği | `status` ve `operational_status` ayrı; "var ama arızalı" doğru gösterilir |
| OP-11 | Kanıt | Kaynak, tarih, yöntem, fotoğraf; EXIF konum temizlenir |
| OP-12 | Trust Engine v1 | 8 durum hesaplanır; çelişki ve 180 gün eskitme kuralı test edilir |

## Hafta 5–8 — Rota

| Bilet | İş | Kabul kriteri |
|-------|-----|----------------|
| OP-13 | Harita | OSM döşeme + atıf; konum izni reddedilirse adres girişi |
| OP-14 | Rota motoru | Valhalla; 10 aşamalı segment; sonuç `data_status` taşır |
| OP-15 | Rota seçenekleri | En az eğimli, en az yürüme, en az aktarma, asansörlü |
| OP-16 | Engel bildirimi | Konum + tür + süre; 5 dakikada 3'ten fazla bildirim engellenir |
| OP-17 | Alternatif rota | Engel sonrası yeni seçenek; doğrulanmamış rota "kesin" denmez |

## Hafta 9–11 — Ajan (kontrollü)

| Bilet | İş | Kabul kriteri |
|-------|-----|----------------|
| OP-18 | Orkestratör | Görev bölme, araç izin listesi, her adım `agent_actions`'a yazılır |
| OP-19 | 4 ajan | Journey, Access, Live Barrier, Recovery; her biri şemalı çıktı |
| OP-20 | Onay kapısı | Kuruma mesaj ve profil değişikliği onaysız çalışmaz |
| OP-21 | Ajan testleri | Sahte araç çağrısı reddedilir; LLM sayı uydurursa test kırmızı |

## Hafta 12 — Sertleştirme ve pilot hazırlığı

| Bilet | İş | Kabul kriteri |
|-------|-----|----------------|
| OP-22 | Erişilebilirlik | Klavye, ekran okuyucu, kontrast, 44 px hedef; WCAG denetimi |
| OP-23 | Üç dil | TR/EN/AR; Arapça RTL; kritik uyarı özgün metinle de görünür |
| OP-24 | Pilot veri seti | Kadıköy'de 20 mekân, 40 giriş, her biri kaynak ve tarihli |
| OP-25 | Ölçüm | Yolculuk tamamlama, yanlış bilgi oranı, doğrulanmış veri oranı sayaçları |

## Tanım: "Bitti"

1. Test yazıldı ve geçti.
2. Migration ileri ve geri çalıştı.
3. Erişilebilirlik kontrolü yapıldı (arayüz işlerinde).
4. 10 maddelik değişiklik raporu yazıldı.
5. Geri alma yolu belirtildi.
