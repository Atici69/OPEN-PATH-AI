# Aşama 3 — Harita ve Rota Teslim Raporu

1. **Amaç**: Mekân konumlarını harita üzerinde göstermek ve erişim profiline göre rota önerisi üretmek.
2. **Kapsam**: `GET /map/places`, `POST /routes`, `GET /routes`, `GET /routes/{id}`, `POST /routes/{id}/feedback`.
3. **Veritabanı**: `route_requests`, `route_steps` tabloları; migration `0005_routes.py` (upgrade/downgrade test edildi).
4. **Model**: `RouteRequest`, `RouteStep` SQLAlchemy modelleri eklendi.
5. **Rota motoru**: Kurallı, yaklaşık mesafe (haversine); gerçek harita sağlayıcısı yok (DEMO).
6. **Profil filtresi**: `no_stairs` durumunda merdivenli ve rampa/asansörü olmayan mekânlar elenir.
7. **Güvenlik**: Rota geçmişi kullanıcıya özeldir; public uç kişisel veri döndürmez.
8. **Geri bildirim**: Audit log'a yazılır (DEMO: e-posta/bildirim yok).
9. **Testler**: 6 yeni test senaryosu; toplam 64 test geçti.
10. **Kalite**: ruff ve mypy temiz.
11. **DEMO etiketleri**: Gerçek harita sağlayıcısı, canlı navigasyon, trafik, toplu taşıma yok.
12. **Bilinen sınırlar**: Mesafe/süre yaklaşık; rota önerisi garanti değildir.
