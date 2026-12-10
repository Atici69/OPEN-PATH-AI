# Aşama 4 — Engel Bildirimi ve Alternatif Rota Teslim Raporu

1. **Amaç**: Yol üzerindeki engelleri bildirmek ve engel sonrası alternatif rota üretmek.
2. **Kapsam**: `POST /barriers`, `GET /barriers`, `GET /barriers/{id}`, `PATCH /barriers/{id}/resolve`, `POST /routes/{id}/options`, `POST /routes/{id}/replan`.
3. **Veritabanı**: Migration `0006_barriers.py`; tablo `barrier_reports`; `route_requests` alanları `parent_route_id`, `variant`. Upgrade/downgrade test edildi.
4. **Model**: `BarrierReport` SQLAlchemy modeli eklendi; `RouteRequest` genişletildi.
5. **Engel bildirimi**: Tür, konum/mekân/giriş, şiddet, beklenen çözüm tarihi; geçersiz tür reddedilir. Girişe bağlı engeller mekânla da ilişkilendirilir.
6. **Canlı durum (DEMO)**: Süresi dolan engeller `expired`; arka plan görevi yok, listeleme isteğinde süre kontrolü yapılır.
7. **Çözüm yetkisi**: Mekâna bağlı engellerde kurum sahipliği kontrol edilir. Mekâna bağlanmamış koordinat bildirimlerini yalnızca şehir/platform yöneticileri çözebilir.
8. **Rota seçenekleri**: Tek istekten varsayılan ve engelsiz olarak etiketlenmiş en az iki seçenek oluşturulur.
9. **Alternatif rota**: Aktif engellerin etkilediği mekânlar elenir; giriş seviyesindeki engeller de bağlı oldukları mekânı rota adaylarından çıkarır.
10. **Gizlilik**: Public engel yanıtlarında bildiren ve çözen kullanıcı kimlikleri yayımlanmaz.
11. **Testler**: Aşama 4 için 9 test senaryosu; CI test işi başarılı.
12. **Kalite ve sınırlar**: CI'da ruff, mypy ve pytest başarılı. Gerçek yol ağı, canlı trafik, push bildirim, kalıcı hız sınırı ve PostgreSQL/PostGIS üretim doğrulaması bu aşamanın dışındadır. Bu nedenle rota çıktısı DEMO'dur; güvenli/erişilebilir güzergâh garantisi değildir.
