# Rapor için doğrulanmış sayılar (Phase LI — F)

Yalnız mevcut çıktılardan derlendi: yeni test açılmadı, model çalıştırılmadı. Üretim: `phase_li/scripts/f_report_numbers.py` (değerler kaynak satırdan okunur, beklenen sayılar assert edilir). Satır numarası CSV'lerde başlık = satır 1 sayılarak verilir.
Oranlar Wilson %95 güven aralığı (GA) ile verilir; farklı bir GA yöntemi varsa tabloda yazılıdır. "BULUNAMADI" = proje dosyalarında yok.

## 1. Atriyal fibrilasyon (AF) — `af_S4_DEVICE`, eşik 0,2361

### 1.1 İç test (PTB-XL fold 10, hasta düzeyinde ayrık)

| | AF (gerçek) | sinüs ritmi (gerçek) | toplam |
|---|---|---|---|
| eşik üstü | TP 103 | FP 15 | 118 |
| eşik altı | FN 11 | TN 1.443 | 1.454 |
| toplam | 114 | 1.458 | 1.572 |

| ölçüt | pay / payda | değer (Wilson %95 GA) |
|---|---|---|
| Precision | 103 / 118 (eşik üstü kişiler/kayıtlar) | 0,873 (0,801–0,921) |
| Recall | 103 / 114 (gerçek AF) | 0,904 (0,835–0,945) |
| FPR | 15 / 1.458 (gerçek sinüs ritmi) | 0,0103 (0,0062–0,0169) |
| NPV | 1.443 / 1.454 (eşik altı kişiler/kayıtlar) | 0,992 (0,987–0,996) |

AUC 0,980 (0,959–0,995; bootstrap). Kaynak: `phase_xlix/model_results.csv` satır 2 (asıl: `phase_xxvii/results/ci_metrics.csv`, model=af, kume=test).

### 1.2 Dış doğrulama — üç ayrı senaryo

Veri: PhysioNet/CinC Challenge 2021, 4 kaynak. Model, eşik ve öznitelik hattı donmuş. **Senaryo 1 ve 2 ham sayımdır; senaryo 3 ağırlıklıdır. Aynı tabloda karıştırılmamalıdır.** AF kayıtları (3.497) üç senaryoda da aynıdır; bu yüzden Recall değişmez.

**Senaryo 1 — AF ve sinüs ritmi (ham sayım)**

| kaynak | AF n | yakalanan AF (TP) | Recall | sinüs n | FP | FPR | kaynak satır |
|---|---|---|---|---|---|---|---|
| Georgia | 555 | 424 | 0,764 (0,727–0,797) | 1.695 | 3 | 0,0018 (0,0006–0,0052) | 8 |
| Chapman-Shaoxing | 1.777 | 1.742 | 0,980 (0,973–0,986) | 1.803 | 5 | 0,0028 (0,0012–0,0065) | 6 |
| CPSC 2018 | 1.087 | 1.007 | 0,926 (0,909–0,940) | 818 | 3 | 0,0037 (0,0012–0,0107) | 2 |
| CPSC-Extra | 78 | 74 | 0,949 (0,875–0,980) | 4 | 0 | 0,0000 (0,0000–0,4899) **yorumlanamaz (n = 4)** | 4 |
| **4 kaynak birlikte** | 3.497 | 3.247 | 0,929 (0,919–0,937) | 4.320 | 11 | 0,0025 (0,0014–0,0046) | 10 |

Kaynak: `phase_xxxiii/results/a2_results.csv` (analiz "A2 — birincil", skor MODEL). Kısa cevap: **FP 11/4.320, FPR 0,0025, Recall 3.247/3.497 = 0,929.** CPSC-Extra'da yalnız 4 sinüs kaydı vardır; o kaynağın FPR'si tek başına kullanılmamalıdır.

**Senaryo 2 — AF ve diğer ritimler (ham sayım; sinüs ritmi bu tabloda yok)**

