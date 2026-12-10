# Aşama 4 — Engel Bildirimi ve Alternatif Rota Planı

## 1. Kapsam ve hedefler

1. Kullanıcının yol üzerindeki engeli (merdiven, asansör arızası, kapanma, tadilat vb.) bildirmesi.
2. Aktif engellerin konum ve zaman bilgisiyle listelenmesi.
3. Engelin süresi dolunca otomatik pasife alınması (DEMO: istek anında filtre).
4. Engel sonrası alternatif rota üretilmesi (etkilenen mekân/giriş elenir).
5. Tek rota isteğinden en az iki seçenek üretilmesi (varsayılan ve engelsiz).
6. Rota yanıtlarında yaklaşık mesafe/süre ve "kesin değildir" notu korunur.

Kapsam dışı: Gerçek canlı navigasyon, gerçek harita sağlayıcısı, toplu taşıma, trafik, push bildirim, Celery tabanlı arka plan görevleri, resmî sertifika, kurum paneli, ajan katmanı.

## 2. Veritabanı tabloları

Yeni migration: `0006_barriers.py` (`down_revision = 0005_routes`).

### 2.1 `barrier_reports`

- `id`: UUID
- `reporter_id`: users FK, nullable (anonim bildirim için)
- `place_id`: places FK, nullable
- `entrance_id`: place_entrances FK, nullable
- `latitude`, `longitude`: float, nullable (mekân/giriş yoksa serbest konum)
- `barrier_type`: string (stairs, broken_elevator, broken_ramp, closed_entrance, construction, temporary_closure, other)
- `description`: metin, nullable
- `severity`: string (low, medium, high)
- `status`: string (active, resolved, expired, rejected)
- `expected_resolution_at`: datetime, nullable
- `resolved_at`: datetime, nullable
- `resolved_by`: users FK, nullable
- `created_at`, `updated_at`, `deleted_at`

İndeksler: `barrier_reports.place_id`, `barrier_reports.status`, `barrier_reports.latitude/longitude` (basit bbox filtresi; PostGIS sonraki aşama).

### 2.2 `route_requests` değişikliği (isteğe bağlı, aynı migration)

- `parent_route_id`: route_requests FK, nullable (alternatif rota izlenebilirliği için)
- `variant`: string, nullable (default, accessible, shortest_walk)

Not: Çoklu seçenek kalıcı tablo olarak tutulmaz; DEMO olarak istek anında üretilir.

## 3. API uçları

Yetki: Public/User. Admin gerekmez; çözüm (resolve) için org/admin rolü gerekir.

Engel:
- `POST /barriers` — User, engel bildirimi oluşturur
- `GET /barriers` — Public/User, bbox veya place_id ile aktif engelleri listeler
- `GET /barriers/{id}` — Public/User, engel ayrıntısı
- `PATCH /barriers/{id}/resolve` — Org/Admin, engeli çözüldü işaretler

Rota seçenekleri ve alternatif:
- `POST /routes/{id}/options` — User, aynı başlangıç/bitiş için en az 2 rota seçeneği üretir
- `POST /routes/{id}/replan` — User, aktif engelleri dikkate alarak alternatif rota üretir (yeni rota kaydı)

Kurallar:
- Rota yalnızca öneri niteliğindedir; kesin erişilebilirlik garantisi vermez.
- Engel bildirimi hız sınırlamasına tabidir (DEMO: basit sayaç veya not).
- Kullanıcı konumu açık onay olmadan üçüncü tarafla paylaşılmaz.
- Public uçlar kişisel veri döndürmez.

## 4. İş kuralları

### 4.1 Engel bildirimi

- `barrier_type` ve konum zorunludur; mekân/giriş isteğe bağlıdır.
- Aynı kullanıcıdan kısa sürede çok bildirim engellenir (5 dakikada 3'ten fazla) — DEMO: uygulama içi sayaç.
- `expected_resolution_at` verilirse engel o tarihten sonra otomatik `expired` sayılır.
- Bildirim doğrulanmamış kanıt olarak işlenmez; ayrı bir akıştır.

### 4.2 Canlı durum (DEMO)

- Aktif engeller istek anında filtrelenir; Celery/arka plan yok.
- Süresi dolan engeller liste ve rota hesabında dikkate alınmaz.
- Çözülmüş engeller `resolved` durumunda kalır, geçmiş olarak saklanır.

### 4.3 Rota seçenekleri

- Varsayılan seçenek: mevcut rota motorunun çıktısı.
- Engelsiz seçenek: `no_stairs` filtresi ve rampa/asansör önceliği uygulanır.
- (İsteğe bağlı) En az yürüme seçeneği: aday mekân sayısı sınırlandırılır.
- Her seçenek mesafe, süre ve `data_status` taşır (DEMO: `user_reported` veya `needs_verification`).

### 4.4 Alternatif rota (replan)

- Orijinal rotanın başlangıç/bitiş noktası korunur.
- Aktif engellerin etkilediği mekân/girişler aday havuzdan çıkarılır.
- Yeni `RouteRequest` kaydı oluşturulur; `parent_route_id` ile orijinal rotaya bağlanır.
- Yeni rota da öneri niteliğindedir; "kesin" denmez.

### 4.5 Durum motoru etkileşimi

- Engel bildirimi mekânın erişim durumunu otomatik değiştirmez.
- Çözülmüş engel, ilgili kanıt akışına bilgi olarak kalır (DEMO: audit log).

## 5. Güvenlik ve gizlilik

1. Konum verisi yalnızca engel bildirimi ve rota üretimi için alınır.
2. Kullanıcı konumu üçüncü tarafla paylaşılmaz.
3. Engel bildiriminde hız sınırı uygulanır (DEMO notu).
4. Çözüm (resolve) yalnızca org/admin rolüne açıktır; tenant izolasyonu korunur.
5. Public uçlar kişisel veri döndürmez.
6. Kritik işlemler (bildirim, çözüm, replan) audit log'a yazılır.

## 6. Test senaryoları

1. Engel bildirimi oluşturma.
2. Geçersiz barrier_type reddi.
3. Bbox ile aktif engel listeleme.
4. Süresi dolmuş engelin listede olmaması.
5. Çözüm (resolve) yetki kontrolü.
6. Rota seçenekleri: en az 2 seçenek.
7. Engelsiz seçeneğin merdivenli mekânı elemesi.
8. Replan: aktif engelin etkilediği mekânın rotadan çıkarılması.
9. Public uçta kişisel veri olmaması.
10. Migration upgrade/downgrade.
11. Aşama 1-3 testlerinin çalışmaya devam etmesi.

## 7. Açık riskler ve DEMO işaretleri

- Gerçek zamanlı trafik/canlı durum yok (DEMO).
- Arka plan görevleri (Celery) yok; süre kontrolü istek anında.
- Hız sınırı kalıcı depo yerine bellek içi (DEMO).
- Mesafe/süre yaklaşık; rota önerisi garanti değildir.
- `data_status` tam entegrasyonu sonraki aşama.

## 8. Uygulama sırası

1. Model ve migration (`barrier_reports`, isteğe bağlı `route_requests` alanları).
2. Engel servisi ve API uçları.
3. Hız sınırı (DEMO).
4. Rota seçenekleri uçları.
5. Alternatif rota (replan).
6. Testler.
7. Son inceleme ve PR.

Buffy için uygulama talimatı: Bu planı temel al. Önce mevcut kodu incele, çakışmaları raporla. Adım 1'den başla, küçük commitler oluştur, testleri çalıştır. Gerçek zamanlı veri varmış gibi gösterme. Ana dala birleştirme için onay bekle.
