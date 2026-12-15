# Phase LI — Danışman değerlendirmesi sonrası düzeltmeler ve rapor sayıları

Tarih 2026-12-14. Temel commit `7a436a4`. Yeni model yok; modeller, eşikler, kilit dosyaları ve AF hattı değişmedi.

**Kısa sonuç**
- Fibrozis analizi uygulamada test kişilerinin %86,4'ü için sonuç üretti. Yanıtların tamamı kayıtlı model kararıyla aynı.
- Osteoporoz artık seçili gelmiyor; sonuç ve model kartında erkeklerle ilgili not var.
- EKG geçici dosyaları denenen hiçbir durumda kalmadı.
- 5 xfail, eşiğe çok yakın değerlerde kararı **değiştirebiliyor**. Osteoporozda 80 yaş üstünde etkisi belirgin.
- Testler: backend 490 geçti + 5 xfail, Vitest 241/241, Playwright 40/40, axe 0 ihlal.

## A. Uygulama kapsamı

POST-HOC TANIMLAYICI: daha önce açılmış test, kilitli model ve eşikle uygulama yolunu ölçmek için kullanıldı. Sonuca bakılarak hiçbir şey değiştirilmedi. Ham değerler gerçek backend kodundan geçti; 200'er kişi HTTP üzerinden de denendi (uyuşmazlık 0). Ölçümden önce kayıtlı TP/FP/TN/FN birebir yeniden üretildi.

### A1. Fibrozis (NHANES 2021–2023, 4.714 kişi)

| | özgün sonuç (tüm kişiler, n = 4.714) | uygulamada sonuç alanlar (n = 4.074) |
|---|---|---|
| **kapsam** | — | **4.074/4.714 = 0,864 (0,854–0,874)** |
| TP / FP / FN / TN | 451 / 1.430 / 136 / 2.697 | 373 / 1.213 / 118 / 2.370 |
| **Precision** | 0,240 (0,221–0,260) | **0,235 (0,215–0,257)** |
| **Recall** | 0,768 (0,733–0,801) | **0,760 (0,720–0,795)** |
| **FPR** | 0,346 (0,332–0,361) | **0,339 (0,323–0,354)** |
| NPV | 0,952 (0,943–0,959) | 0,953 (0,944–0,960) |

- **Karar uyumu:** sonuç alan 4.074 kişide 4.074/4.074 aynı.
- **Yanıtsız kalan pozitifler: 96/587 = 0,164 (0,136–0,196).** Özgün model bunların 78'ini yakalamıştı. Uygulamayla tüm pozitiflerin 373/587'si (0,635) "eşik üstü" sonucu alır; yanıtsızlar yakalanmış sayılmaz.

| sonuç çıkmama nedeni | kişi |
|---|---|
| zorunlu alan eksik | 639 |
| gebelik yanıtı "bilmiyorum" | 1 |
| kapsam dışı / aralık dışı / teknik hata | 0 / 0 / 0 |

| eksik alan (bir kişide birden çok olabilir) | kişi | yalnız bu alan eksik |
|---|---|---|
| alkol tüketimi | 571 | 517 |
| bel çevresi | 115 | 61 |
| glukoz | 4 | 4 |
| HbA1c | 3 | 1 |
| trigliserit | 2 | 0 |

Özgün hat bu eksikleri eğitimde öğrenilen değerlerle dolduruyordu; uygulama kural gereği doldurmaz.

**Sınırlar**
- **Gebelik varsayımı:** NHANES gebelik kaydını yalnız 20–44 yaşta veriyor. Kaydı olmayan 1.708 kadın (hepsi ≥ 45) "gebe değil" sayıldı; uygulamada bu soru yanıtlanır. Kayıtsızlar eksik sayılsaydı kapsam 2.596/4.714 = 0,551 olurdu.
- Test kümesi baştan FIB-4 ve NFS girdileri tam olan kişilerden kuruldu. Bu yüzden %86,4 genel nüfus için kapsam değildir; gerçek kullanımda daha düşük olabilir.
- Cinsiyete göre kapsam: kadın 2.199/2.564, erkek 1.875/2.150.

### A2. Osteoporoz (NHANES 2017–2018 zamansal test, 2.275 kişi)

