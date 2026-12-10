# Rapor 5 — Risk ve Güvenlik Planı

## 1. Risk kaydı

Olasılık ve etki: Düşük / Orta / Yüksek.

| # | Risk | Olasılık | Etki | Azaltma |
|---|------|----------|------|---------|
| R1 | Erişilebilirlik verisi bulunamaması | Yüksek | Yüksek | "Bilinmiyor" durumunu ürünün parçası yap; saha doğrulaması ve kullanıcı bildirimi ile büyüt |
| R2 | Yanlış "erişilebilir" bilgisi birine zarar vermesi | Orta | Çok yüksek | Doğrulanmamış bilgi kesin sunulmaz; her kayıtta kaynak, tarih, yöntem; kolay düzeltme |
| R3 | Harita/rota lisansı ürünü kısıtlaması | Orta | Yüksek | OSM ODbL atıfı; döşeme sağlayıcısı sözleşmesi; Valhalla (MIT) tercih |
| R4 | LLM'in sayı veya durum uydurması | Yüksek | Yüksek | LLM sayı üretmez; değerler araçlardan; şema doğrulaması; testte yasak |
| R5 | Konum verisinin sızması | Orta | Çok yüksek | Varsayılan kapalı paylaşım; süreli izin; log'da maskeleme |
| R6 | Kurum verisinin karışması | Orta | Yüksek | Satır düzeyi kurum kimliği; her sorguda zorunlu filtre; test |
| R7 | Sahte entegrasyon izlenimi | Yüksek | Orta | Anahtarsız istemci `NotConfigured` döner; arayüzde "demo" etiketi |
| R8 | Kapsam büyümesi | Yüksek | Yüksek | Şartnamenin yasak listesi; pilot bölge sınırı |
| R9 | Erişilebilirlik regresyonu | Orta | Yüksek | CI'da otomatik denetim + gerçek kullanıcı testi |
| R10 | Dosya yüklemede zararlı içerik | Orta | Yüksek | Tür/boyut kontrolü, yeniden kodlama, ayrı depolama, indirme kapalı |
| R11 | Maliyet (harita, LLM, döşeme) | Orta | Orta | Önbellek, kota, ucuz model, istek birleştirme |
| R12 | Tek geliştiriciye bağımlılık | Yüksek | Orta | Doküman + migration + test; kararlar bu raporlarda |

## 2. Güvenlik tabanı (ilk sürümde zorunlu)

- HTTPS zorunlu, HSTS.
- Parola: Argon2id. Düz metin ve geri döndürülemez olmayan saklama yasak.
- Token: kısa ömürlü erişim, döndürülebilir yenileme, çalınmada iptal listesi.
- Her uçta rol ve sahiplik kontrolü. Varsayılan ret.
- Hız sınırı: giriş, kayıt, engel bildirimi, ajan görevi.
- Girdi doğrulama: Pydantic şeması, en fazla uzunluk, dosya türü.
- SQL: yalnızca parametreli sorgu, ORM.
- Log: kişisel veri yok; koordinat maskeli; istek kimliği var.
- Hata: kullanıcıya sade mesaj, ayrıntı yalnız sunucu log'unda.
- Sırlar: ortam değişkeni / GitHub Secrets. Depoda anahtar yok.
- Ajan: araç izin listesi, onay kapısı, tüm çağrılar denetim kaydında.
- Yedek: günlük tam yedek, 7 gün saklama; ayda bir geri yükleme denemesi.
- Veri: dışa aktarma ve silme uçları; silme 30 gün içinde kalıcı.

## 3. Gizlilik ve hukuk

| Konu | Gereken |
|------|---------|
| KVKK (Türkiye) | Aydınlatma metni, açık rıza, veri işleme kaydı, yurt dışı aktarım kontrolü |
| GDPR (AB) | Hukuki dayanak, silme hakkı, veri taşınabilirliği, işleme kaydı |
| BAE | Yerel veri koruma düzenlemeleri; pilot öncesi kontrol |
| Erişilebilirlik mevzuatı | AB erişilebilirlik direktifi kapsamı ülkeye göre değerlendirilir |
| Sağlık verisi | Teşhis istenmez. Profil tercihleri en az veriyle çalışır |

Kural: kullanıcının açık onayı olmadan konum veya profil üçüncü tarafla paylaşılmaz. Paylaşım varsayılan kapalıdır.

## 4. Üçüncü taraf bağımlılıkları

| Bileşen | Lisans / şart | Not |
|---------|---------------|-----|
| OpenStreetMap verisi | ODbL | "© OpenStreetMap katkıcıları" atıfı zorunlu |
| Döşeme sağlayıcısı | Ticari sözleşme | Ücretsiz döşeme üretimde kullanılmaz |
| Valhalla | MIT | Rota motoru için uygun |
| GraphHopper | Ticari / Apache sürümü ayrımı | Kullanım öncesi lisans kontrolü |
| GTFS verisi | Kurum şartları | Kaynak ve tarih saklanır |
| LLM sağlayıcısı | Ticari | Kişisel veri gönderilmez; sadeleştirilmiş bağlam |

## 5. Yayın kuralı

Üretime çıkış ayrı onay ister. Onay öncesi: testler yeşil, migration geri alınabilir, yedek alınmış, erişilebilirlik denetimi geçmiş, sır taraması temiz.

## 6. Geri alma

Her sürüm etiketlenir. Sorun çıkarsa önceki etikete dönülür; veritabanı için migration'ın `downgrade` betiği hazır tutulur. Geri alma denenmemişse "hazır" sayılmaz.
