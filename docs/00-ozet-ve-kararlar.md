# OPEN PATH AI — Rapor Seti Özeti

Tarih: 10 Aralık 2026
Kaynak: 36 maddelik ana şartname.
Durum: Aşama 0 (denetim) tamamlandı. Aşama 1 iskeleti kuruldu.

## Raporlar

| No | Dosya | İçerik |
|----|-------|--------|
| 1 | `rapor-1-mevcut-durum.md` | Depo denetimi, mevcut teknoloji, çalışan/eksik özellik, risk |
| 2 | `rapor-2-hedef-mimari.md` | Klasör yapısı, backend, mobil/web, veritabanı, API, ajan mimarisi |
| 3 | `rapor-3-gap-analizi.md` | Her özellik için mevcut durum, ihtiyaç, dosya, DB, API, test, büyüklük |
| 4 | `rapor-4-ilk-uygulama-plani.md` | Öncelik sırası, sprint planı, ilk biletler, kabul kriterleri |
| 5 | `rapor-5-risk-ve-guvenlik.md` | Risk kaydı, güvenlik tabanı, hukuk ve lisans konuları |

## Üç ana sonuç

1. **Mevcut kod yoktu.** Erişilebilirlik platformu için sıfırdan başlandı. Korunacak çalışan özellik yok, taşınacak veritabanı yok. Teknik borç ve göç riski yok.
2. **Doğru sıra: veri, sonra rota, sonra ajan.** Ajan katmanı en son gelir. Çünkü ajan, ancak altındaki kanıt ve rota motoru doğruysa doğru cevap verir. Ters sıra, "çalışıyor gibi görünen" bir ürün üretir.
3. **En büyük risk teknik değil, veri.** Erişilebilirlik bilgisi kimse tarafından toplu hâlde tutulmuyor. Bu yüzden ilk sürümde "bilinmiyor" durumu bir hata değil, ürünün parçasıdır. Bunu arayüzde açıkça göstermek zorunludur.

## Açık kararlar

| Karar | Seçenekler | Öneri |
|-------|-----------|--------|
| Pilot bölge | Kadıköy / Beşiktaş / Şişli | Kadıköy. Metro, iskele, hastane ve yaya yolu bir arada. |
| Dil sırası | TR → EN → AR / EN → TR → AR | TR → EN → AR. Arayüz metinleri baştan üç dile hazır yazılır. |
| Lisans | MIT / Apache-2.0 / kapalı | Ürün kararı sizin. Harita atıfı her durumda zorunlu. |

## Sıradaki adım

OP-5: kayıt ve giriş. Ardından profil, mekân ve kanıt.

## Güncel durum notu — 10 Aralık 2026

Bu rapor ilk planlama anındaki durumu anlatır; güncel teslim durumu için README ve
[ bütünleşik teknik denetim ](denetim-2026-12-10.md) esas alınmalıdır.

- Aşama 1–4 API kodları main dalındadır; rota ve engel davranışı hâlâ DEMO'dur.
- Aşama 5'in ilk güvenlik tabanı PR #8 ile main'e birleştirildi.
- Aşama 6–7'nin temel web dili/erişilebilirlik değişiklikleri main'e birleştirildi.
- Kurum izolasyonu, kanıt gizliliği ve rota güvenliği için ek denetim düzeltmeleri PR #9'da CI doğrulaması bekliyor.
- Ajan orkestratörü, uzman ajanlar ve gerçek yol ağı yönlendirmesi henüz uygulanmadı.