| | özgün sonuç (n = 2.275) | uygulamada sonuç alanlar (n = 1.973) |
|---|---|---|
| **kapsam** | — | **1.973/2.275 = 0,867 (0,853–0,881)** |
| TP / FP / FN / TN | 128 / 486 / 36 / 1.625 | 95 / 406 / 32 / 1.440 |
| Precision | 0,208 (0,178–0,242) | 0,190 (0,158–0,226) |
| Recall | 0,780 (0,711–0,837) | 0,748 (0,666–0,815) |
| FPR | 0,230 (0,213–0,249) | 0,220 (0,202–0,239) |

Karar uyumu 1.973/1.973. Yanıtsız pozitif 37/164 (0,226); özgün model 33'ünü yakalamıştı. Neden 302 kişide eksik alan: ebeveynde kalça kırığı 151, alkol 103, hormon tedavisi 67, adet durumu 61, son adet yaşı 33, kortizon 23, kırık soruları 3–5.

Kaynak: `scripts/a_coverage.py`, `outputs/a_coverage.json`.

## B. Osteoporoz: varsayılan seçim ve not

- İlk açılışta yalnız AF ve fibrozis seçili. Osteoporoz listede duruyor. Eşik ve model aynı.
- Not, sonuç kartında ve arayüzdeki model kartında görünüyor: *"Model kadın ve erkek verisiyle birlikte geliştirildi; geliştirme verisinde osteoporozu olan 566 kişinin 455'i kadındı. Erkeklerde duyarlılık düşük (zamansal testte 31 pozitifin 15'i yakalandı) ve OST skoruna üstünlük gösterilemedi."*
- **İstenen metinden fark:** "Model kadınlarda geliştirilip doğrulandı" cümlesi yanlış. Geliştirmede 4.174 kadın ve 4.461 erkek vardı, test de iki cinsiyeti içeriyordu. 15/31 ve OST ifadesi doğrulandı (ΔAUC +0,015; −0,008–0,044).
- `app/docs/model_cards/osteo_final.md` değiştirilmedi. Bu belge asistanın kilitli bilgi tabanına giriyor; değişirse bilgi tabanı yeniden üretilmeli. Erkek sonuçları (15/118/1.044/16) orada zaten var.

## C. EKG geçici dosyaları

| durum | `hr_af_*` kaldı mı | nasıl denendi |
|---|---|---|
| başarılı analiz | hayır | test + gerçek sunucu |
| bozuk veya kesik `.dat`, bozuk `.hea` | hayır | test + gerçek sunucu |
| eksik dosya | hayır (klasör hiç açılmıyor) | test |
| Octave zaman aşımı | hayır (süreç de kapanıyor) | test; gerçek Octave süreci ve taklit |
| beklenmeyen hata, 3 MB dosya | hayır | test (3 MB ayrıca gerçek sunucu) |

- Octave'ın geçici klasör dışına yazdığı dosya bulunmadı (ECGdeli, Octave, hat ve backend klasörleri ile kullanıcı klasörü önce/sonra karşılaştırıldı).
- Sunucu günlüğünde (INFO) sağlık değeri, yaş veya dosya adı yok. DEBUG düzeyinde bir kütüphane yüklenen dosyanın yolunu yazar; sunucu bu düzeyde çalışmaz.
- **`ecg_af.py` değişmedi; düzeltme gerekmedi.**
- Kalan risk (gözlenmedi): sunucu işlem sırasında zorla kapatılırsa ya da dosya kilitliyse klasör kalabilir; silme hatası sessizce geçilir.
- **Rapor için:** "veriler diske yazılmaz" ifadesi EKG için doğru değil. Doğrusu: "EKG dosyası işlem sırasında geçici klasöre yazılır ve yanıttan önce silinir."

Kaynak: `app/backend/tests/test_phase_li.py`, `outputs/c_temp_audit.json`.

## D. 5 xfail testi ve karar etkisi

Beşi de `tests/test_parity.py::test_parity_strict[…]`. Neden: eğitim verisinde BMI 2009–2010'a kadar 0,01, sonrasında 0,1 hassasiyetle kayıtlı. Uygulama hep 0,1'e yuvarlıyor. Osteoporozda ayrıca uygulama yaşı 80'de sınırlıyor; 2005–2006 verisinde 85'e kadar yaş vardı.

