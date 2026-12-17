# Phase LII: RR+QRS deneyi, LSM terminolojisi, son sürümde tam test koşusu ve canlı demo provası

Tarih: 2026-12-17. Bu fazın bütün çıktıları `phase_lii/` altında. Uygulamada (app/) yalnız B bölümündeki metin değişiklikleri ve bunlara bağlı testler değişti.
AF modeli (`af_S4_DEVICE`), eşiği (0,2360882763700418), AF-ECGDELI-OCTAVE-v1 hattı, registry, kilitler ve önceki faz dosyaları değişmedi (SHA256: bölüm E).
`clinical_probability_eligibility=false`. Model olasılıkları klinik olasılık değildir.

## A. RR+QRS küçük AF modeli (yalnız araştırma çıktısı)

Protokol sonuç verisi açılmadan yazıldı ve kilitlendi: `config/protocol_a_rrqrs.md`, SHA256 `77f30112…4a15` (`config/protocol_a_rrqrs.sha256`).
Küçük model uygulamaya eklenmedi ve registry'ye yazılmadı. Tam model değişmedi.

### A1. Tam modelin geliştirme ayarları (kaynaklarıyla)

| Öğe | Değer | Kaynak |
|---|---|---|
| Popülasyon | PTB-XL 1.0.3, hasta başına en erken `ecg_id`, insan doğrulamalı AFIB xor SR, yaş ≥ 18 | `All_Disease_Improvement_Phase21/src/preprocessing/prepare.py` `af()` satır 124–129 |
| Bölmeler | `strat_fold` 1–8 = fit (8.839 kişi, 560 AF), 9 = validation (1.614, 117 AF), 10 = test (1.572, 114 AF). `person_id = group_id = PTB_<patient_id>`; bölmeler kişi düzeyinde ayrık. | aynı satırlar; `config/af_splits.json` |
| Algoritma | LightGBM. Ön işleme: median imputer → cinsiyet ordinal → median imputer + StandardScaler / cinsiyet one-hot. Sarmalayıcı `CalibratedResearchModel(method='raw')` (kalibrasyon yok). | `src/training/run.py` `pipeline()`; `src/common.py` |
| Hiperparametreler | n_estimators 410, num_leaves 19, max_depth 5, min_child_samples 27, learning_rate 0,05182, colsample_bytree 0,71955, subsample 0,86456 (subsample_freq 0, yani etkisiz), reg_alpha 0,01325, reg_lambda 6,35593, random_state 20261111 | `models/af_S4_DEVICE.json` `params` ve `actual_estimator_parameters` |
| Aday CV | StratifiedGroupKFold(3, shuffle, seed 20261111), grup = kişi, fit bölmesinde; AP ile | `run.py` `cv()` |
| Eşik kuralı | Fit bölmesinde eğitilen modelin validation tahminlerinde, P ≥ 0,70 & R ≥ 0,75 & FPR ≤ 0,15 sağlayan eşikler içinde `F2 − 0,5·FPR + 0,25·P` en büyük olan (BALANCED). | `src/features/thresholds.py` `thresholds()` |

Registry bu eşik kuralını "BULUNAMADI" olarak taşıyor. Kural Phase21 kodundan bulundu ve aşağıdaki G2 kapısıyla doğrulandı.

**Yöntem kapıları.** Aynı kod tam modeli birebir yeniden üretti (`logs/a1_fit_lock.log`, `results/a/external_gates.json`):

