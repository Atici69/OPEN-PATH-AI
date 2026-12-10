# Aşama 2 — Mekân ve Erişim Teslim Raporu

1. **Kapsam**: Mekân, giriş, erişim özelliği, kanıt kaydı ve durum geçmişi; sekiz güven durumu; kurallı durum motoru; tenant izolasyonu; doğrulama uçları.
2. **Veritabanı**: Migration `0004_places_accessibility.py`; tablolar `places`, `place_entrances`, `access_features`, `evidence_records`, `access_status_history`, `organizations`; `users.organization_id`. SQLite üzerinde upgrade/downgrade denendi.
3. **API**: `/v1/places` CRUD, girişler, özellikler, kanıt gönderme/listeleme, doğrulama, durum geçmişi, sorun bildirimi; yetki kontrolleri API tarafında.
4. **Durum motoru**: Kanıt yok → `unknown`; yalnızca doğrulanmamış bildirim → `pending_verification`; çelişen doğrulanmış kanıtlar → `conflicting`; süresi geçmiş kanıt güncel sayılmaz; geçici kapanma ve tadilat ayrı durumlar.
5. **Güvenlik**: Tenant izolasyonu, rol tabanlı yetki, public yanıtlarda özel alan yok; fotoğraf güvenliği (boyut/tür/metadata) bu aşamada uygulanmadı (DEMO).
6. **Testler**: 58 test geçti (Aşama 1'in 40'ı + Aşama 2 için 18 senaryo). Migration upgrade testi conftest içinde koşuyor.
7. **Lint/Tip**: `ruff check .` ve `mypy app` temiz.
8. **DEMO işaretleri**: Gerçek PostGIS, harita, navigasyon, belediye API'si, işletme doğrulama entegrasyonu, fotoğraf analizi ve otomatik güven puanı bu aşamada yok; SQLite başlangıç/test ortamı.
9. **Bilinen riskler**: SQLite/PostgreSQL davranış farkları; eşzamanlı güncellemelerde tutarlılık; büyük tablolarda sorgu performansı; coğrafi yakınlık basit filtre ile.
10. **Açık konular**: Org oluşturma/üyelik atama mekanizması; fotoğraf güvenliği; PostGIS ve gerçek harita sonraki aşama.
11. **Birleştirme**: Aşama 2 kodu PR #3 üzerinden `main` dalına birleştirildi. 10 Aralık bütünleşik denetiminde kurumlar arası mekân atama ve kanıt doğrulama yetkileri yeniden test edildi; ek düzeltmeler PR #9 içindedir.
12. **Açık işler**: Kurum oluşturma/üyelik yönetimi, dosya yükleme/EXIF temizliği, gerçek PostgreSQL/PostGIS doğrulaması ve yapılandırılmış kanıt durum alanı henüz tamamlanmadı.