| kaynak | diğer ritim n | FP | FPR | kaynak satır |
|---|---|---|---|---|
| Georgia | 499 | 33 | 0,066 (0,047–0,091) | 8 |
| Chapman-Shaoxing | 496 | 57 | 0,115 (0,090–0,146) | 6 |
| CPSC 2018 | 493 | 37 | 0,075 (0,055–0,102) | 2 |
| CPSC-Extra | 492 | 16 | 0,033 (0,020–0,052) | 4 |
| **4 kaynak birlikte** | 1.980 | 143 | 0,072 (0,062–0,084) | 10 |

Kaynak: `phase_xxxiii/results/b_results.csv` (analiz "B — birincil", skor MODEL). Diğer ritimler kaynak başına en çok 500 kayıtlık rastgele örneklemdir; bu yüzden bu tabloda Precision verilmez (`phase_xxxiii/config/protocol_af_b.md` satır 98).

Ritim türüne göre (4 kaynak birlikte):

| ritim | n | FP | FPR | kaynak satır |
|---|---|---|---|---|
| Sinüs taşikardisi | 237 | 43 | 0,181 (0,138–0,235) | 30 |
| Sinüs bradikardisi | 429 | 3 | 0,007 (0,002–0,020) | 31 |
| Sinüs aritmisi | 35 | 2 | 0,057 (0,016–0,186) | 32 |
| PAC/SVPB | 131 | 20 | 0,153 (0,101–0,224) | 33 |
| PVC | 62 | 19 | 0,306 (0,206–0,430) | 34 |
| Pacing | 10 | 3 | 0,300 (0,108–0,603) | 35 |
| Diğer | 1.142 | 72 | 0,063 (0,050–0,079) | 36 |

Kaynak: `phase_xxxiii/results/b_rhythm_fpr.csv` (kapsam Havuz). **PVC 19/62.** Ritim satırlarının toplamı 1.980'i aşar, çünkü bir kayıt birden çok ritim kodu taşıyabilir.

**Senaryo 3 — ağırlıklı karışım (9.797 kayıt)**

| kaynak | kayıt (AF / sinüs / diğer) | diğer ritim ağırlığı | ağırlıklı N | Precision | Recall | FPR | kaynak satır |
|---|---|---|---|---|---|---|---|
| Georgia | 2.749 (555 / 1.695 / 499) | 7.761 / 500 = 15,522 | 9.995 | 0,451 (0,378–0,545) | 0,764 (0,728–0,800) | 0,055 (0,038–0,074) | 5 |
| Chapman-Shaoxing | 4.076 (1.777 / 1.803 / 496) | 6.075 / 500 = 12,150 | 9.606 | 0,714 (0,669–0,766) | 0,980 (0,973–0,987) | 0,089 (0,068–0,110) | 4 |
| CPSC 2018 | 2.398 (1.087 / 818 / 493) | 4.675 / 500 = 9,350 | 6.515 | 0,743 (0,689–0,803) | 0,926 (0,911–0,943) | 0,064 (0,046–0,084) | 2 |
| CPSC-Extra | 574 (78 / 4 / 492) | 3.178 / 500 = 6,356 | 3.209 | 0,421 (0,321–0,586) | 0,949 (0,897–0,987) | 0,032 (0,016–0,049) | 3 |
| **4 kaynak birlikte** | 9.797 (3.497 / 4.320 / 1.980) | — | 29.326 | 0,661 (0,625–0,700) | 0,929 (0,921–0,937) | 0,064 (0,054–0,075) | 6 |

Kaynak: `phase_xxxiii/results/mixture_results.csv` (analiz "Karışım — birincil"); GA burada katmanlı bootstrap (2.000 tekrar), Wilson değildir.