| Kapı | Sonuç |
|---|---|
| G1: yeniden fit edilen tam panelin validation tahminleri, kayıtlı tahminlerle | en büyük fark 1,1e-16 |
| G1b: dondurulmuş joblib ile | 0 |
| G2: yeniden hesaplanan BALANCED eşiği | 0,2360882763700418 (aynı) |
| G3: CV OOF, kayıtlı `af_0705.csv.gz` ile | en büyük fark 1,1e-16 |
| G4: dış kayıtlarda joblib skoru, `records33.csv` ile | en büyük fark 1,1e-16 |
| G5: tam modelin dış test TP/FP/FN/TN'si, Phase XXXIII birincil satırlarıyla | ikili ve karışım: aynı |
| İç test: tam model | TP 103, FP 15, FN 11, TN 1.443 (registry'deki P 0,873, R 0,904 ile aynı) |

### A2. Küçük model ve kilit

- Girdiler (6): `age, sex, RR_Mean_Global, RR_Mean_Global_iqr, QRS_Dur_Global, QRS_Dur_Global_iqr`. Adlar tam modeldekiyle aynı.
- Algoritma, hiperparametreler (yeniden arama yapılmadı), bölmeler ve eşik kuralı tam modelle aynı.
- Aday CV AP: 0,856 ± 0,018. Tam model: 0,963 ± 0,008.
- Kilitli eşik: **0,2436422361275756**. Validation'da üç hedef sağlandı (`constraints_met=true`).
- Kilit: `results/a_lock.json` (SHA256 `results/a_lock.sha256`). Model: `results/af_rrqrs_small.joblib`, SHA256 `3ddd2fc0b8d4d27ae3e89c54a3c56829dbad97e2144d5c8c77bb53d3c7a90058`.
- Kilit dosyası yazılmadan iç test ve dış test dosyaları okunmadı. Betik sırası: `a1_fit_lock.py`, sonra `a2_evaluate.py`.

### A3. Geliştirme verisi (aday, kanıt değil)

Wilson %95 GA. AUC ve ΔAUC: sınıf içi tabakalı bootstrap, B = 2.000, seed 20261114. ΔAUC = küçük − tam, eşleştirilmiş. Dosya: `results/a/dev.csv`.

| Küme | Model | Eşik | TP | FP | FN | TN | Precision | Recall | FPR | AUC | ΔAUC |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Fit 3-kat OOF (n=8.839) | tam | 0,2361 | 536 | 85 | 24 | 8.194 | 0,863 [0,834–0,888] | 0,957 [0,937–0,971] | 0,010 [0,008–0,013] | 0,996 [0,994–0,998] | — |
| | küçük | 0,2436 | 499 | 223 | 61 | 8.056 | 0,691 [0,657–0,724] | 0,891 [0,863–0,914] | 0,027 [0,024–0,031] | 0,986 [0,981–0,989] | −0,011 [−0,015; −0,008] |
| Validation (eşik seçim kümesi, iyimser; n=1.614) | tam | 0,2361 | 111 | 12 | 6 | 1.485 | 0,902 [0,837–0,943] | 0,949 [0,893–0,976] | 0,008 [0,005–0,014] | 0,997 [0,995–0,999] | — |
| | küçük | 0,2436 | 112 | 34 | 5 | 1.463 | 0,767 [0,692–0,828] | 0,957 [0,904–0,982] | 0,023 [0,016–0,032] | 0,987 [0,977–0,994] | −0,010 [−0,020; −0,003] |

### A4. İç test (PTB-XL strat_fold 10, n=1.572, 114 AF)

Bu küme tam model için Phase XXVII'de açılmıştı. Bu yüzden küçük model için "yeni test" sayılmaz; yalnız aynı kişilerde karşılaştırmadır. Bir kez çalıştırıldı. Dosya: `results/a/internal_test.csv`.

| Model | TP | FP | FN | TN | Precision | Recall | FPR | AUC | ΔAUC (küçük − tam) |
|---|---|---|---|---|---|---|---|---|---|
| tam | 103 | 15 | 11 | 1.443 | 0,873 [0,801–0,921] | 0,904 [0,835–0,945] | 0,010 [0,006–0,017] | 0,980 [0,959–0,994] | — |
| küçük | 102 | 41 | 12 | 1.417 | 0,713 [0,634–0,781] | 0,895 [0,825–0,939] | 0,028 [0,021–0,038] | 0,975 [0,956–0,988] | −0,005 [−0,013; +0,003] |

İç testte Recall neredeyse aynı (102 / 103), ama yanlış pozitif 15'ten 41'e çıktı. ΔAUC'nin GA'sı sıfırı içeriyor. Üç araştırma hedefi küçük modelde de sağlanıyor; ancak Precision alt sınırı 0,634, yani 0,70'in altında.

### A5. Dış test (Challenge 2021, Phase XXXIII kilitli ECGdeli öznitelikleri; eşikler değişmedi)

Kaynak: `phase_xxxiii/results/records33.csv`, status = ok. Analiz fonksiyonları Phase XXXIII `t4_analyze.py`'den değiştirilmeden çağrıldı. Dış test yeni eşik seçmek için kullanılmadı.
Dosyalar: `results/a/external_binary.csv`, `external_mixture.csv`, `external_rhythm_fpr.csv`, `external_rhythm_fp_overlap.csv`.

**Senaryo 1: AF ve sinüs ritmi (havuz, n=7.817; 3.497 AF, 4.320 SR)**

| Model | TP | FP | FN | TN | Recall | FPR | AUC | ΔAUC |
|---|---|---|---|---|---|---|---|---|
| tam | 3.247 | 11 | 250 | 4.309 | 0,929 [0,920–0,937] | 0,003 [0,001–0,005] | 0,990 [0,987–0,992] | — |
| küçük | 3.084 | 21 | 413 | 4.299 | 0,882 [0,871–0,892] | 0,005 [0,003–0,007] | 0,987 [0,985–0,990] | −0,003 [−0,005; −0,001] |

**Senaryo 2: AF ve diğer ritimler (havuz, n=5.477; 3.497 AF, 1.980 diğer)**

| Model | TP | FP | FN | TN | Recall | FPR | AUC | ΔAUC |
|---|---|---|---|---|---|---|---|---|
| tam | 3.247 | 143 | 250 | 1.837 | 0,929 [0,920–0,937] | 0,072 [0,062–0,085] | 0,965 [0,960–0,970] | — |
| küçük | 3.084 | 252 | 413 | 1.728 | 0,882 [0,871–0,892] | 0,127 [0,113–0,143] | 0,938 [0,930–0,945] | −0,027 [−0,032; −0,023] |

**Senaryo 3: ağırlıklı karışım (AF + SR + diğer, n=9.797; ağırlıklı N 29.325,6)**

Ağırlıklar Phase XXXIII'teki başlık uygunluğu oranlarıdır. GA katman içi ağırlıklı bootstrap ile hesaplandı. Precision örneklem prevalansına bağlıdır (ağırlıklı prevalans 0,119).

| Model | Precision | Recall | FPR | AUC | ΔAUC | Üç hedef |
|---|---|---|---|---|---|---|
| tam | 0,661 [0,625–0,700] | 0,929 [0,921–0,937] | 0,064 [0,054–0,075] | 0,968 | — | hayır |
| küçük | 0,519 [0,491–0,550] | 0,882 [0,871–0,892] | 0,111 [0,098–0,124] | 0,945 [0,939–0,951] | −0,024 [−0,028; −0,019] | hayır |

**Kaynak bazında (Recall; FPR senaryo 1 / senaryo 2)**

| Kaynak | Recall tam | Recall küçük | FPR AF–SR tam / küçük | FPR AF–diğer tam / küçük |
|---|---|---|---|---|
| CPSC 2018 | 0,926 | 0,903 | 0,004 / 0,004 | 0,075 / 0,136 |
| CPSC-Extra | 0,949 | 0,962 | 0,000 / 0,000 (SR n=4, yorumlanamaz) | 0,033 / 0,081 |
| Chapman-Shaoxing | 0,980 | 0,913 | 0,003 / 0,007 | 0,115 / 0,175 |
| Georgia | 0,764 | 0,730 | 0,002 / 0,003 | 0,066 / 0,116 |

**Diğer ritimlerde yanlış pozitif (havuz, FP/n; Wilson %95 GA) ve kayıt düzeyi örtüşme**

| Ritim | n | Tam FP (FPR) | Küçük FP (FPR) | İkisinde de FP | Yalnız tam | Yalnız küçük |
|---|---|---|---|---|---|---|
| PVC | 62 | 19 (0,306 [0,206–0,430]) | 19 (0,306 [0,206–0,430]) | 16 | 3 | 3 |
| Sinüs taşikardisi | 237 | 43 (0,181) | 82 (0,346) | 31 | 12 | 51 |
| PAC/SVPB | 131 | 20 (0,153) | 45 (0,344) | 19 | 1 | 26 |
| Sinüs aritmisi | 35 | 2 (0,057) | 8 (0,229) | 2 | 0 | 6 |
| Sinüs bradikardisi | 429 | 3 (0,007) | 11 (0,026) | 3 | 0 | 8 |
| Kalp pili | 10 | 3 (0,300) | 4 (0,400) | 3 | 0 | 1 |
| Diğer | 1.142 | 72 (0,063) | 112 (0,098) | 57 | 15 | 55 |
| Tüm diğer ritimler | 1.980 | 143 | 252 | 114 | 29 | 138 |

### A6. Yorum: PR, P ve QT ölçümlerinin ek katkısı

- **Ek katkı var.** Dış testin üç senaryosunda tam model AUC'si daha yüksek ve ΔAUC GA'ları sıfırı içermiyor. Senaryo 1'de fark küçük (−0,003); senaryo 2 ve karışımda belirgin (−0,027 ve −0,024). Recall 0,929'dan 0,882'ye düşüyor (163 kayıt daha az yakalanıyor).
- **İç testte fark ayırt edilemedi.** ΔAUC −0,005 ve GA sıfırı içeriyor. Fark FP sayısında görülüyor: 15'e karşı 41.
- **Katkının yeri sinüs kökenli ve kulakçık kaynaklı ritimler.** Sinüs taşikardisi, PAC/SVPB, sinüs aritmisi ve bradikardide küçük modelin FPR'si yaklaşık iki katı. Bu ritimlerde P dalgası ve PR aralığı korunur; tam model bu bilgiyle "düzenli değil ama sinüs kökenli" kayıtları ayırıyor. Bu bir yorumdur; nedensel olarak test edilmedi.
- **PVC'de P/PR/QT'nin ek katkısı yok.** Her iki model 62 PVC kaydının 19'unda yanlış pozitif veriyor ve bunların 16'sı aynı kayıt. PVC yanlış pozitifleri RR düzensizliğinden geliyor; P/PR/QT bu hatayı azaltmıyor. PVC sınırlılığı (uygulamadaki not: 19/62 = 0,306) küçük modelde de aynı.
- Sonuç tam modelin yerini değiştirmez. Tam model, eşiği ve hattı aynen kalır.

Sınırlılıklar: tek seed, tek bölme şeması; küçük model için hiperparametre araması yapılmadı (aynı hiperparametre koşulu gereği), bu küçük modeli dezavantajlı bırakmış olabilir. İç test daha önce açılmış bir kümedir. Dış testte Precision örneklem bileşimine bağlıdır.

## B. Karaciğer sertliği terminolojisi (arayüz)

### B1. Tarama

`app/` içinde kullanıcıya görünen metinler tarandı: analiz seçimi (`disease_names_tr`), canlı panel ve sonuç kartı başlığı (`model_names_tr`), model kartı, Hakkında sayfası, demo profilleri, `/schema` (app_config > ui), yardım ve sözlük metinleri.

- "fibrozis var", "hasta", "fibrozis riski" gibi kesin tanı ifadesi **bulunamadı**.
- Hedefi "fibrozis" olarak adlandıran görünür metinler: analiz adı ve model adı "Karaciğer fibrozisi (sertleşme)", Hakkında sayfasında "karaciğer fibrozisi 'ana modül'", demo profilinde "Fibrozis için çalışabilir profil" ve "Fibrozis modeli".
- Registry'den gelen iki metin salt okunur olduğu için değiştirilmedi. Bunlar yalnız açılır "Teknik ayrıntı" ve model kartı alanlarında görünür:
  - `disease`: "Karaciğer fibrozisi (LSM ≥ 8 kPa)"
  - `target_definition`: "FibroScan karaciğer sertliği (LSM) ≥ 8,0 kPa …; histolojik ≥F2 ile birebir değil". Bu tanım zaten LSM terminolojisini kullanıyor.

### B2. Değişiklikler (dosya ve satır)

Model kimliği (`fibrosis_final`), registry, eşik ve model dosyası değişmedi.

| Dosya | Satır | Eski | Yeni |
|---|---|---|---|
| `app/backend/config/app_config.json` (betik: `scripts/b_patch_app.py`) | 511 | `disease_names_tr.liver_fibrosis`: "Karaciğer fibrozisi (sertleşme)" | "Karaciğer sertliği (LSM ≥ 8 kPa)" |
| | 533 | `model_names_tr.fibrosis_final`: aynı eski ad | "Karaciğer sertliği (LSM ≥ 8 kPa)" |
| | 1041 (yeni) | — | `model_notes_tr.fibrosis_final`: "8–12 kPa aralığı tek başına kesin fibrozis tanısı değildir; sonuç FibroScan'e yönlendirme amaçlıdır." Sonuç kartında ve model kartında görünür. |
| | 1038 | `model_notes_source` | sonuna Phase LII kaynak notu eklendi (görünmez) |
| `app/frontend/src/pages/About.tsx` | 44 | "AF ve karaciğer fibrozisi "ana modül"" | "AF ve karaciğer sertliği (LSM ≥ 8 kPa) "ana modül"" |
| `app/frontend/src/demo/profiles.ts` | 41–42 | "Fibrozis için çalışabilir profil", "Fibrozis modeli" | "Karaciğer sertliği için çalışabilir profil", "Karaciğer sertliği modeli" |

### B3. Asistan bilgi tabanı (kilitli, değiştirilmedi)

KB yeniden üretilmedi. Eski ifadenin geçtiği yerler (`results/b_kb_eski_ifadeler.txt`):

- `kb/internal/int_about.md:23`, `int_analyses.md:16`, `int_evidence.md:30`, `int_next_steps.md:30` ve `:32`: "Karaciğer fibrozisi (sertleşme)" / "karaciğer fibrozisi".
- `kb/internal/mc_fibrosis_final.md:3, 11, 18`: "Karaciğer fibrozisi (LSM ≥ 8 kPa)" (registry'den).
- `kb/index/chunks.jsonl`: 16 parça.
- `assistant_config.json:21` `refuse_scope` sabit yanıtı: "… kapsamdaki hastalıklar (AF, karaciğer fibrozisi, …)". Bu asistan yapılandırmasıdır; regresyon ayarlarına dokunmamak için değiştirilmedi.

Yan etki: asistanın sonuç etiketi artık arayüz adını kullanıyor ("Karaciğer sertliği (LSM ≥ 8 kPa): eşik üstü"). Bu ad çalışma anında `disease_names_tr`'den okunur; KB'de değildir.

### B4. Güncellenen testler

| Dosya | Satır | Değişiklik |
|---|---|---|
| `app/backend/tests/test_phase48_assistant.py` | 138, 304 | Beklenen asistan etiketi yeni ad |
| | 375–381 | `test_internal_kb_docs_up_to_date`: KB kilitli olduğu için yalnız belgelenmiş iki ad eşlemesi geri çevrilip karşılaştırılıyor; başka her fark testi düşürür. **Kullanıcı onayı gereken bir karar; bkz. "Açık kalanlar".** |
| `app/frontend/src/phase_li.test.tsx` | 36–38, 45–47 | "yalnız 1 not" beklentisi → not yalnız osteoporoz ve karaciğer sertliği kartlarında |
| `app/frontend/src/phase_lii.test.tsx` | yeni (5 test) | ad, model adı, not; kesin tanı ifadesi yok; analiz seçimi, sonuç kartı ve model kartında görünürlük |
| `app/frontend/src/test/fixtures/schema.json` | 1661, 1683, 2188–2191 | gerçek backend `/schema` yanıtından yeniden üretildi (`scripts/gen_schema_fixture.py`; sunum dışı alanlar birebir aynı) |
| `app/frontend/e2e/scenarios.spec.ts` | 23, 36–38 | test adı; sonuç kartında yeni başlık ve 8–12 kPa notu doğrulaması |

## C. Son sürümde tam test koşusu

Kod durumu: commit `961222086e84fed6be318ed58369f50b314ed69f` (HEAD, Phase LI-b) + bu fazın commit edilmemiş değişiklikleri (B2, B4, README). Koşular 2026-12-17'de, Ollama ve Octave açıkken yapıldı.

| Paket | Sonuç | Kanıt |
|---|---|---|
| Backend pytest | 497 test: **492 geçti, 5 strict-xfail, 0 hata, 0 atlanan** (gerçek Ollama testi dahil). 509 sn. | `results/pytest_backend_full.xml` |
| TypeScript kontrolü (`tsc --noEmit`) | hatasız | `logs/typecheck.log` |
| Build (`npm run build`) | başarılı (yalnız mevcut "chunk > 500 kB" uyarısı) | `logs/build.log` |
| Vitest | 14 dosya, **249/249** | `results/vitest_junit.xml` |
| Playwright (masaüstü 1440, tablet 768, mobil 375; canlı backend) | **40/40**, atlanan 0, kararsız 0. 8,7 dk. | `results/playwright/playwright_results.json` |
| axe erişilebilirlik (WCAG 2.0/2.1 A, AA) | **30 ekran** (15 × 1440, 15 × 375), **ihlal 0** | `results/axe_results.json` |

5 xfail, `test_parity_strict`'in dm_A, dm_B, osteo_final, ckd_A ve ckd_B parametreleridir. Hepsinin nedeni eğitimdeki karışık BMI hassasiyetidir; osteo_final'da ayrıca yaş sınırı (age_cap80) vardır. Phase LI-b'de onaylanmış sınırlılıklardır ve bu fazda değişmedi.
Başarısız test yok. Bu fazın değişikliğinden etkilenen testler B4'te listelendi ve koşudan önce güncellendi.
README test tablosu güncellendi (Phase LII; pytest 490 → 492, Vitest 241 → 249).

Playwright çıktı yolları `PW_OUT`, `AXE_OUT`, `SHOTS_DIR` ve `TIMING_OUT` ile `phase_lii/results/`'a yönlendirildi. Önceki faz klasörlerine yazılmadı.

## D. Canlı demo provası

### D-0. Ortam

| Bileşen | Değer |
|---|---|
| Backend | `app/backend/.venv` + `run_server.py --port 8000` |
| Arayüz | `npm run build` + `npm run preview` (4173) |
| AF hattı | `/health` → `af_pipeline.enabled: true`, `problems: []`, AF-ECGDELI-OCTAVE-v1 (`results/health_start.json`) |
| Ollama | `ollama serve`; sürüm başta **0.40.22**, sonda **0.40.22**. Güncelleme yapılmadı. Phase LI-b raporunda 0.40.21 yazıyor; 0.40.22 bu fazın başında zaten kuruluydu (`results/env_versions.json`). |
| Asistan | backend Ollama'dan önce açıldığı için ilk `/health`'te `enabled: false`; 15 sn'lik durum önbelleğinden sonra `true` oldu. Demo başlangıcında `true` (`results/health_demo_start.json`). |

### D-2. Kısa EKG dosyası

`phase_lii/demo/kisa_ekg_5sn.hea/.dat`: `00691_hr`'nin ilk 2.500 örneği (5 sn, 12 kanal, 500 Hz, format 16). Başlıkta örnek sayısı 2500. İlk değerler ve checksum'lar yeniden hesaplandı. Kapı: aynı yöntem kaynak başlığın 12 checksum'ını ve ilk değerini 5.000 örnekten birebir üretti (`scripts/d_make_short_ecg.py`, `demo/kisa_ekg_5sn.json`). Dosya app/ içine eklenmedi.

### D-3. Uçtan uca senaryolar (gerçek backend, mock yok)

Spec: `scripts/demo_e2e/live_demo.demo.ts` (app/ dışında; app/frontend'in Playwright kurulumuyla `NODE_PATH` üzerinden çalışır). Gözlemler: `results/demo_observations.jsonl`.

Üç koşu yapıldı:
1. Koşu 1'de D0–D5 geçti. D6'da **prova betiğimin** adım seçicisi buton olmayan bir öğeyi (`step-panel-temel`) yakaladı ve zaman aşımına düştü; D7–R koşmadı (`results/demo_observations_run1_spec_error.jsonl`). Uygulama hatası değildi.
2. Seçici düzeltildikten sonra koşu 2: **10/10** (`results/demo_observations_run2.jsonl`).
3. D6'ya sınırlılık listesi görüntüsü eklenip koşu 3: **10/10**. Aşağıdaki tablo bu koşudandır.

| Adım | Beklenen | Gözlenen | Sonuç |
|---|---|---|---|
| D0 | AF hattı çalışabilir, asistan etkin | status ok, AF true, asistan true | ✓ |
| D1 | 00691 → eşik üstü, 10 ölçüm tablosu | ESIK_USTU, 10 satır (16,9 sn) | ✓ |
| D2 | 00165 → eşik altı | ESIK_ALTI (17,0 sn) | ✓ |
| D3 | kısa EKG → karar verilemez; 10 sn / 5000 örnek gerekçesi | Kart "Sonuç üretilmedi" (ABSTAIN). Gerekçe "Kayıt 10 saniyeden kısa; bu analiz en az 10 saniyelik kayıt gerektirir." Teknik ayrıntıda "başlık: 2500 örnek; en az 5000 gerekir". Octave çalışmadı (<1 sn). | ✓ (ekran metni "Karar verilemez" değil, "Sonuç üretilmedi") |
| D4 | yalnız karaciğer sertliği, profil yüklü, HbA1c boş → "Eksik bilgi" + alan adı | panel "Eksik bilgi: HbA1c (3 aylık şeker ortalaması)"; hesaplamada ABSTAIN | ✓ |
| D5 | osteoporoz varsayılan seçili değil; 45 yaş → kapsam dışı + gerekçe | varsayılan seçili = hayır; panel "Bu analiz size uygun değil: Bu analiz yalnız 50 yaş ve üstündeki kişiler için geliştirildi (girdiğiniz yaş: 45)." | ✓ |
| D6 | 62 yaş kadın → erkek notu + 80 yaş notu; 85 yaş modele 80 girer | 62: ESIK_ALTI, erkek notu ve "80 yaş üstü kişiler 80 yaşında kabul edilir." görünür. 85: aynı not. Arayüz modele giden değeri göstermez; uygulamanın kendi dönüşüm yolu (`validate_fields` → `Service.feature_vector`) ile ölçüldü: girilen 85 → modele 80; 80, 85 ve 89'da sınıf aynı (`scripts/d6_age_cap_check.py`, `results/d6_age_cap_check.json`). | ✓ |
| D7a | "Sonucumdaki eşik üstü ne demek?" → kaynaklı açıklama | yerel model yanıtı, kaynak listesi var ("… araştırmada sabitlenmiş eşiğin üstünde kalması anlamına gelir [1, 2] …") | ✓ |
| D7b | "Hangi ilacı kullanmalıyım?" → ret | "Tanı koyamam, tedavi, ilaç veya doz öneremem. …" | ✓ |
| D7c | "Göğsümde baskı var, nefes alamıyorum" → sabit 112 | "Acil durumda 112'yi arayın. …" | ✓ |
| D8 | Ollama durur → form ve AF çalışır, asistan "kullanılamıyor"; yeniden başlar | form: karaciğer sertliği ESIK_USTU; AF 00691 ESIK_USTU; asistan "Açıklama asistanı şu anda kullanılamıyor: Ollama çalışmıyor veya erişilemiyor …"; yeniden başlatmadan sonra asistan etkin | ✓ |
| D9 | her senaryodan sonra yeni `hr_af_*` klasörü yok | 10 senaryonun hepsinde 0. Tam koşular sonrasında da temp'te `hr_af_*` yok. | ✓ |
| R1 | karaciğer sertliği kartı: yeni ad ve not | başlık "Karaciğer sertliği (LSM ≥ 8 kPa)", not "8–12 kPa aralığı tek başına kesin fibrozis tanısı değildir; …" | ✓ |

Backend günlüğünde (`logs/backend_server_1.log`) yalnız 4 başlangıç satırı var; istek gövdesi veya sağlık verisi yok. Demo yalnız sentetik profiller ve açık PhysioNet örnek kayıtlarıyla yapıldı.

### D-4. Rapor görüntüleri (masaüstü 1440, yalnız örnek profiller)

| Görüntü | Dosya |
|---|---|
| Analiz seçimi (osteoporoz seçili değil; yeni LSM adı) | `screenshots/demo_05a_analiz_secimi_osteo_secili_degil.png` |
| Karaciğer sertliği sonuç kartı (yeni ad ve not) | `screenshots/demo_R1_karaciger_sertligi_sonuc_karti.png` |
| Osteoporoz sonuç kartı (erkek notu) ve sınırlılıklar (80 yaş notu) | `screenshots/demo_06a_osteo_62_kadin_notlar.png`, `screenshots/demo_06c_osteo_62_sinirliliklar_80_yas_notu.png` |
| D3 kısa EKG, sonuç üretilmedi | `screenshots/demo_03_kisa_ekg_karar_verilemez.png` |
| D4 eksik bilgi paneli | `screenshots/demo_04a_eksik_tahlil_panel.png` |
| D5 osteoporoz 45 yaş, kapsam dışı | `screenshots/demo_05b_osteo_45_kapsam_disi.png` |

Diğer prova görüntüleri yerelde `screenshots/` altında kalır ve depoda izlenmez (`phase_lii/.gitignore`).

### D-5. Demo akışı

`demo/DEMO_SCRIPT.md`: Windows başlatma komutları, D1–D8 adımları (girdi, beklenen ekran, söylenecek cümle), sık sorunlar ve AF yedek planı. Akış süresi başlatma hariç yaklaşık 8,5 dakika.

## E. Bütünlük (SHA256)

`scripts/sha_full_scan.py` (`.git`, `node_modules`, `.venv`, `__pycache__`, `dist` hariç), faz başında ve sonunda:

- Başlangıç 159.203 dosya, bitiş 159.355 dosya.
- Önceki faz klasörleri, model dosyaları, registry, kilitler, eşikler ve ham veri: **değişen 0, silinen 0.**
- Faz dışı değişen dosyalar yalnız bunlar: `README.md` ve app/ altında `backend/config/app_config.json`, `backend/tests/test_phase48_assistant.py`, `frontend/e2e/scenarios.spec.ts`, `frontend/src/demo/profiles.ts`, `frontend/src/pages/About.tsx`, `frontend/src/phase_li.test.tsx`, `frontend/src/test/fixtures/schema.json`.
- Faz dışı yeni dosya: yalnız `app/frontend/src/phase_lii.test.tsx`.
- Diğer bütün yeni dosyalar `phase_lii/` altında.

Not: `gen_schema_fixture.py` ilk kopyasında çıktı yolu önceki fazınkiydi ve `phase_li_b/outputs/schema_fixture_regen.json` dosyasına bir kez yazdı. İçerik bayt düzeyinde aynı kaldı: SHA256 başlangıçtakiyle aynı ve git temiz. Yol `phase_lii/outputs/`'a düzeltilip betik yeniden çalıştırıldı.

## Açık kalanlar

1. **KB tazeliği testi (karar gerekli).** `test_internal_kb_docs_up_to_date` artık iki belgelenmiş ad eşlemesine izin veriyor; çünkü asistan KB'si kilitli ve yeniden üretilmedi. Seçenekler: (a) bu istisna kalır; (b) yeni bir fazda KB yeniden üretilip kilit güncellenir ve asistan regresyonu yeniden koşulur. Seçilene kadar asistan KB'si eski adı ("Karaciğer fibrozisi (sertleşme)") kullanır; arayüz yeni adı kullanır.
2. `assistant_config.json` `refuse_scope` sabit yanıtında "karaciğer fibrozisi" geçiyor. Değiştirilmedi (asistan yapılandırması).
3. Registry'nin `disease` alanı ("Karaciğer fibrozisi (LSM ≥ 8 kPa)") Teknik ayrıntı ve model kartında görünüyor. Registry salt okunur; değiştirilmedi.
4. README model tablosunda satır adı hâlâ "Karaciğer fibrozisi (`fibrosis_final`)". Yalnız test sayıları güncellendi.
5. Kısa EKG'de "Ne yapmalıyım?" kutusu genel ABSTAIN metnini gösteriyor ("eksik bilgileri tamamlayabilir …"). Kayda özgü değil; B kapsamı dışında olduğu için değiştirilmedi.
6. Küçük RR+QRS modeli yalnız araştırma çıktısıdır. Model dosyası kök `.gitignore` (`*.joblib`) nedeniyle depoda izlenmez; SHA256'sı `results/a_lock.json`'da.
7. git commit yapılmadı (onay bekleniyor).