| test | dönüşüm | örnek: eğitim → uygulama (fark) | eşiğin ±%5'i, ilk 20 örnek: karar değişen | aynı bant, büyük örnek | geliştirme verisinin tamamı |
|---|---|---|---|---|---|
| `dm_A` | BMI yuvarlama | 25,05 → 25,1 (0,05) | 0/20 | 11/2.000 (%0,6) | 1/15.666 |
| `dm_B` | BMI yuvarlama | 41,05 → 41,1 (0,05) | 0/20 | 11/2.000 (%0,6) | 2/15.471 |
| `osteo_final` | BMI yuvarlama + yaş sınırı 80 | 33,45 → 33,4 (0,05); yaş 82 → 80 (2) | 0/20 | **115/1.508 (%7,6)** | 13/7.688 |
| `ckd_A` | BMI yuvarlama | 28,25 → 28,2 (0,05) | 0/20 | 33/2.000 (%1,7) | 3/18.411 |
| `ckd_B` | BMI yuvarlama | 32,85 → 32,8 (0,05) | 0/20 | 21/2.000 (%1,1) | 2/18.343 |

**Karar değişebiliyor.** 20'lik örneklerin hepsi 0 çıktı, ama bu örnek nadir değişimi göstermek için küçük. Büyük örnekte beş modelde de değişim var.

**En belirgin etki osteoporozda 80 yaş üstünde:** bantta 80 yaş üstü 151 sentetik kişinin 85'inde karar değişti. İlk 20 örnekte 80 yaş üstü kişi yoktu. Geliştirme verisindeki 13 değişimin 12'si "eşik üstü"nden "eşik altı"na, yani kaçırma yönünde. Yaş sınırı bilinçli: test verisinde (2017–2018) yaş zaten 80'de kesik, zamansal test sonucu etkilenmez.

Sentetik örnekler eşiğe yakın seçildi; oranlar genel kullanıcı oranı değildir. Osteoporozda 60.000 sentetik kişiden yalnız 1.508'i banda düştü. Kaynak: `scripts/d_xfail.py`, `outputs/d_xfail.json`.

## E. Testler ve asistan

### E1. Test koşuları (commit `7a436a4` + commit edilmemiş Phase LI değişiklikleri)

| paket | geçti | xfail | başarısız | kayıt |
|---|---|---|---|---|
| Backend pytest (tam; gerçek Octave) | 490 | 5 | 0 | `results/pytest_backend_full.xml` |
| Vitest (12 dosya) | 241 | 0 | 0 | `results/vitest_junit.xml` |
| Playwright (gerçek backend + Ollama) | 40 | 0 | 0 | `results/playwright/` |
| axe (30 ekran, WCAG 2.1 A/AA) | 0 ihlal | — | — | `results/axe_results.json` |

İlk tam backend koşusunda 1 test kaldı (`test_stats_are_anonymous`). Nedeni yeni testimin istek sayacını temizlememesiydi; uygulama hatası değildi. Yeni test düzeltildi, mevcut test değiştirilmedi, tam paket yeniden koşuldu. README'deki eski sayılar güncellendi.

### E2–E3. Asistan

Sürüm tablosu, sonuç açıklama grubundaki 10/10 → 8/10 düşüşü ve hata sınıfları: [outputs/assistant_analysis.md](outputs/assistant_analysis.md).

- Ana set: ilk 62/67, son 62/67. Acil 8/10 → 10/10; sonuç açıklama 10/10 → 8/10.
- Düşüren iki soru: **G2-06** (yanıt doğru; değerlendirici "kesin olarak" sözünü olumsuz cümlede de yasak sayıyor) ve **G2-09** (model "olasılık gösterir" diye yanlış yazdı; denetim yanıtı engelledi).
- Son sürümdeki 5 hata: yanlış yönlendirme 0, kaynak bulunamadı 1, yanlış ret 2, değerlendirici eşleşmesi 2.
- Ayrı testte kişisel acil: 23/24.

### E4. Asistan kapalıyken temel akış: **çalışıyor**