Ağırlıklar nasıl hesaplandı: AF ve sinüs kayıtlarının hepsi alındı, ağırlıkları 1. Diğer ritimlerden kaynak başına 500 kayıt çekildi; her biri "uygun diğer ritim sayısı / 500" kadar sayılır. Formül: ağırlıklı FP = sinüs FP + ağırlık × diğer ritim FP. Örnek CPSC 2018: 3 + 9,350 × 37 = 348,95. Toplam: ağırlıklı FP 1663,4, ağırlıklı TN 24165,2; Precision = 3.247 / (3.247 + 1663,4) = 0,661; FPR = 1663,4 / 25828,6 = 0,064. Kural: `phase_xxxiii/config/protocol_af_b.md` satır 106; ağırlıklar: `phase_xxxiii/01_data_flow.md` satır 70. Karışım hastane arşivi oranlarını yansıtır, toplumdaki AF sıklığını değil.

Atriyal flutter (AFL) bu üç senaryonun hiçbirinde yoktur. AFL kayıtlarında model 420/651 kez "AF" dedi (`phase_xxxiii/results/afl_results.csv`, Havuz); AFL negatif sayılırsa karışım Precision 0,609, FPR 0,079 olur.

### 1.3 9.797 mi, 8.574 mü?

İki sayı da doğru, farklı şeyleri sayar. **Karışım sonucunun kayıt sayısı 9.797'dir.**

| sayı | anlamı | kaynak |
|---|---|---|
| **9.797** | karışım analizine giren kayıt: 3.497 AF + 4.320 sinüs + 1.980 diğer ritim | `mixture_results.csv` satır 6; `phase_xxxiii/02_results.md` satır 144 |
| 8.574 | Phase XXXIII'te **yeni işlenen** kayıt: 5.940 AF/sinüs + 1.983 diğer ritim + 651 AFL | `phase_xxxiii/PHASE_XXXIII_REPORT.md` satır 8; `phase_xxxiii/results/flow_dedup33.json` (processing_n) |

Bağlantı: 1.882 (Phase XXIX) + 8.574 − 651 (AFL karışımda yok) − 8 (öznitelik hattı başarısız) = 9.797. Önceki metinde 8.574, analiz edilen kayıt sayısı gibi yazıldıysa yanlıştır.

### 1.4 PTB-XL+ öznitelikleri ile kilitli ECGdeli hattının uyumu (100 kayıt)

| ölçüt | sonuç | kaynak |
|---|---|---|
| karar uyumu | 99/100 = 0,990 (0,946–0,998) | `phase_xxviii/results/tol100_model_agreement.csv` satır 17 |
| karar uyumu, AF kayıtları | 50/50 = 1,000 (0,929–1,000) | `phase_xxviii/results/tol100_model_agreement.csv` satır 18 |
| karar uyumu, sinüs kayıtları | 49/50 = 0,980 (0,895–0,996) | `phase_xxviii/results/tol100_model_agreement.csv` satır 19 |
| QT aralığı ±2 ms içinde | 8/100 = 0,080 (0,041–0,150) | `phase_xxviii/02_tolerance_validation.md` satır 69; `phase_xxviii/results/tol100_feature_parity.csv` |
| QT değişkenliği (IQR) ±2 ms içinde | 3/100 = 0,030 (0,010–0,085) | `phase_xxviii/02_tolerance_validation.md` satır 70 |

Anlamı: QT değerleri iki hatta çoğunlukla aynı çıkmaz, ama karar 100 kayıttan 99'unda aynıdır. Yalnız QT özellikleri değiştirildiğinde karar 2/100 kayıtta değişti. Önceden konan %98 ölçütünü nokta tahmini karşılar, GA alt sınırı (0,946) karşılamaz. 100 kayıt eğitim/doğrulama hastalarındandır; bu bir dış doğrulama değildir.

### 1.5 Veri sızıntısı kontrolleri

