# HealthRisk AI — hastalığa özgü mevcut durum sınıflandırması (araştırma prototipi)

> **English summary.** Research prototype of disease-specific machine-learning models that classify a person's
> **current** clinical status (e.g. undiagnosed diabetes, liver stiffness ≥ 8 kPa, atrial fibrillation on a 12-lead ECG).
> It does **not** predict future risk. Frozen models and frozen thresholds are served by a localhost-only FastAPI backend
> and a React frontend that routes each input to the models it can support and shows evidence tiers and limitations
> instead of probabilities. Not a clinical decision tool. UI and documentation are in Turkish.

> ⚠️ **Araştırma prototipidir; mevcut durum sınıflandırması yapar, gelecek risk tahmini değildir; negatif sonuç
> hastalığı dışlamaz; tanı ve tedavi için hekime başvurun.** Klinik onaylı değildir. Model olasılıkları klinik
> olasılık değildir ve arayüzde gösterilmez.

<p align="center">
  <img src="phase_xlvii/screenshots/desktop_03_temel_bilgiler.png" width="900" alt="Adım adım veri girişi ve seçilen analizlerin canlı durum paneli">
  <br><sub>Adım adım veri girişi (yalnız seçilen analizlerin soruları) ve seçilen analizlerin canlı durum paneli — sentetik profil</sub>
</p>

## İçindekiler