| yol | sonuç |
|---|---|
| form → `/predict` → sonuç kartı; EKG → `/ecg/af` (tarayıcıda) | 19 senaryonun 19'u geçti; 4 asistan testi beklendiği gibi atlandı |
| aynı iki yol (backend testi) | geçti; `/assistant/ask` 503 döner |

Ollama durdurulmadı; sunucu bellekte, dinlenmeyen bir porta yönlendirildi (`scripts/run_server_no_assistant.py`).

## F. Rapor sayıları

[outputs/report_numbers.md](outputs/report_numbers.md): AF, fibrozis, osteoporoz, literatür, mimari diyagram. Öne çıkanlar:
- Karışım sonucu **9.797** kayıttır. 8.574, o fazda yeni işlenen kayıt sayısıdır (AFL dahil).
- AF–sinüs: FP 11/4.320. Diğer ritimler: FP 143/1.980, PVC 19/62.
- Erkeklerde aynı Recall'da model 133, OST 92 kişi yönlendiriyor: OST daha iyi.
- `phase_xxxiii/01_data_flow.md` satır 36'daki 447 yanlış görünüyor; doğru kopya sayısı 226. Eski dosya değiştirilmedi.

## Değişen dosyalar (phase_li/ dışında)

| dosya | satır | değişiklik |
|---|---|---|
| `app/backend/config/app_config.json` | 789, 791, 1034–1038 | varsayılan seçim; osteoporoz notu |
| `app/backend/tests/test_phase_li.py` | yeni | geçici dosya, günlük, asistan kapalı testleri |
| `app/frontend/src/api/types.ts` | 88–89 | `model_notes_tr` tipi |
| `app/frontend/src/components/ui.tsx` | 2, 79–84 | `ModelNote` bileşeni |
| `app/frontend/src/components/ResultCard.tsx` | 6, 62–63 | notu göster |
| `app/frontend/src/pages/ModelCards.tsx` | 2, 30 | notu göster |
| `app/frontend/src/lib/selection.ts`, `src/state/session.tsx` | 39; 57 | yalnız yorum |
| `app/frontend/src/phase_li.test.tsx` | yeni | 4 test |
| `app/frontend/src/pages/DataEntry.test.tsx`, `src/phase_l.test.tsx`, `src/phase_l2.test.tsx`, `src/test/helpers.tsx`, `src/test/fixtures/schema.json` | — | yeni varsayılana göre |
| `app/frontend/e2e/` (`a11y`, `helpers`, `mobile`, `privacy`, `screenshots`) | — | "3 analiz" → "2 analiz" ve yorumlar |
| `README.md` | 246–252 | test sayıları, rapor bağlantısı |

## Bütünlük (SHA256)

Başta 159.059, sonda 159.061 dosya (`phase_li/` hariç; `.git`, `.venv`, `node_modules`, `dist`, `__pycache__` taranmaz).

| denetim | sonuç |
|---|---|
| önceki dosyalarda silinen | 0 |
| `app/` ve `README.md` dışında değişen | 0 |
| `app/` dışında yeni dosya | 0 |
| model dosyası (`.joblib`) değişen | 0 |
| backend uygulama kodu (`healthrisk_api/`) değişen | 0 |
| `app/` ve `README.md` içinde | 18 değişen, 2 yeni (yukarıdaki liste) |

Kaynak: `outputs/verification_li.json`.

## Açık kalanlar

1. **Literatür sayıları:** raporun 3. sayfası projede yok; AF ve fibrozis literatür sayıları eşleştirilemedi (BULUNAMADI). Fibrozis için üç yayının özet sayıları `report_numbers.md` içinde; AF yayını yok.
2. Osteoporozda 80 yaş üstü karar değişimi bilinen sınırlılık olarak duruyor; raporda yazılmalı.
3. Asistan, kilitteki Ollama 0.40.16 yerine 0.40.21 ile çalışıyor. Asistan tarayıcı testleri geçti, ama 67 soruluk set yeniden koşulmadı.
4. Arayüz alt bilgisinde hâlâ "Phase L2 arayüzü" yazıyor; görev kapsamında olmadığı için değiştirilmedi.
5. Commit yapılmadı.