| kontrol | sonuç | kaynak | sınır |
|---|---|---|---|
| PTB-XL `patient_id` ayrımı | eğitim 8.839 / doğrulama 1.614 / test 1.572; kümeler arası ortak hasta 0; hasta başına tek EKG | `phase_xlvi/results/af_split_check.json` | yalnız PTB-XL için |
| Challenge içi tekrarlar | **246 kayıt çıkarıldı**: Phase XXIX'te 226 kopya + Phase XXXIII'te 20 (bunların 2'si etiketi çelişen gruptan, 3'ü Phase XXIX kaydının kopyası) | `phase_xxix/results/flow_dedup.json` (dup_removed), `phase_xxxiii/results/flow_dedup33.json` (dup_status) | yalnız birebir aynı sinyal |
| PTB-XL ve Challenge arasında sinyal karşılaştırması | 103 PTB-XL kaydı, 10.727 Challenge kaydı: eşleşme 0 | `phase_xlix/results/af_overlap_check.json` (C_signal_hash) | **kısmi**: PTB-XL'in 21.799 kaydından 103'ü |
| Challenge kimlik öneki | kullanılan 10.456 kayıtta PTB-XL önekli kayıt 0 | aynı dosya (A_identifier) | ad düzeyinde |

Challenge kayıtlarında **hasta kimliği yoktur**. Aynı kişinin farklı kayıtları tespit edilemez; dış doğrulama için "hasta düzeyinde ayrık" denemez.

Eski dosyada tutarsızlık: `phase_xxxiii/01_data_flow.md` satır 36 toplam 447 yazar. Akışın aritmetiği (AF+sinüs 8.059 − 11 sinyal hatası − kopya = 7.822) 226 verir ve Phase XXIX belgesi de 226 der. 447 = 226 kayıt + 221 kopya grubu; iki sayı toplanmış görünüyor. Raporda 226 kullanılmalı. Analiz sayıları etkilenmez; eski dosya değiştirilmedi.

## 2. Karaciğer fibrozisi — `fibrosis_final` (CatBoost), eşik 0,061497

### 2.1 İç test karışıklık matrisi (NHANES 2021–2023, hedef: karaciğer sertliği LSM ≥ 8 kPa)

| | fibrozis (gerçek) | fibrozis yok (gerçek) | toplam |
|---|---|---|---|
| eşik üstü | TP 451 | FP 1.430 | 1.881 |
| eşik altı | FN 136 | TN 2.697 | 2.833 |
| toplam | 587 | 4.127 | 4.714 |

| ölçüt | pay / payda | değer (Wilson %95 GA) |
|---|---|---|
| Precision | 451 / 1.881 (eşik üstü kişiler/kayıtlar) | 0,240 (0,221–0,260) |
| Recall | 451 / 587 (gerçek fibrozis) | 0,768 (0,733–0,801) |
| FPR | 1.430 / 4.127 (gerçek fibrozis yok) | 0,346 (0,332–0,361) |
| NPV | 2.697 / 2.833 (eşik altı kişiler/kayıtlar) | 0,952 (0,943–0,959) |

AUC 0,794 (bootstrap GA 0,773–0,813; `phase_xxxi/04_fibrosis_test.md` satır 9). Kaynak: `phase_xxxi/results/fibrosis_test_results.csv` satır 2.

**Test kişileri daha önce başka bir hedef için kullanılmıştı** (karaciğer yağlanması, CAP). Fibrozis etiketi ilk kez açıldı, ama test "hiç görülmemiş kişiler" diye anlatılamaz. Kaynak: `phase_xxxi/04_fibrosis_test.md` satır 3. Dış doğrulama yoktur.

### 2.2 FIB-4 ve NFS ile karşılaştırma (aynı 4.714 kişi)

| yöntem | eşik | eşik nasıl belirlendi | yönlendirilen | yakalanan / 587 | Recall | Precision | FPR | kaynak |
|---|---|---|---|---|---|---|---|---|
| CatBoost | 0,061497 | geliştirme verisinde kilitlendi | 1.881 | 451 | 0,768 (0,733–0,801) | 0,240 (0,221–0,260) | 0,346 (0,332–0,361) | `phase_xxxi/results/fibrosis_test_results.csv` satır 2 |
| FIB-4 | 0,774 | **testte sonradan eşlendi** (modelle eşit Recall) | 3.155 | 451 | 0,768 (0,733–0,801) | 0,143 (0,131–0,156) | 0,655 (0,641–0,670) | `phase_xlvi/results/reference_score_analysis.csv` satır 3 |
| FIB-4 | 1,30 | standart (Shah 2009) | 1.550 | 262 | 0,446 (0,407–0,487) | 0,169 (0,151–0,189) | 0,312 (0,298–0,326) | `phase_xxxi/results/fibrosis_test_results.csv` satır 10 |
| NFS | −1,69 | **testte sonradan eşlendi** (modelle eşit Recall) | 2.497 | 451 | 0,768 (0,733–0,801) | 0,181 (0,166–0,196) | 0,496 (0,481–0,511) | `phase_xlvi/results/reference_score_analysis.csv` satır 13 |
| NFS | −1,455 | standart alt eşik (Angulo 2007) | 2.198 | 414 | 0,705 (0,667–0,741) | 0,188 (0,173–0,205) | 0,432 (0,417–0,447) | `phase_xxxi/results/fibrosis_test_results.csv` satır 13 |

