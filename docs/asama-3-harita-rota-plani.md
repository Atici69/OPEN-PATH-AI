# Aşama 3 — Harita ve Rota Planı

## 1. Kapsam ve hedefler

1. Mekân konumlarını harita üzerinde göstermek (sağlayıcı entegrasyonu DEMO).
2. Kullanıcıdan başlangıç/bitiş noktası alıp erişilebilir rota önerisi üretmek.
3. Kullanıcının erişim profiline göre rotayı özelleştirmek (merdivensiz, asansör öncelikli vb.).
4. Rota adımlarını, yaklaşık mesafe ve süreyi göstermek.
5. Kullanıcı geri bildirimi ile rotayı güncellemek.

Kapsam dışı: Gerçek canlı navigasyon, gerçek harita sağlayıcısı, toplu taşıma, trafik, resmî sertifika.

## 2. Veritabanı tabloları

Yeni migration: `0005_routes.py`

### 2.1 `route_requests`

- `id`: UUID
- `user_id`: users FK, nullable (anonim rota için)
- `origin_latitude`, `origin_longitude`
- `destination_latitude`, `destination_longitude`
- `profile_snapshot`: JSON (erişim ihtiyaçları)
- `status`: pending, ready, failed
- `created_at`, `updated_at`

### 2.2 `route_steps`

- `id`: UUID
- `route_id`: route_requests FK
- `step_order`: int
- `instruction`: metin
- `distance_m`: float, nullable
- `duration_s`: int, nullable
- `place_id`: places FK, nullable
- `entrance_id`: place_entrances FK, nullable
- `accessibility_note`: metin, nullable
- `created_at`

İndeksler: `route_requests.user_id`, `route_steps.route_id`.

## 3. API uçları

Yetki: Public/User. Admin gerekmez.

- `GET /map/places` — Public, koordinat kutusu (bbox) ile mekân listesi (DEMO: basit filtre)
- `POST /routes` — User, rota isteği oluşturur
- `GET /routes/{id}` — User, rota ayrıntısı ve adımlar
- `GET /routes` — User, kendi rota geçmişi
- `POST /routes/{id}/feedback` — User, rota geri bildirimi

Kurallar:
- Rota yalnızca öneri niteliğindedir; kesin erişilebilirlik garantisi vermez.
- Kullanıcı konumu açık onay olmadan üçüncü tarafla paylaşılmaz.
- Public uçlar kişisel veri döndürmez.

## 4. Rota motoru (kurallı, DEMO)

- Başlangıç/bitiş koordinatları arasında basit mesafe (haversine) hesaplanır.
- Mekânlar ve girişler koordinatlarına göre sıralanır.
- Kullanıcı profili `no_stairs` içeriyorsa merdivenli girişler elenir.
- `ramp` veya `elevator` özelliği olan girişler önceliklendirilir.
- `inaccessible` veya `temporarily_closed` mekânlar rotadan çıkarılır.
- Mesafe/süre tahmini yaklaşık değerdir; gerçek yol ağı kullanılmaz (DEMO).

## 5. Güvenlik ve gizlilik

1. Konum verisi yalnızca rota üretimi için alınır.
2. Kullanıcı konumu üçüncü tarafla paylaşılmaz.
3. Mekân koordinatları ile kullanıcı konumu ayrı tutulur.
4. Rota geçmişi kullanıcıya özeldir.
5. Kritik işlemler audit log'a yazılır.

## 6. Test senaryoları

1. Koordinat kutusu ile mekân listeleme.
2. Geçersiz koordinatın reddedilmesi.
3. Rota isteği oluşturma.
4. Profil filtrelemesi (merdivensiz).
5. Erişilemez mekânın rotadan çıkarılması.
6. Rota geçmişi kullanıcıya özel.
7. Geri bildirim kaydı.
8. Public uçta kişisel veri olmaması.
9. Migration upgrade/downgrade.
10. Aşama 1-2 testlerinin çalışmaya devam etmesi.

## 7. Açık riskler ve DEMO işaretleri

- Gerçek harita sağlayıcısı yok (DEMO).
- Mesafe/süre yaklaşık.
- Rota önerisi garanti değildir.
- Büyük veri setlerinde performans.

## 8. Uygulama sırası

1. Model ve migration.
2. Harita mekân listeleme uçları.
3. Rota motoru (kurallı).
4. Rota API uçları.
5. Geri bildirim.
6. Testler.
7. Son inceleme ve PR.

Buffy için uygulama talimatı: Bu planı temel al. Önce mevcut kodu incele, çakışmaları raporla. Adım 1'den başla, küçük commitler oluştur, testleri çalıştır. Gerçek harita varmış gibi gösterme. Ana dala birleştirme için onay bekle.
