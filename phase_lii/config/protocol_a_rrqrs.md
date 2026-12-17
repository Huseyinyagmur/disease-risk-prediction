# Phase LII-A protokolü — RR+QRS küçük AF modeli (ablation, yalnız araştırma çıktısı)

Kilit zamanı: sonuç verisi (iç test, dış test) açılmadan önce. SHA256: `protocol_a_rrqrs.sha256`.

## Kaynaklar (tam model af_S4_DEVICE)
- Popülasyon ve bölmeler: `All_Disease_Improvement_Phase21/src/preprocessing/prepare.py` `af()` (satır 124–129):
  PTB-XL 1.0.3, hasta başına en erken `ecg_id`, insan doğrulamalı AFIB xor SR, yaş ≥ 18;
  `person_id = group_id = PTB_<patient_id>`; resmi `strat_fold` 1–8 = fit, 9 = validation, 10 = test.
  Bölme listeleri: `All_Disease_Improvement_Phase21/config/af_splits.json` (fit 8.839, validation 1.614, test 1.572).
- Veri: `data/processed/af_development.pkl` (fit+validation), `af_test_sealed.pkl` (iç test, Phase XXVII'de açılmış).
- Algoritma: LightGBM, `src/training/run.py` `pipeline()` (median imputer → sex ordinal → türetilmiş feature yok →
  median imputer + StandardScaler / sex one-hot → LGBMClassifier), sarmalayıcı `CalibratedResearchModel(method='raw')`.
- Hiperparametreler: `models/af_S4_DEVICE.json` `params` (Optuna best_params) → `model('LightGBM', params)`;
  gerçek parametreler `actual_estimator_parameters` ile birebir kontrol edilir (subsample_freq=0, random_state=20261111).
- CV (aday AP): `run.py` `cv()` StratifiedGroupKFold(3, shuffle, random_state=20261111), grup = person_id, 1 tekrar.
- Eşik kuralı: `src/features/thresholds.py` `thresholds()` BALANCED senaryosu; fit bölmesinde eğitilen modelin
  validation (strat_fold 9) tahminlerinde: P ≥ 0,70 & R ≥ 0,75 & FPR ≤ 0,15 sağlayan eşikler içinde
  (yoksa R ≥ 0,60 & FPR ≤ 0,25; yoksa tümü) `F2 − 0,5·FPR + 0,25·P` en büyük olan eşik.

## Küçük model
- Girdiler (6): `age, sex, RR_Mean_Global, RR_Mean_Global_iqr, QRS_Dur_Global, QRS_Dur_Global_iqr` (tam modeldeki adlarla birebir).
- Aynı `pipeline()`, aynı hiperparametreler (yeniden HPO YOK), aynı fit/validation bölmeleri, aynı eşik kuralı.
- Model fit bölmesinde bir kez eğitilir; eşik validation'da seçilir; model SHA256 + eşik `results/a_lock.json`'a yazılır.
  Kilit dosyası yazılmadan iç test ve dış test dosyaları okunmaz.

## Ön kapılar (yöntemin tam modeli yeniden üretmesi)
- G1: aynı kodla tam panel yeniden fit → validation tahminleri kayıtlı `results/af_S4_DEVICE_selected_validation_predictions.csv` ile |Δ| < 1e-9.
- G2: yeniden hesaplanan BALANCED eşiği = 0,2360882763700418.
- G3: tam panel CV OOF = `experiments/oof/af_0705.csv.gz` ile |Δ| < 1e-9.
- G4: kayıtlı joblib modeli dış kayıtlarda `phase_xxxiii/results/records33.csv` `p` ile |Δ| < 1e-12.
Kapı başarısızsa analiz durur ve rapora yazılır.

## Değerlendirme (her iki model kendi kilitli eşiğiyle)
- Geliştirme: fit bölmesi 3-kat OOF ve validation (eşik seçim kümesi; iyimser).
- İç test (strat_fold 10, n=1.572): bir kez. Daha önce tam model için açılmış olduğundan "yeni test" sayılmaz.
- Dış test: Phase XXXIII kilitli AF-ECGDELI-OCTAVE-v1 öznitelikleri (`records33.csv`, status=ok), XXXIII `t4_analyze.py`
  fonksiyonlarıyla birebir: A2 (AF vs SR), B (AF vs diğer ritimler, ritim alt grupları dahil PVC), ağırlıklı karışım
  (AF+SR+diğer, `w` ağırlıkları, n=9.797). Kaynak bazında Recall ve FPR. Eşik değişmez, yeni eşik seçilmez.
- Metrikler: TP/FP/FN/TN, P/R/FPR Wilson %95 GA; AUC ve eşleştirilmiş ΔAUC (küçük − tam) sınıf içi tabakalı
  bootstrap %95 GA, B=2000, seed 20261114 (XXXIII ile aynı). Karışımda katman içi ağırlıklı bootstrap (XXXIII `mixture()`).
- Küçük model app/ ve registry'ye EKLENMEZ. Sonuç ne olursa olsun tam model değişmez.