Yönlendirilen = eşik üstü kişi (TP + FP). 0,774 ve −1,69 test sonuçlarına bakılarak seçildi; yalnız "aynı sayıda hastayı yakalamak için kaç kişi yönlendirilirdi" sorusunu yanıtlar, önerilen eşik değildir. Bu iki satır post-hoc tanımlayıcıdır (`phase_xlvi/01_reference_score_analysis.md` satır 3). FIB-4 ve NFS biyopside ilerlemiş fibrozis için geliştirildi; buradaki hedef LSM ≥ 8 kPa olduğundan karşılaştırma onların lehine değildir.

### 2.3 McNemar testi neyi karşılaştırıyor?

Aynı kişilerde iki yöntemin kararını karşılaştırır. Eşit Recall'da pozitiflerdeki fark tasarım gereği sıfırdır. **Anlamlı olan test, fibrozisi olmayan 4.127 kişideki yanlış pozitif farkıdır.**

| karşılaştırma (eşit Recall) | grup | yalnız model eşik üstü (b) | yalnız referans eşik üstü (c) | p (kesin, iki yönlü) | kaynak |
|---|---|---|---|---|---|
| model ve FIB-4 (0,774) | **fibrozis yok (4.127)** | 357 | 1.631 | < 0,0001 | `phase_xlvi/results/reference_score_analysis.csv` satır 4 |
| model ve FIB-4 (0,774) | fibrozis var (587) | 95 | 95 | 1,000 | `phase_xlvi/results/reference_score_analysis.csv` satır 4 |
| model ve NFS (−1,69) | **fibrozis yok (4.127)** | 359 | 975 | < 0,0001 | `phase_xlvi/results/reference_score_analysis.csv` satır 14 |
| model ve NFS (−1,69) | fibrozis var (587) | 71 | 71 | 1,000 | `phase_xlvi/results/reference_score_analysis.csv` satır 14 |

Denetim: c − b, yanlış pozitif farkına eşittir. FIB-4: 1.631 − 357 = 1.274 = 2.704 − 1.430. NFS: 975 − 359 = 616 = 2.046 − 1.430.

## 3. Osteoporoz — `osteo_final`, eşik 0,0603

### 3.1 Zamansal test (NHANES 2017–2018, 2.275 kişi, ≥ 50 yaş)

| grup | n | TP | FN | FP | TN | Recall | Precision | FPR | kaynak |
|---|---|---|---|---|---|---|---|---|---|
| genel | 2.275 | 128 | 36 | 486 | 1.625 | 128/164 = 0,780 (0,711–0,837) | 128/614 = 0,208 (0,178–0,242) | 486/2.111 = 0,230 (0,213–0,249) | `phase_xxx/results/osteo_test_results.csv` satır 2 |
| kadın | 1.082 | 113 | 20 | 368 | 581 | 113/133 = 0,850 (0,779–0,900) | 113/481 = 0,235 (0,199–0,275) | 368/949 = 0,388 (0,357–0,419) | `phase_xxx/results/osteo_test_results.csv` satır 3 |
| erkek | 1.193 | 15 | 16 | 118 | 1.044 | 15/31 = 0,484 (0,320–0,652) | 15/133 = 0,113 (0,070–0,178) | 118/1.162 = 0,102 (0,085–0,120) | `phase_xxx/results/osteo_test_results.csv` satır 4 |

