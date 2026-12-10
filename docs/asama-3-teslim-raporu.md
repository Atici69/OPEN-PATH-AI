# Aşama 3 — Harita ve Rota Teslim Raporu

## Kapsam

- `GET /v1/map/places`: koordinat kutusuna göre aktif mekânları listeler.
- `POST /v1/routes`: rota isteği ve demo rota adımları oluşturur.
- `GET /v1/routes` ve `GET /v1/routes/{id}`: yalnızca oturum sahibinin rota geçmişini döndürür.
- `POST /v1/routes/{id}/feedback`: puan ve yorumu denetim kaydına yazar.
- Migration `0005_routes.py`, `route_requests` ve `route_steps` tablolarını ekler.

## Erişilebilirlik filtresi — önemli güvenlik sınırı

Rota prototipi şu ihtiyaç kodlarını uygular: `no_stairs`, `ramp`, `elevator`,
`accessible_toilet` ve `hearing_support`. İlgili özellik, yalnızca herkese açık,
aktif bir girişe bağlı ve `accessible` durumunda kayıtlıysa rota adımına eklenir.
Özel, pasif veya silinmiş girişler kullanılmaz. Bilinmeyen ya da henüz desteklenmeyen
ihtiyaç kodları sessizce yok sayılmaz; istek `422` ile reddedilir.

Bu kayıt kontrolü saha doğrulaması veya resmî erişilebilirlik sertifikası yerine geçmez.

## Demo sınırları

- Gerçek yol ağı/harita sağlayıcısı bağlı değildir.
- Haversine mesafesi kuş uçuşu yaklaşık mesafedir; yol mesafesi değildir.
- Canlı navigasyon, trafik, toplu taşıma, kaldırım/eğim/zemin verisi ve alternatif rota
  karşılaştırması henüz yoktur.
- Bu nedenle rota adımları demo niteliğindedir; güvenli veya erişilebilir yol garantisi vermez.

## Güvenlik ve test kapsamı

- Rota detayına erişim kullanıcı sahipliğiyle sınırlandırılır.
- Geri bildirim denetim kaydına yazılır.
- Regresyon testleri; harita koordinat kutusu, rota oluşturma, rota geçmişi gizliliği,
  özel girişlerin dışlanması, doğrulanmış giriş özelliği ve desteklenmeyen ihtiyaç
  kodlarının reddedilmesini kapsar.
- Test ve kalite sonuçları yalnızca ilgili GitHub Actions çalışması tamamlandıktan sonra
  başarılı olarak raporlanmalıdır. Testler SQLite tabanlıdır; PostgreSQL/PostGIS
  entegrasyonu ayrıca doğrulanmalıdır.