- [Proje ne yapar?](#proje-ne-yapar)
- [Belgeler](#belgeler)
- [Arayüz](#arayüz)
- [Modeller ve doğrulanmış metrikler](#modeller-ve-doğrulanmış-metrikler)
- [Mimari](#mimari)
- [Yöntem ve tekrarlanabilirlik](#yöntem-ve-tekrarlanabilirlik)
- [Kurulum ve çalıştırma](#kurulum-ve-çalıştırma)
- [Testler](#testler)
- [Depo içeriği](#depo-içeriği)
- [Veri kaynakları ve lisanslar](#veri-kaynakları-ve-lisanslar)
- [Sınırlılıklar](#sınırlılıklar)

## Proje ne yapar?

Her model tek bir hastalık için kişinin **o anki** durumunu sınıflandırır: hedef, aynı ziyaretteki ölçüm veya tanıdır
(ör. HbA1c ≥ %6,5, FibroScan LSM ≥ 8 kPa, DXA T-skoru ≤ −2,5, EKG ritmi). Gelecekte hastalık gelişme riski tahmin
edilmez.

Uygulama **kanıta duyarlı yönlendirme** yapar:

- **Canlı panel:** girdiler değiştikçe her model için sunucuya sorar ve modelin durumunu gösterir: *Çalışabilir*,
  *Eksik: …* (hangi alanların gerektiği), *Kapsam dışı: …* (ör. yaş aralığı, gebelik) veya *Karar verilemez*.
- **Sonuç:** donmuş eşiğe göre yalnız "ileri değerlendirme önerilir" ya da "eşik altında" gösterilir. Olasılık gösterilmez.
- **Kanıt katmanları ayrı tutulur:** iç test, zamansal doğrulama ve bağımsız dış doğrulama ayrı rozet ve tablolarda
  gösterilir; çapraz doğrulama sonuçları kanıt olarak sunulmaz.
- **Eksik veri doldurulmaz:** zorunlu alan eksikse model karar üretmez (ABSTAIN).
- **Hedefi tanımlayan girdi uyarısı:** hastalığı tanımlayan değer (ör. HbA1c, ölçülen yüksek tansiyon) girildiyse,
  model yerine doğrudan klinik eşiğin kullanılması gerektiği belirtilir.
- **Modül etiketi:** AF ve karaciğer fibrozisi *ana modül*, osteoporoz *araştırma modülü*, diğerleri *deneysel*.

## Belgeler

| belge | içerik |
|---|---|
| [Kurulum kılavuzu](app/docs/INSTALL.md) | Windows adım adım kurulum (Python 3.13.3, backend, arayüz, AF için Octave + ECGDeli), testler, sık hatalar |
| [Mimari](app/docs/architecture.md) | bileşenler, başlangıç bütünlük denetimi, kanıta duyarlı yönlendirme, AF yolu (Mermaid + [SVG/PNG](app/docs/img/)) |
| [API](app/docs/api.md) · [OpenAPI](app/docs/openapi.json) | uç noktalar, durumlar, gerçek backend örnekleri |
| [Model kartları](app/docs/model_cards/README.md) | 13 model, TRIPOD+AI eşlemeli: veri, hedef, öznitelikler, örnek sayıları, bölme, eşik, TP/FP/TN/FN ve %95 GA, baseline ΔAUC, alt gruplar, sınırlılıklar |
| [Deney tabloları](app/docs/experiment_tables.md) | tüm hastalıklar tek tabloda; başarısız/sınırlı modellerin gerekçesi |
| [TRIPOD+AI kontrol listesi](phase_xlvi/tripod_ai_checklist.md) | madde × model durum tablosu |
| [AF doğrulama belgesi](phase_xlvi/af_validation_dossier.md) | hasta bazlı ayrım, öznitelik çıkarımı, Challenge 2021, tekilleştirme, diğer ritimler |
| [Fibrozis/osteoporoz referans skor analizi](phase_xlvi/01_reference_score_analysis.md) | FIB-4, NFS, OST ile eşit duyarlılık/yönlendirme, McNemar, ΔAUC (post-hoc) |

## Arayüz

Ekran görüntüleri sentetik profillerle ve açık PTB-XL örnek kayıtlarıyla alınmıştır (gerçek kişi verisi değildir).

| Analiz seçimi | Adım adım veri girişi |
|---|---|
| <img src="phase_xlvii/screenshots/desktop_02_analiz_secimi.png" width="440" alt="Analiz seçimi"> | <img src="phase_xlvii/screenshots/desktop_04_oyku_teknik_ayrinti.png" width="440" alt="Öykü adımı ve teknik ayrıntı"> |
| "Hangi analizleri yapmak istiyorsunuz?": ana modüller, araştırma modülü, açılır deneysel bölüm, "Tümü" | Sade dilde sorular; kaynak değişken (NHANES/UCI kodu) yalnız "?" ile açılan teknik ayrıntıda |

| Sonuç ekranı | Sonuç kartı ayrıntıları |
|---|---|
| <img src="phase_xlvii/screenshots/desktop_07_sonuclar.png" width="440" alt="Sonuç kartları"> | <img src="phase_xlvii/screenshots/desktop_08_sonuc_karti_ayrintilar.png" width="440" alt="Sonuç kartı ayrıntıları"> |
| Karar, "Ne yapmalıyım?" yönlendirmesi, sade kanıt açıklaması; deneyseller ayrı | "Ayrıntılı test sonuçları" (P/R/FPR/AUC, %95 GA) ve teknik ayrıntı varsayılan kapalı |

| EKG ile AF analizi | Mobil (375 px) |
|---|---|
| <img src="phase_xlvii/screenshots/desktop_10_ekg_af_ornegi.png" width="440" alt="EKG AF analizi"> | <img src="phase_xlvii/screenshots/mobile375_03_temel_bilgiler.png" width="220" alt="Mobil görünüm"> |
| `.hea` + `.dat`/`.mat` yükleme → kilitli Octave/ECGDeli pipeline'ı → 10 öznitelik, lead II grafiği, RR takogramı | Tek sütun; hesapla düğmesi form sonunda, panel altta |

<details>
<summary>Diğer ekranlar (birim hatası, uygun olmayan profil, kontrol adımı, model kartları, terimler)</summary>

| | |
|---|---|
| <img src="phase_xlvii/screenshots/desktop_05_tahlil_birim_hatasi.png" width="440" alt="Birim hatası"> | <img src="phase_xlvii/screenshots/desktop_09_panel_uygun_degil.png" width="440" alt="Uygun olmayan profil"> |
| Yanlış birimde girilen değer: sunucunun aralık hatası alanın altında | Gebe profil: "Bu analiz size uygun değil" |
| <img src="phase_xlvii/screenshots/desktop_06_kontrol_ve_hesaplama.png" width="440" alt="Kontrol ve hesaplama"> | <img src="phase_xlvii/screenshots/desktop_11_model_kartlari.png" width="440" alt="Model kartları"> |
| Son adım: seçilen analizler ve adım başına yanıt sayısı | Model başına hedef, popülasyon, girdiler, kanıt ve sınırlılıklar |
| <img src="phase_xlvii/screenshots/desktop_12_hakkinda_terimler.png" width="440" alt="Hakkında ve terimler"> | <img src="phase_xlvii/screenshots/tablet768_06_sonuclar.png" width="300" alt="Tablet sonuç ekranı"> |
| Terim sözlüğü (tek kaynak: `app_config.json`) ve yöntem özeti | Tablet (768 px) sonuç ekranı |

</details>

## Modeller ve doğrulanmış metrikler

Uygulamada 11 model görünür (`app_visible`). Registry'deki 2 model daha (MI ve kalp yetmezliği) uygulamada
yoktur. MI için öznitelik üretim pipeline'ı yoktur ve yalnız iç test vardır. Kalp yetmezliği modeli özel bir RIP3 testine dayanır, n = 37'dir ve dış doğrulaması yoktur.

<p align="center">
  <img src="docs/assets/model_metrics.png" width="100%" alt="Model başına kilitli test metrikleri">
</p>

Aşağıdaki tablo ve grafik betikle üretilmiştir (`phase_xlv/scripts/build_readme_assets.py`). Kaynaklar
`phase_xliii/registry/models.json` ve AF'nin "diğer ritimler dahil" satırı için `phase_xxxiii/results/` dosyalarıdır.
Metrikler yeniden hesaplanmamıştır; donmuş model ve donmuş eşikteki kilitli, tek seferlik test sonuçlarıdır. Oranlar
için Wilson, AUC için bootstrap %95 GA kullanılmıştır. "—" değer olmadığını gösterir. AF dış doğrulamasında Precision
prevalansa (örneklem bileşimine) bağlı olduğu için değerlendirilemez.

**Üç araştırma hedefi** P ≥ 0,70, R ≥ 0,75, FPR ≤ 0,15'tir ve aynı model ile aynı eşikte birlikte sağlanmalıdır. Son
sütun yalnız nokta tahminine bakar; güven aralığını hesaba katmaz. Bu hedefler araştırma hedefidir, **klinik onay
kriteri değildir**.

| model | modül | kanıt düzeyi | kaynak | n (pozitif) | Precision | Recall | FPR | AUC | üç hedef (nokta) |
|---|---|---|---|---|---|---|---|---|---|
| Atriyal fibrilasyon (EKG) (`af_S4_DEVICE`) | ana modül | iç test | Phase XXVII (PTB-XL, hasta düzeyinde ayrık) | 1572 (114) | 0,873 [0,801–0,921] | 0,904 [0,835–0,945] | 0,010 [0,006–0,017] | 0,980 [0,959–0,995] | evet |
| Atriyal fibrilasyon (EKG) (`af_S4_DEVICE`) | ana modül | dış doğrulama | Phase XXXIII A2 (Challenge 2021: CPSC2018, CPSC-Extra, Chapman-Shaoxing, Georgia; AF vs SR, tam örneklem, havuz) | 7817 (3497) | — | 0,929 [0,919–0,937] | 0,003 [0,001–0,005] | 0,990 [0,987–0,992] | değerlendirilemez |
| Atriyal fibrilasyon (EKG) (`af_S4_DEVICE`) | ana modül | diğer ritimler dahil (Phase XXXIII B)** | Phase XXXIII B (Challenge 2021, 4 kaynak havuz, ikincil analiz; AF vs SR + diğer ritimler) | 5477 (3497) | — | 0,929 [0,919–0,937] | 0,072 [0,062–0,084] | 0,965 [0,960–0,970] | değerlendirilemez |
| Karaciğer sertliği (LSM ≥ 8 kPa) (`fibrosis_final`) | ana modül | iç test | Phase XXXI (NHANES L, kilitli tek sefer) | 4714 (—) | 0,240 [0,221–0,260] | 0,768 [0,733–0,801] | 0,346 [0,332–0,361] | 0,794 [0,773–0,813] | hayır |
| Osteoporoz (`osteo_final`) | araştırma modülü | zamansal | Phase XXX (NHANES J, kilitli tek sefer) | 2275 (164) | 0,208 [0,178–0,242] | 0,780 [0,711–0,837] | 0,230 [0,213–0,249] | 0,849 [0,818–0,880] | hayır |
| Koroner arter hastalığı (`cad_DEVICE`) | deneysel | iç test | Cleveland UCI test (phase_xxvii; önceden görülmüş) | 61 (28) | 0,885 [0,710–0,960] | 0,821 [0,644–0,921] | 0,091 [0,031–0,236] | 0,948 [0,888–0,990] | evet |
| Koroner arter hastalığı (`cad_DEVICE`) | deneysel | teknik tekrar* Hungarian | Phase XLI düzeltilmiş teknik tekrar (UCI Hungarian n=95, VA n=64; eksiksiz-vaka, seçilmiş, PREVIOUSLY_EXPOSED; bağımsız dış doğrulama DEĞİL) | 95 (68) | 0,857 [0,757–0,921] | 0,882 [0,785–0,939] | 0,370 [0,215–0,558] | 0,852 [0,766–0,928] | hayır |
| Koroner arter hastalığı (`cad_DEVICE`) | deneysel | teknik tekrar* VA | Phase XLI düzeltilmiş teknik tekrar (UCI Hungarian n=95, VA n=64; eksiksiz-vaka, seçilmiş, PREVIOUSLY_EXPOSED; bağımsız dış doğrulama DEĞİL) | 64 (54) | 0,885 [0,782–0,943] | 1,000 [0,934–1,000] | 0,700 [0,397–0,892] | 0,667 [0,437–0,859] | hayır |
| Diyabet A (form) (`dm_A`) | deneysel | iç test | Phase XLII (NHANES G 2011–12 + H 2013–14, kilitli tek sefer) | 8895 (389) | 0,103 [0,092–0,115] | 0,733 [0,687–0,774] | 0,292 [0,282–0,302] | 0,800 [0,781–0,819] | hayır |
| Diyabet B (+lab) (`dm_B`) | deneysel | iç test | Phase XLII (G+H, kilitli tek sefer) | 8895 (389) | 0,122 [0,109–0,136] | 0,715 [0,668–0,757] | 0,236 [0,227–0,245] | 0,826 [0,808–0,843] | hayır |
| Anemi (`anemia_LR16`) | deneysel | iç test | Phase XXVII (NHANES 1999–2000 A, önceden görülmüş) | 410 (21) | 0,810 [0,600–0,923] | 0,810 [0,600–0,923] | 0,010 [0,004–0,026] | 0,991 [0,980–0,999] | evet |
| Anemi (`anemia_LR16`) | deneysel | farklı döngüler (aynı program; bağımsız kurum değil) | Phase XL (NHANES C, E, F, I birleşik) | 11171 (669) | 0,709 [0,678–0,739] | 0,883 [0,857–0,906] | 0,023 [0,020–0,026] | 0,991 [0,989–0,993] | evet |
| KOAH (`copd_S4_DEVICE`) | deneysel | iç test | Phase XXVII (NHANES G 2011–12) | 37 (20) | 1,000 [0,772–1,000] | 0,650 [0,433–0,819] | 0,000 [0,000–0,184] | 0,921 [0,824–0,988] | hayır |
| KOAH (`copd_S4_DEVICE`) | deneysel | zamansal | Phase XXVII (NHANES F 2009–10) | 250 (156) | 0,929 [0,871–0,962] | 0,756 [0,683–0,817] | 0,096 [0,051–0,172] | 0,898 [0,857–0,934] | evet |
| Hipertansiyon (`htn_M1`) | deneysel | zamansal | Phase XXXVII (NHANES C 2003–04, kilitli tek sefer; hiçbir hedefte önceden kullanılmamış kişiler) | 2798 (1001) | 0,702 [0,675–0,729] | 0,766 [0,739–0,791] | 0,181 [0,164–0,199] | 0,875 [0,862–0,887] | hayır |
| Böbrek A (form) (`ckd_A`) | deneysel | iç test | Phase XXXV (NHANES I, kilitli tek sefer) | 4812 (716) | 0,293 [0,273–0,314] | 0,767 [0,734–0,796] | 0,323 [0,309–0,337] | 0,791 [0,773–0,809] | hayır |
| Böbrek B (+lab) (`ckd_B`) | deneysel | iç test | Phase XXXV (NHANES I, kilitli tek sefer) | 4812 (716) | 0,313 [0,291–0,335] | 0,754 [0,721–0,784] | 0,290 [0,276–0,304] | 0,805 [0,788–0,823] | hayır |

\* CAD Hungarian/VA satırları düzeltilmiş teknik tekrardır; kişiler önceden görülmüştür ve bu satırlar bağımsız dış doğrulama **değildir** (registry notu).

\*\* AF Phase XXXIII B: negatif sınıfta sinüs ritminin yanında diğer ritimler de vardır (havuz, ikincil analiz; kaynak `phase_xxxiii/results/b_results.csv`). Ritim bazında FPR: sinüs taşikardisi 0,181 [0,138–0,235] (n = 237), PVC 0,306 [0,206–0,430] (n = 62) (`b_rhythm_fpr.csv`). Precision örneklem bileşimine bağlı olduğu için, registry'nin A2 satırındaki kuralla aynı şekilde raporlanmaz.

AF dış doğrulama (A2) havuzunda CPSC-Extra kaynağında yalnız 4 negatif (SR) kayıt vardır; bu kaynak tek başına yorumlanamaz (`a2_results.csv`: "YORUMLANAMAZ (SR n=4)").

**Modeller ve aileleri** (registry): AF — LightGBM (12 öznitelik; 10 EKG aralık özniteliği + yaş, cinsiyet) · CAD —
lojistik regresyon + sigmoid kalibrasyon · Diyabet A/B — lojistik regresyon · Anemi — kalibre lojistik regresyon ·
KOAH — lojistik regresyon · Hipertansiyon — lojistik regresyon (RandomOverSampler) · Fibrozis — CatBoost · Osteoporoz —
lojistik regresyon · Böbrek A/B — LightGBM. Hedef tanımları, popülasyonlar ve model başına sınırlılıklar arayüzdeki
*Model kartları* ekranında ve registry'dedir.

## Mimari

```mermaid
flowchart LR
  U["Tarayıcı<br/>React + TS + Tailwind<br/>(durum yalnız bellekte)"] -- "/api (Vite vekili)" --> B["FastAPI backend<br/>127.0.0.1"]
  B --> S["Şema v2<br/>phase_xliv/registry/input_schema_v2.json"]
  B --> R["Model registry<br/>phase_xliii/registry/models.json"]
  R --> M["Donmuş modeller + eşikler<br/>(SHA256 yüklemeden önce doğrulanır)"]
  B --> E["Kilitli AF pipeline<br/>AF-ECGDELI-OCTAVE-v1<br/>(Octave + ECGDeli)"]
```

| uç nokta | görev |
|---|---|
| `GET /schema` | form tanımı: alanlar, birimler, aralıklar, koşullu sorular, bölümler, sabit uyarı metni |
| `GET /models` | uygulamada görünen modeller: hedef, popülasyon, kanıt katmanları, sınırlılıklar |
| `POST /eligibility` | canlı panel: model başına uygunluk ve eksik alanlar (**model çalıştırmaz**) |
| `POST /predict` | birim dönüşümü → doğrulama → uygunluk → dönüşümler → donmuş model → eşik üstü/altı |
| `POST /ecg/af` | WFDB `.hea` + `.dat`/`.mat` → ilk 10 sn → kilitli ECGDeli → 10 öznitelik → AF modeli |
| `GET /health` | registry, şema, model ve pipeline kilidi SHA256 durumu; paket sürümleri |

İlkeler:

- Model mantığı, birim dönüşümü ve uygunluk kararı backend'dedir. Frontend yalnız değeri ve seçilen birimi gönderir.
- Form şemadan dinamik üretilir. Sabit uyarı metninin tek kaynağı backend'dir.
- Sağlık verisi loglanmaz ve diske yazılmaz; tarayıcıda kalıcı saklanmaz (localStorage, sessionStorage ve IndexedDB
  kullanılmaz); analitik yoktur.

## Yöntem ve tekrarlanabilirlik

- **Kilitli protokol:** hedef, popülasyon, öznitelikler, bölme, baseline, model ve eşik seçim kuralı sonuç verisi
  açılmadan yazılır ve SHA256 ile kilitlenir.
- **Bölme ve seçim:** bölme kişi düzeyindedir, mümkünse zamansaldır. Ön işleme, hiperparametre ve eşik seçimi yalnız
  geliştirme verisinde yapılır.
- **Test:** test kümesi model ve eşik kilitlendikten sonra bir kez açılır.
- **Girdi kuralı:** hedefi tanımlayan ölçüm veya doğrudan türevi model girdisi olamaz. Her modelde klinik baseline
  zorunludur.
- **Uygulama:** modeller yeniden eğitilmez. Eşik, kalibrasyon, öznitelik sırası ve birimler değiştirilmez.
  Uygulamadaki öznitelik üretiminin geliştirme verisiyle birebirliği parity testleriyle denetlenir
  (`phase_xliv/03_tests.md`).
- **Faz bütünlüğü:** her faz kendi klasöründe çalışır. Önceki faz dosyaları salt okunurdur. Faz başında ve sonunda
  tüm ağacın SHA256 envanteri alınır.

Faz raporları: [Phase XLIII — registry](phase_xliii/PHASE_XLIII_REPORT.md) · [Phase XLIV — backend](phase_xliv/PHASE_XLIV_REPORT.md) ·
[Phase XLV — arayüz](phase_xlv/PHASE_XLV_REPORT.md) ·
[Phase XLVI — belgeler, model kartları, referans skor analizi](phase_xlvi/PHASE_XLVI_REPORT.md) ·
[Phase XLVII — arayüz kullanılabilirliği](phase_xlvii/PHASE_XLVII_REPORT.md).

## Kurulum ve çalıştırma

Depo, registry'deki 13 donmuş model dosyasını registry'deki göreli yollarda ve SHA256'ları registry ile aynı olarak
içerir. Ayrıca bazı pickle'ların yüklenmek için istediği 4 küçük yardımcı modül de depodadır
(`All_Disease_Improvement_Phase21/src/` ve `Clinical_Optimization_Phase25/src/` altındaki `common.py` ve
`pipeline_components.py`). Klonlanan depo **AF hariç** çalışır.

Gereksinimler: Windows, **Python 3.13.3** ve Node.js 22. Sunucu, Python ve paket sürümleri kilitli sürümlerden farklıysa
tüm modelleri devre dışı bırakır; eşdeğerlik yalnız bu sürümlerde gösterilmiştir.

```powershell
git clone https://github.com/Huseyinyagmur/disease-risk-prediction.git
cd disease-risk-prediction

# 1) Backend (127.0.0.1:8000)
cd app\backend
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock
.venv\Scripts\python.exe -B run_server.py --port 8000

# 2) Arayüz (ayrı terminal; 127.0.0.1:4173)
cd app\frontend
npm ci
npm run build
npm run preview
```

Beklenen `/health` sonucu (temiz klonda doğrulandı; `phase_xlv/03b_clean_clone.md`):

- 13 model dosyasının tamamı mevcuttur, SHA256'ları registry ile aynıdır ve yüklenebilir.
- Uygulamada görünen 11 modelin 11'i etkindir. Paket ve registry kontrolleri temizdir.
- **AF pipeline'ı** gerekçesiyle devre dışıdır ("Octave/ECGDeli AF çalışma ortamı yok …"), bu yüzden `status` değeri
  `degraded` olur. `POST /ecg/af` aynı gerekçeyle ABSTAIN döner; AF modeli EKG özniteliği olmadan çalışamaz.
  Canlı panelde AF satırı "Karar verilemez: Octave/ECGDeli AF çalışma ortamı yok" gösterir (Phase XLVI).
- Form tabanlı tüm modeller, canlı panel ve sonuç ekranı çalışır.

**AF (EKG) için ek kurulum.** AF modeli yalnız kilitli `AF-ECGDELI-OCTAVE-v1` pipeline'ı ile çalışır. Aşağıdakiler bu
depoda **yoktur**; sunucu başlangıçta hepsinin SHA256'sını kilit dosyasıyla doğrular:

- GNU Octave 10.3.0 (signal, statistics, image paketleriyle),
- ECGDeli v1.1 kaynak ağacı (GPL-3.0; [KIT-IBT/ECGdeli](https://github.com/KIT-IBT/ECGdeli)),
- kilitli pipeline dosyaları: `phase_xxviii/config/af_pipeline_lock.json`, `phase_xxviii/pipeline/af_pipeline_v1.py`,
  compat `.m` dosyaları ve vendored WFDB,
- "ilk 10 sn" ön adımının kaynak doğrulaması için `phase_xxix/scripts/t3_extract.py` ve
  `phase_xxxiii/scripts/t3_extract.py`.

Bunlar tam araştırma ağacında bulunur. Sürüm veya SHA256 uyuşmazsa AF devre dışı kalır.

Adım adım kılavuz ve sık hatalar: [app/docs/INSTALL.md](app/docs/INSTALL.md). Ayrıntılar: [app/backend/README.md](app/backend/README.md), [app/frontend/README.md](app/frontend/README.md).

## Testler

| paket | sonuç (Phase LIII, 2026-12-17; HEAD fe65cc9 + Phase LIII değişiklikleri) |
|---|---|
| Backend pytest (birim dönüşümleri, 46 dönüşüm, parity, gizlilik, AF uçtan uca, senaryolar) | 492 geçti, 5 strict-xfail (onaylı BMI yuvarlama ve osteoporoz yaş sınırı sınırlılığı; eşiğe çok yakın değerlerde karar değişebilir), 0 hata |
| Vitest + React Testing Library (sihirbaz, analiz seçimine göre alan filtreleme, terim sözlüğü, sade dil) | 253/253 (TypeScript kontrolü ve build hatasız) |
| Playwright uçtan uca (canlı backend): normal, eksik, birim hatası, kapsam dışı (AF ve karaciğer sertliği), gizlilik, mobil yerleşim (375/768/1440 px), axe erişilebilirlik + klavye | 40/40 (axe: 30 taramada ihlal 0) |

Raporlar: [phase_xliv/03_tests.md](phase_xliv/03_tests.md), [phase_xlv/02_tests.md](phase_xlv/02_tests.md), [phase_xlvi/PHASE_XLVI_REPORT.md](phase_xlvi/PHASE_XLVI_REPORT.md), [phase_xlvii/PHASE_XLVII_REPORT.md](phase_xlvii/PHASE_XLVII_REPORT.md), [phase_li/PHASE_LI_REPORT.md](phase_li/PHASE_LI_REPORT.md), [phase_lii/PHASE_LII_REPORT.md](phase_lii/PHASE_LII_REPORT.md), [phase_liii/PHASE_LIII_REPORT.md](phase_liii/PHASE_LIII_REPORT.md).

## Depo içeriği

| klasör | içerik |
|---|---|
| `app/backend/` | FastAPI sunucusu, yapılandırma, pytest paketi |
| `app/frontend/` | React arayüzü, Vitest ve Playwright testleri, örnek EKG kayıtları |
| `phase_xliii/` | model registry (`registry/models.json`), v1 giriş şeması, denetim |
| `phase_xliv/` | backend fazı: şema v2, parity, ortam eşdeğerliği, testler |
| `phase_xlv/` | arayüz fazı: raporlar, ekran görüntüleri, AF süre analizi, test sonuçları |
| `docs/assets/` | README görselleri (registry'den üretilmiş) |
| registry model yolları (13 `.joblib`) | donmuş modeller; registry'deki göreli yollarda, SHA256 registry ile aynı (ör. `phase_xlii/models/`, `phase_xxxv/models/`, `All_Disease_Improvement_Phase21/models/`) |
| `All_Disease_Improvement_Phase21/src/`, `Clinical_Optimization_Phase25/src/` | yalnız pickle yüklemesinin istediği `common.py` ve `pipeline_components.py` |
| `LICENSE` | MIT (kod) |

## Veri kaynakları ve lisanslar

### Kod

Bu depodaki kod [MIT lisansı](LICENSE) ile yayımlanır. MIT lisansı aşağıdaki veri setlerini ve üçüncü taraf
yazılımları kapsamaz; onlar kendi lisanslarına tabidir. Depodaki donmuş model dosyaları bu veri setlerinden
eğitilmiştir; kullanımda ilgili veri setine atıf yapılmalıdır.

### Veri setleri

| veri seti | kullanıldığı modeller | lisans | atıf |
|---|---|---|---|
| **NHANES** (CDC/NCHS) | diyabet A/B, böbrek A/B, hipertansiyon, karaciğer fibrozisi, osteoporoz, anemi, KOAH | Kamuya açık (public-use) ABD federal verisi; genel olarak kamu malı kabul edilir. Bu kontrolde NCHS sayfalarında açık bir "public domain" ifadesi bulunamadı. NCHS Veri Kullanıcı Sözleşmesi geçerlidir: veriler yalnız istatistiksel raporlama ve analiz için kullanılabilir, kişi kimliği tespit edilmeye çalışılamaz. | Centers for Disease Control and Prevention (CDC), National Center for Health Statistics (NCHS). National Health and Nutrition Examination Survey Data. Hyattsville, MD: U.S. Department of Health and Human Services, CDC (ilgili döngü yılları). *Yaygın atıf biçimidir; NCHS sayfasında bu kontrolde doğrulanamadı.* |
| **PTB-XL** 1.0.3 (PhysioNet) | AF (geliştirme, iç test); depodaki 2 örnek EKG | CC BY 4.0 | Wagner P, Strodthoff N, Bousseljot R, Samek W, Schaeffter T. PTB-XL, a large publicly available electrocardiography dataset (version 1.0.3). PhysioNet, 2022. [doi:10.13026/kfzx-aw45](https://doi.org/10.13026/kfzx-aw45) · Wagner P, et al. PTB-XL: A Large Publicly Available ECG Dataset. *Scientific Data*, 2020. [doi:10.1038/s41597-020-0495-6](https://doi.org/10.1038/s41597-020-0495-6) |
| **PhysioNet/CinC Challenge 2021** 1.0.3 (CPSC2018, CPSC-Extra, Chapman-Shaoxing, Georgia) | AF dış doğrulama | CC BY 4.0 | Reyna M, Sadr N, Gu A, Perez Alday EA, Liu C, Seyedi S, Shah A, Clifford G. Will Two Do? Varying Dimensions in Electrocardiography: The PhysioNet/Computing in Cardiology Challenge 2021 (version 1.0.3). PhysioNet, 2022. [doi:10.13026/34va-7q14](https://doi.org/10.13026/34va-7q14) · Reyna MA, et al. Will Two Do? … 2021 Computing in Cardiology (CinC), Brno, 2021. [doi:10.23919/CinC53138.2021.9662687](https://doi.org/10.23919/CinC53138.2021.9662687) |
| **UCI Heart Disease** | CAD (Cleveland; Hungarian ve VA teknik tekrar) | CC BY 4.0 | Janosi A, Steinbrunn W, Pfisterer M, Detrano R. Heart Disease [Dataset]. UCI Machine Learning Repository, 1989. [doi:10.24432/C52P4X](https://doi.org/10.24432/C52P4X) |
| **Mendeley Data** — RIP3 kalp yetmezliği verisi | kalp yetmezliği (`hf_S2_BASIC_LAB`; yalnız registry'de, uygulamada yok) | CC BY 4.0 | Zhang S. Data for: Plasma Level of Receptor-Interacting Protein Kinase-3 as a Potential Biomarker for Diagnosis and Prognosis in Heart Failure. Mendeley Data, V1, 2020. [doi:10.17632/7v4w66wxj8.1](https://doi.org/10.17632/7v4w66wxj8.1) |

PhysioNet kaynaklarının istediği standart PhysioNet atfı: Pollard T, Moody BE, Lehman L, Gow B, Fernandes C, Xie C,
Johnson A, Mark RG, Heldt T. PhysioNet as a global platform for biomedical research. *Nature Health*, 2026.
[doi:10.1038/s44360-026-00096-z](https://doi.org/10.1038/s44360-026-00096-z).

Depodaki veri: iki PTB-XL örnek EKG kaydı (`app/frontend/public/samples/`) ve parity raporlarında NHANES kamuya açık
verisinden türetilmiş az sayıda kişi düzeyi değer. Bunların dışında ham veri yoktur.

### Üçüncü taraf yazılım (depoda yok)

- **ECGDeli v1.1** — GPL-3.0 (yerel kopyadaki `LICENSE.txt` ve [KIT-IBT/ECGdeli](https://github.com/KIT-IBT/ECGdeli)
  deposu). AF pipeline'ı ECGDeli'yi Octave'da ayrı bir süreç olarak çalıştırır; ECGDeli bu depoya konmamıştır. Atıf:
  Pilia N, Nagel C, Lenis G, Becker S, Dössel O, Loewe A. ECGdeli — An Open Source ECG Delineation Toolbox for MATLAB.
  *SoftwareX*, 13:100639, 2021. [doi:10.1016/j.softx.2020.100639](https://doi.org/10.1016/j.softx.2020.100639)
- **GNU Octave** — kendi lisansıyla ayrıca kurulur; depoda yoktur.
- Python ve npm paketleri kendi lisanslarına tabidir (`app/backend/requirements.lock`, `app/frontend/package-lock.json`).

## Sınırlılıklar

- Kararlar araştırma sınıflamasıdır, klinik karar değildir. Negatif sonuç hastalığı dışlamaz.
- Birçok model yalnız iç test kanıtına sahiptir ve araştırma hedeflerini sağlamaz (tablo). Farklı kaynaktan dış
  doğrulama yalnız AF'de vardır (PhysioNet Challenge 2021). Anemideki dış doğrulama farklı NHANES döngülerindendir ve
  bağımsız kurum doğrulaması değildir (registry notu).
- AF modeli yalnız AF ile sinüs ritmini ayırır; diğer ritimlerde yanlış pozitif oranı daha yüksektir. Uzun kayıtlarda
  yalnız ilk 10 saniye değerlendirilir.
- Uygulama tek kullanıcılı ve yalnız localhost içindir; kimlik doğrulama yoktur.
- Model başına ayrıntılı sınırlılıklar registry'de ve arayüzdeki model kartlarındadır.
