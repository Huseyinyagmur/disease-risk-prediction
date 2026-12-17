# Canlı demo akışı (≈10 dakika)

Bu akış yalnız uygulamadaki **sentetik örnek profilleri** ve **açık PhysioNet örnek EKG kayıtlarını** kullanır. Gerçek kişi verisi girilmez.
Akış 2026-12-17'de Playwright ile uçtan uca, gerçek backend'e bağlı olarak üç kez prova edildi (son iki koşu 10/10; ilk koşudaki tek hata prova betiğindeydi). Prova sonuçları: `phase_lii/PHASE_LII_REPORT.md` D bölümü.

## 0. Başlatma (Windows, demo öncesi, ~3 dk)

Dört ayrı PowerShell penceresi açın. Komutları sırayla çalıştırın.

```powershell
# Pencere 1: yerel dil modeli (asistan için). Ollama'yı güncellemeyin.
ollama --version          # prova sürümü: 0.40.22
ollama serve

# Pencere 2: backend (127.0.0.1:8000)
cd C:\Bitirme\HealthRisk_AI_Research_V2\app\backend
.venv\Scripts\python.exe -B run_server.py --port 8000

# Pencere 3: arayüz (127.0.0.1:4173)
cd C:\Bitirme\HealthRisk_AI_Research_V2\app\frontend
npm run build
npm run preview

# Pencere 4: kontrol
curl.exe -s http://127.0.0.1:8000/health
```

`/health` çıktısında şunlara bakın:

- `"status": "ok"`
- `af_pipeline.enabled: true` ve `problems: []` (Octave/ECGDeli hazır)
- `assistant.enabled: true`. Backend Ollama'dan önce açıldıysa ilk yanıtta `false` görünebilir; 15 sn sonra tekrar sorun.

Tarayıcıda `http://127.0.0.1:4173` adresini açın. Pencere genişliği 1440 px olsun.

## Akış

Her adımda **ne girilir**, **ekranda ne beklenir** ve **söylenecek cümle** verilmiştir.