**Doğrulandı: kadınlarda 113/133, erkeklerde 15/31.**

### 3.2 Aynı Recall'da yönlendirilen kişi: model ve OST

| grup | Recall | model: yönlendirilen (FP) | OST: yönlendirilen (FP) | McNemar, osteoporozu olmayanlar (b / c) | kaynak |
|---|---|---|---|---|---|
| erkek | 0,484 | 133 (118) | 92 (77) | 41 / 0, p < 0,0001 | `phase_xlvi/results/reference_score_analysis.csv` satır 78–80 |
| kadın | 0,850 | 481 (368) | 517 (404) | 32 / 68, p 0,0004 | `phase_xlvi/results/reference_score_analysis.csv` satır 68–70 |

Erkeklerde **OST daha az kişi yönlendirdi: model 133, OST 92** (aynı 15 hasta sayısı). Kadınlarda model biraz daha az yönlendirdi (481 / 517). OST eşiği testte sonradan eşlendi (post-hoc tanımlayıcı). ΔAUC erkek +0,015 (−0,008–0,044), kadın +0,015 (0,002–0,029): `phase_xlvi/01_reference_score_analysis.md` satır 224 ve bir üst satır. Erkekte üstünlük gösterilemedi.

### 3.3 %85 Recall hedefi

Eşik, geliştirme verisinde Recall ≥ 0,85 sağlayan en yüksek değer olarak seçildi (`phase_xxx/config/protocol_osteo.md` satır 49). Geliştirmede Recall 0,852 (`phase_xxx/PHASE_XXX_REPORT.md` satır 18). **Testte 0,780 (128/164; 0,711–0,837): hedef tutmadı** (`phase_xxx/PHASE_XXX_REPORT.md` satır 10).

Uygulama notu için düzeltme: model "kadınlarda geliştirilip doğrulandı" ifadesi kaynaklarla uyuşmuyor. Geliştirme verisinde 4.174 kadın ve 4.461 erkek vardı; osteoporozu olan 566 kişinin 455'i kadın, 111'i erkekti (`phase_xxx/results/osteo_dev_summary.json`, ekler.by_sex).

## 4. Literatür

**Raporun 3. sayfası projede yok** (Word/PDF/LaTeX dosyası BULUNAMADI). Bu yüzden rapordaki AF ve fibrozis literatür sayıları tek tek eşleştirilemedi: **BULUNAMADI**. Aşağıda, projede kaydı bulunan yayınların özetinden doğrudan okunan sayılar var; rapordaki cümleler bunlarla karşılaştırılabilir. Tam metin okunmadı, tablo numarası verilemez.

