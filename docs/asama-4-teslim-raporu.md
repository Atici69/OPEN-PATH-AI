# Aşama 4 — Engel Bildirimi ve Alternatif Rota Teslim Raporu

1. **Amaç**: Yol üzerindeki engelleri bildirmek ve engel sonrası alternatif rota üretmek.
2. **Kapsam**: `POST /barriers`, `GET /barriers`, `GET /barriers/{id}`, `PATCH /barriers/{id}/resolve`, `POST /routes/{id}/options`, `POST /routes/{id}/replan`.
3. **Veritabanı**: Migration `0006_barriers.py`; tablo `barrier_reports`; `route_requests` alanları `parent_route_id`, `variant`. Upgrade/downgrade test edildi.
4. **Model**: `BarrierReport` SQLAlchemy modeli eklendi; `RouteRequest` genişletildi.
5. **Engel bildirimi**: Tür, konum/mekân/giriş, şiddet, beklenen çözüm tarihi; geçersiz tür reddedilir.
6. **Canlı durum (DEMO)**: Süresi dolan engeller otomatik `expired`; arka plan görevi yok, istek anında filtre.
7. **Çözüm**: Yalnızca org/admin rolü; tenant izolasyonu korunur.
8. **Rota seçenekleri**: Tek istekten en az 2 seçenek (varsayılan + engelsiz).
9. **Alternatif rota**: Aktif engellerin etkilediği mekânlar elenir; yeni rota kaydı oluşturulur.
10. **Güvenlik**: Public uçlar kişisel veri döndürmez; kritik işlemler audit log'a yazılır (DEMO: bildirim yok).
11. **Testler**: 8 yeni test senaryosu; toplam 72 test geçti.
12. **Kalite**: ruff ve mypy temiz. Bilinen sınırlar: gerçek zamanlı durum, push bildirim ve hız sınırı kalıcı depo yok (DEMO).