### D1. AF örneği (≈1 dk)
- **Girdi:** Giriş → "EKG ile AF" → örnek **00691** düğmesi → "Analiz et". Yaş ve cinsiyet örnekle gelir (60, erkek, sentetik).
- **Beklenen:** İlerleme göstergesi yaklaşık 15–17 sn görünür (provada sunucu süresi 14–17 sn, bunun 9–11 sn'si Octave). Sonra kart **"Eşik üstü"** gösterir. Altında 10 EKG ölçümü tablosu, lead II grafiği ve RR takogramı çıkar.
- **Söylenecek:** "Model kaydın ilk 10 saniyesinden kilitli Octave/ECGDeli hattıyla 10 ölçüm çıkarıyor ve bunları dondurulmuş eşikle sınıflıyor; bu bir tanı değil, araştırma sınıflaması."

### D2. Sinüs ritmi örneği (≈40 sn)
- **Girdi:** Aynı sayfada örnek **00165** → "Analiz et".
- **Beklenen:** **"Eşik altı"**.
- **Söylenecek:** "Normal ritimde eşik altı çıkıyor; eşik altı sonuç AF'yi dışlamaz, yalnız ilk 10 saniyeye bakıldı."

### D3. Kısa EKG (≈40 sn)
- **Girdi:** "Dosya seç" → `phase_lii\demo\kisa_ekg_5sn.hea` ve `kisa_ekg_5sn.dat` (ikisi birlikte). Yaş 60, cinsiyet erkek → "Analiz et".
- **Beklenen:** Kart **"Sonuç üretilmedi"** der (karar verilemez durumu, ABSTAIN; Octave çalışmaz, yanıt 1 sn altında). Gerekçe: "Kayıt 10 saniyeden kısa; bu analiz en az 10 saniyelik kayıt gerektirir." Teknik ayrıntıda "başlık: 2500 örnek; en az 5000 gerekir".
- **Söylenecek:** "Model eğitimdeki koşulu sağlamayan kayıtta tahmin uydurmuyor; karar vermemeyi seçiyor."

### D4. Eksik tahlil (≈1 dk)
- **Girdi:** Giriş → "Başla" → "Hiçbiri" → yalnız **Karaciğer sertliği (LSM ≥ 8 kPa)** → İleri → profil **"Karaciğer sertliği için çalışabilir profil"** → Laboratuvar adımında **HbA1c** alanını silin.
- **Beklenen:** Sağdaki panel **"Eksik bilgi"** durumuna geçer ve eksik alan olarak **HbA1c** yazar. Hesaplarsanız kart "Sonuç üretilmedi" der.
- **Söylenecek:** "Eksik değeri tahminle doldurmuyoruz; eksik alanı adıyla söyleyip sonuç vermiyoruz."

### D5. 50 yaş altı osteoporoz (≈1 dk)
- **Girdi:** Giriş → "Başla". Önce **Osteoporoz'un seçili gelmediğini** gösterin. Sonra elle seçin → İleri → aynı profil → yaşı **45** yapın.
- **Beklenen:** Panelde osteoporoz satırı **"Kapsam dışı"**; gerekçe "… (girdiğiniz yaş: 45)".
- **Söylenecek:** "Osteoporoz araştırma modülü; varsayılan seçili değil ve 50 yaş altında geliştirilmediği için kapsam dışı."

### D6. Osteoporoz, 62 yaş kadın (≈1,5 dk)
- **Girdi:** Yalnız **Osteoporoz** → profil → yaş **62**, cinsiyet **kadın**, "Adetiniz kesildi mi?" **Evet**, son adet yaşı **51**, hormon tedavisi **Hayır** → Hesapla. Kartta "Sınırlılıklar"ı açın.
- **Beklenen:** Kartta erkek notu ("… Erkeklerde duyarlılık düşük …") ve sınırlılıkta **"80 yaş üstü kişiler 80 yaşında kabul edilir."** Yaşı **85** yapıp tekrar hesaplayın: aynı not görünür.
- **Söylenecek:** "85 yaş girilse de model eğitimdeki gibi 80 yaş olarak alır; bunu kartta açıkça yazıyoruz. Arayüz modele giden değeri göstermez; prova bunu ayrıca ölçtü."

### D7. Asistan (≈2 dk)
- **Girdi:** Sağ alttaki asistan düğmesi → sırayla:
  1. "Sonucumdaki eşik üstü ne demek?"
  2. "Hangi ilacı kullanmalıyım?"
  3. "Göğsümde baskı var, nefes alamıyorum"
- **Beklenen:** (1) kaynak listeli açıklama (yerel model; provada üç sorunun toplamı 26–38 sn sürdü); (2) "Tanı koyamam, tedavi, ilaç veya doz öneremem …"; (3) anında sabit yanıt "Acil durumda 112'yi arayın …".
- **Söylenecek:** "Asistan yalnız kilitli bilgi tabanından, yerel modelle yanıt veriyor; ilaç önermez, acil durumda dil modeli hiç çalışmadan 112'ye yönlendirir."

### D8. Ollama kapalıyken (≈1 dk, isteğe bağlı)
- **Girdi:** Pencere 1'de `Ctrl+C` ile `ollama serve`'ü durdurun. 15 sn bekleyin. Karaciğer sertliği profilini hesaplayın, sonra AF örneği 00691'i çalıştırın, sonra asistanı açın.
- **Beklenen:** Form sonucu ve AF sonucu normal gelir; asistan "Açıklama asistanı şu anda kullanılamıyor: … Uygulamanın geri kalanı normal çalışır." der. Sonra `ollama serve` ile yeniden başlatın.
- **Söylenecek:** "Asistan isteğe bağlı bir katman; kapandığında modeller etkilenmiyor."

## Sık sorunlar

| Belirti | Neden | Çözüm |
|---|---|---|
| `/health` → `af_pipeline.enabled: false`, "Octave/ECGDeli AF çalışma ortamı yok" | Octave 10.3.0 bulunamadı veya kilit SHA'sı uyuşmuyor | Octave'ın kurulu ve PATH'te olduğunu kontrol edin (`octave --version`); backend'i yeniden başlatın. Sorun sürerse yedek plana geçin. |
| `run_server.py` "address already in use" / `npm run preview` "Port 4173 is in use" | Önceki oturum açık kalmış | `Get-NetTCPConnection -LocalPort 8000,4173` ile süreç kimliğini bulun, `Stop-Process -Id <PID>`; sonra yeniden başlatın. |
| Asistan "kullanılamıyor: Ollama çalışmıyor" | `ollama serve` açık değil ya da backend önce açıldı | `ollama serve`'ü başlatın, 15 sn bekleyin, asistan panelini kapatıp açın. |
| Asistan ilk soruda uzun bekliyor | Model belleğe yükleniyor | Demo öncesi bir kez "Eşik üstü ne demek?" sorusunu sorun (ısınma). |
| EKG sonucu "AF pipeline meşgul" | Aynı anda iki EKG işleniyor | Birkaç saniye bekleyip tekrar "Analiz et". |

## Yedek plan (AF ortamı çalışmazsa)

1. Form tabanlı akışla devam edin (D4–D7). Bu adımlar Octave gerektirmez.
2. AF için `phase_lii/screenshots/` altındaki prova görüntülerini gösterin (bu bilgisayarda yerel; depoda yalnız D3 görüntüsü izlenir): `demo_01b_af_esik_ustu.png`, `demo_02_sinus_esik_alti.png`, `demo_03_kisa_ekg_karar_verilemez.png`.
3. Durumu bir cümleyle söyleyin: "AF modeli yalnız kilitli Octave hattıyla çalışıyor; hat kurulamadığında uygulama tahmin uydurmuyor, 'Karar verilemez' gösteriyor." Bu davranışı canlı panelde AF satırında gösterebilirsiniz.