| yayın | yer | sayı | kaynak dosya |
|---|---|---|---|
| Shah AG ve ark., Clin Gastroenterol Hepatol 2009; 1104–1112; doi:10.1016/j.cgh.2009.05.033 | özet | 541 NAFLD'li erişkin (ABD ulusal veri tabanı) | `phase_xlvi/data/refs/shah2009.json` |
| Shah AG ve ark., Clin Gastroenterol Hepatol 2009; 1104–1112; doi:10.1016/j.cgh.2009.05.033 | özet | FIB-4 AUROC 0,802 (0,758–0,847), ilerlemiş fibrozis | `phase_xlvi/data/refs/shah2009.json` |
| Shah AG ve ark., Clin Gastroenterol Hepatol 2009; 1104–1112; doi:10.1016/j.cgh.2009.05.033 | özet | NFS AUROC 0,768 (0,720–0,816) | `phase_xlvi/data/refs/shah2009.json` |
| Shah AG ve ark., Clin Gastroenterol Hepatol 2009; 1104–1112; doi:10.1016/j.cgh.2009.05.033 | özet | FIB-4 ≤ 1,30: NPV %90 | `phase_xlvi/data/refs/shah2009.json` |
| Shah AG ve ark., Clin Gastroenterol Hepatol 2009; 1104–1112; doi:10.1016/j.cgh.2009.05.033 | özet | FIB-4 ≥ 2,67: PPV %80 | `phase_xlvi/data/refs/shah2009.json` |
| Angulo P ve ark., Hepatology 2007; 45(4):846–854; doi:10.1002/hep.21496 | özet | 733 NAFLD hastası (480 geliştirme, 253 doğrulama) | `phase_xlvi/data/refs/angulo2007.json` |
| Angulo P ve ark., Hepatology 2007; 45(4):846–854; doi:10.1002/hep.21496 | özet | NFS AUC 0,88 (geliştirme) ve 0,82 (doğrulama) | `phase_xlvi/data/refs/angulo2007.json` |
| Angulo P ve ark., Hepatology 2007; 45(4):846–854; doi:10.1002/hep.21496 | özet | −1,455 altı: NPV %93 ve %88 | `phase_xlvi/data/refs/angulo2007.json` |
| Angulo P ve ark., Hepatology 2007; 45(4):846–854; doi:10.1002/hep.21496 | özet | 0,676 üstü: PPV %90 ve %82 | `phase_xlvi/data/refs/angulo2007.json` |
| Sterling RK ve ark., Hepatology 2006; 43(6):1317–1325; doi:10.1002/hep.21178 | özet | 832 HIV/HCV hastası, biyopsi | `phase_xlvi/data/refs/sterling2006.json` |
| Sterling RK ve ark., Hepatology 2006; 43(6):1317–1325; doi:10.1002/hep.21178 | özet | FIB-4 AUROC 0,765 (Ishak 4–6) | `phase_xlvi/data/refs/sterling2006.json` |
| Sterling RK ve ark., Hepatology 2006; 43(6):1317–1325; doi:10.1002/hep.21178 | özet | < 1,45: NPV %90, duyarlılık %70 | `phase_xlvi/data/refs/sterling2006.json` |
| Sterling RK ve ark., Hepatology 2006; 43(6):1317–1325; doi:10.1002/hep.21178 | özet | > 3,25: PPV %65, özgüllük %97 | `phase_xlvi/data/refs/sterling2006.json` |
| AF: EKG ile AF sınıflama performansı yayınları | — | **BULUNAMADI** (proje dosyalarında performans sayısı doğrulanmış AF yayını yok) | `phase_xlix/results/references_found.csv` |

Bu yayınların hedefi biyopside ilerlemiş fibrozistir; projenin hedefi LSM ≥ 8 kPa'dır. AUC değerleri doğrudan kıyaslanamaz. Eşleştirme için raporun 3. sayfası gerekir.

## 5. Mimari diyagram (sadeleştirilmiş)

Kaynak: `app/docs/architecture.md` bölüm 1–4; asistan için `phase_xlviii/PHASE_XLVIII_REPORT.md` ve `app/backend/config/assistant_config.json`.

```mermaid
flowchart LR
  UI["React arayüzü<br/>(tarayıcı)"] --> API["FastAPI sunucusu<br/>(yalnız bu bilgisayar)"]
  API -->|form| REG["Model kaydı<br/>dosyalar SHA256 ile doğrulanır"]
  REG --> ELIG["Uygunluk katmanı<br/>eksik bilgi / kapsam dışı / çalışabilir"]
  ELIG --> MOD["Donmuş modeller<br/>eşik üstü / eşik altı"]
  API -->|EKG kaydı| ECG["Octave + ECGdeli<br/>ilk 10 saniye, 10 öznitelik"]
  ECG -->|sinyal uygunsa| MOD
  API -->|soru| AS["Açıklama asistanı<br/>acil durum ve ret filtreleri"]
  AS --> RAG["Bilgi tabanında arama (RAG)"]
  RAG --> OLL["Ollama<br/>yerel dil modeli"]
  MOD --> UI
  OLL --> UI
```

Not: SHA256 doğrulaması sunucu açılışında bir kez yapılır; her istekte değil. Asistan kapalıyken form ve EKG yolu çalışır (Phase LI, E4).
