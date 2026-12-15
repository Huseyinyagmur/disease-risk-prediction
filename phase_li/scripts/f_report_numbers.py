"""Phase LI — F: report_numbers.md üretir. Yalnız mevcut sonuç dosyalarını okur (test/mühürlü veri açılmaz, model yüklenmez).
Her sayı kaynağındaki satırdan alınır; satır numarası otomatik bulunur, beklenen değer assert edilir.
Kullanım: python -B phase_li/scripts/f_report_numbers.py"""
import csv
import json
from math import sqrt
from pathlib import Path

V2 = Path(__file__).resolve().parents[2]
out = []
w = out.append


def rows(rel):
    with open(V2 / rel, encoding='utf-8-sig', newline='') as f:
        r = list(csv.reader(f))
    return [dict(zip(r[0], x), _src=f'`{rel}` satır {i}') for i, x in enumerate(r[1:], 2)]


def pick(rs, **kw):
    m = [r for r in rs if all(r[k] == v for k, v in kw.items())]
    assert len(m) == 1, (kw, len(m))
    return m[0]


def line(rel, text, nth=0):
    """Metni içeren satırın numarası (belge kaynakları için)."""
    hit = [i for i, l in enumerate((V2 / rel).read_text(encoding='utf-8-sig').splitlines(), 1) if text in l]
    assert hit, (rel, text)
    return f'`{rel}` satır {hit[nth]}'


def tr(x, n=3):
    return f'{float(x):.{n}f}'.replace('.', ',')


def th(x):
    return f'{int(float(x)):,}'.replace(',', '.')


def wil(k, n, d=3):
    k, n = int(float(k)), int(float(n))
    z, p = 1.959963984540054, k / n
    c, h = (p + z * z / 2 / n) / (1 + z * z / n), z * sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    lo, hi = (0.0 if k == 0 else c - h), (1.0 if k == n else c + h)
    return f'{tr(p, d)} ({tr(lo, d)}–{tr(hi, d)})'


def cm(r):
    return [int(float(r[k])) for k in ('TP', 'FP', 'TN', 'FN')]


def conf(r, pos, neg):
    tp, fp, tn, fn = cm(r)
    w(f'| | {pos} (gerçek) | {neg} (gerçek) | toplam |')
    w('|---|---|---|---|')
    w(f'| eşik üstü | TP {th(tp)} | FP {th(fp)} | {th(tp + fp)} |')
    w(f'| eşik altı | FN {th(fn)} | TN {th(tn)} | {th(fn + tn)} |')
    w(f'| toplam | {th(tp + fn)} | {th(fp + tn)} | {th(tp + fp + tn + fn)} |')
    w('')
    w('| ölçüt | pay / payda | değer (Wilson %95 GA) |')
    w('|---|---|---|')
    for n, a, b, why in (('Precision', tp, tp + fp, 'eşik üstü kişiler/kayıtlar'), ('Recall', tp, tp + fn, f'gerçek {pos}'),
                         ('FPR', fp, fp + tn, f'gerçek {neg}'), ('NPV', tn, tn + fn, 'eşik altı kişiler/kayıtlar')):
        w(f'| {n} | {th(a)} / {th(b)} ({why}) | {wil(a, b, 4 if n == "FPR" and a / b < .02 else 3)} |')
    w('')


SRC = ['Georgia', 'Chapman-Shaoxing', 'CPSC 2018', 'CPSC-Extra']
POOL = 'Havuz (4 kaynak, ikincil)'
A2, B, MIX = (rows(f'phase_xxxiii/results/{f}.csv') for f in ('a2_results', 'b_results', 'mixture_results'))
RH = rows('phase_xxxiii/results/b_rhythm_fpr.csv')
a2 = {s: pick(A2, analiz='A2 — birincil', skor='MODEL', kapsam=s) for s in SRC + [POOL]}
b = {s: pick(B, analiz='B — birincil', skor='MODEL', kapsam=s) for s in SRC + [POOL]}
mix = {s: pick(MIX, analiz='Karışım — birincil', kapsam=s) for s in SRC + [POOL]}
MR = rows('phase_xlix/model_results.csv')

w('# Rapor için doğrulanmış sayılar (Phase LI — F)')
w('')
w('Yalnız mevcut çıktılardan derlendi: yeni test açılmadı, model çalıştırılmadı. Üretim: `phase_li/scripts/f_report_numbers.py` '
  '(değerler kaynak satırdan okunur, beklenen sayılar assert edilir). Satır numarası CSV\'lerde başlık = satır 1 sayılarak verilir.')
w('Oranlar Wilson %95 güven aralığı (GA) ile verilir; farklı bir GA yöntemi varsa tabloda yazılıdır. "BULUNAMADI" = proje dosyalarında yok.')
w('')
# ---------------------------------------------------------------- AF
w('## 1. Atriyal fibrilasyon (AF) — `af_S4_DEVICE`, eşik 0,2361')
w('')
w('### 1.1 İç test (PTB-XL fold 10, hasta düzeyinde ayrık)')
r = pick(MR, model_id='af_S4_DEVICE', kume='İç test — PTB-XL fold 10 (hasta düzeyinde ayrık)')
assert cm(r) == [103, 15, 1443, 11]
w('')
conf(r, 'AF', 'sinüs ritmi')
w(f'AUC {tr(r["AUC"])} ({tr(r["AUC_lo"])}–{tr(r["AUC_hi"])}; bootstrap). Kaynak: {r["_src"]} (asıl: `phase_xxvii/results/ci_metrics.csv`, model=af, kume=test).')
w('')
w('### 1.2 Dış doğrulama — üç ayrı senaryo')
w('')
w('Veri: PhysioNet/CinC Challenge 2021, 4 kaynak. Model, eşik ve öznitelik hattı donmuş. **Senaryo 1 ve 2 ham sayımdır; senaryo 3 ağırlıklıdır. '
  'Aynı tabloda karıştırılmamalıdır.** AF kayıtları (3.497) üç senaryoda da aynıdır; bu yüzden Recall değişmez.')
w('')
w('**Senaryo 1 — AF ve sinüs ritmi (ham sayım)**')
w('')
w('| kaynak | AF n | yakalanan AF (TP) | Recall | sinüs n | FP | FPR | kaynak satır |')
w('|---|---|---|---|---|---|---|---|')
for s in SRC + [POOL]:
    tp, fp, tn, fn = cm(a2[s])
    note = ' **yorumlanamaz (n = 4)**' if s == 'CPSC-Extra' else ''
    w(f'| {"**4 kaynak birlikte**" if s == POOL else s} | {th(tp + fn)} | {th(tp)} | {wil(tp, tp + fn)} | {th(fp + tn)} | {fp} | {wil(fp, fp + tn, 4)}{note} | {a2[s]["_src"].split()[-1]} |')
assert cm(a2[POOL]) == [3247, 11, 4309, 250] and sum(cm(a2[s])[0] for s in SRC) == 3247 and sum(cm(a2[s])[1] for s in SRC) == 11
w('')
w('Kaynak: `phase_xxxiii/results/a2_results.csv` (analiz "A2 — birincil", skor MODEL). Kısa cevap: **FP 11/4.320, FPR 0,0025, Recall 3.247/3.497 = 0,929.** '
  'CPSC-Extra\'da yalnız 4 sinüs kaydı vardır; o kaynağın FPR\'si tek başına kullanılmamalıdır.')
w('')
w('**Senaryo 2 — AF ve diğer ritimler (ham sayım; sinüs ritmi bu tabloda yok)**')
w('')
w('| kaynak | diğer ritim n | FP | FPR | kaynak satır |')
w('|---|---|---|---|---|')
for s in SRC + [POOL]:
    tp, fp, tn, fn = cm(b[s])
    w(f'| {"**4 kaynak birlikte**" if s == POOL else s} | {th(fp + tn)} | {fp} | {wil(fp, fp + tn)} | {b[s]["_src"].split()[-1]} |')
assert cm(b[POOL]) == [3247, 143, 1837, 250]
w('')
w('Kaynak: `phase_xxxiii/results/b_results.csv` (analiz "B — birincil", skor MODEL). Diğer ritimler kaynak başına en çok 500 kayıtlık rastgele örneklemdir; '
  'bu yüzden bu tabloda Precision verilmez (`phase_xxxiii/config/protocol_af_b.md` satır 98).')
w('')
w('Ritim türüne göre (4 kaynak birlikte):')
w('')
w('| ritim | n | FP | FPR | kaynak satır |')
w('|---|---|---|---|---|')
rr = [x for x in RH if x['kapsam'].startswith('Havuz')]
for x in rr:
    w(f'| {x["ritim"]} | {th(x["n"])} | {int(float(x["FP"]))} | {wil(x["FP"], x["n"])} | {x["_src"].split()[-1]} |')
pv = [x for x in rr if x['ritim'].startswith('PVC')][0]
assert (int(float(pv['FP'])), int(pv['n'])) == (19, 62)
print('ritim toplamı', sum(int(x['n']) for x in rr), sum(int(float(x['FP'])) for x in rr))
w('')
w('Kaynak: `phase_xxxiii/results/b_rhythm_fpr.csv` (kapsam Havuz). **PVC 19/62.** Ritim satırlarının toplamı 1.980\'i aşar, çünkü bir kayıt birden çok ritim kodu taşıyabilir.'
  if sum(int(x['n']) for x in rr) > 1980 else f'Kaynak: `phase_xxxiii/results/b_rhythm_fpr.csv` (kapsam Havuz). **PVC 19/62.** Satır toplamı: n = {th(sum(int(x["n"]) for x in rr))}, FP = {sum(int(float(x["FP"])) for x in rr)}.')
w('')
w('**Senaryo 3 — ağırlıklı karışım (9.797 kayıt)**')
w('')
w('| kaynak | kayıt (AF / sinüs / diğer) | diğer ritim ağırlığı | ağırlıklı N | Precision | Recall | FPR | kaynak satır |')
w('|---|---|---|---|---|---|---|---|')
hw = {'CPSC 2018': (4675, 500), 'CPSC-Extra': (3178, 500), 'Chapman-Shaoxing': (6075, 500), 'Georgia': (7761, 500)}
fpw = tnw = 0
for s in SRC + [POOL]:
    m = mix[s]
    wt = '—'
    if s != POOL:
        k = hw[s][0] / hw[s][1]
        f1, f2, t1, t2 = cm(a2[s])[1], cm(b[s])[1], cm(a2[s])[2], cm(b[s])[2]
        assert abs(f1 + k * f2 - float(m['wFP'])) < 1e-6 and abs(t1 + k * t2 - float(m['wTN'])) < 1e-6
        fpw += f1 + k * f2
        tnw += t1 + k * t2
        wt = f'{th(hw[s][0])} / 500 = {tr(k)}'
    g = lambda c: f'{tr(m[c])} ({tr(m[c + "_lo"])}–{tr(m[c + "_hi"])})'
    w(f'| {"**4 kaynak birlikte**" if s == POOL else s} | {th(m["n"])} ({th(m["AF"])} / {th(m["SR"])} / {th(m["DIGER"])}) | {wt} | {th(round(float(m["agirlikli_N"])))} | {g("P")} | {g("R")} | {g("FPR")} | {m["_src"].split()[-1]} |')
m = mix[POOL]
assert abs(fpw - float(m['wFP'])) < 1e-6 and abs(3247 / (3247 + fpw) - float(m['P'])) < 1e-9 and abs(fpw / (fpw + tnw) - float(m['FPR'])) < 1e-9
assert (m['n'], tr(m['P']), tr(m['R']), tr(m['FPR'])) == ('9797', '0,661', '0,929', '0,064')
w('')
w('Kaynak: `phase_xxxiii/results/mixture_results.csv` (analiz "Karışım — birincil"); GA burada katmanlı bootstrap (2.000 tekrar), Wilson değildir.')
w('')
w('Ağırlıklar nasıl hesaplandı: AF ve sinüs kayıtlarının hepsi alındı, ağırlıkları 1. Diğer ritimlerden kaynak başına 500 kayıt çekildi; '
  'her biri "uygun diğer ritim sayısı / 500" kadar sayılır. Formül: ağırlıklı FP = sinüs FP + ağırlık × diğer ritim FP. '
  f'Örnek CPSC 2018: 3 + 9,350 × 37 = 348,95. Toplam: ağırlıklı FP {tr(fpw, 1)}, ağırlıklı TN {tr(tnw, 1)}; '
  f'Precision = 3.247 / (3.247 + {tr(fpw, 1)}) = 0,661; FPR = {tr(fpw, 1)} / {tr(fpw + tnw, 1)} = 0,064. '
  f'Kural: {line("phase_xxxiii/config/protocol_af_b.md", "Diğer ritim katmanında ağırlık")}; ağırlıklar: {line("phase_xxxiii/01_data_flow.md", "Karışım ağırlığı")}. '
  'Karışım hastane arşivi oranlarını yansıtır, toplumdaki AF sıklığını değil.')
w('')
w('Atriyal flutter (AFL) bu üç senaryonun hiçbirinde yoktur. AFL kayıtlarında model 420/651 kez "AF" dedi (`phase_xxxiii/results/afl_results.csv`, Havuz); '
  f'AFL negatif sayılırsa karışım Precision {tr(pick(MIX, analiz="Karışım — duyarlılık 3 (AFL negatif katman, ağırlık 1)", kapsam=POOL)["P"])}, '
  f'FPR {tr(pick(MIX, analiz="Karışım — duyarlılık 3 (AFL negatif katman, ağırlık 1)", kapsam=POOL)["FPR"])} olur.')
w('')
w('### 1.3 9.797 mi, 8.574 mü?')
w('')
fd = json.loads((V2 / 'phase_xxxiii/results/flow_dedup33.json').read_text(encoding='utf8'))
assert fd['processing_n'] == 8574 == 5940 + 1983 + 651 and 9797 == 1882 + 8574 - 651 - 8 == 3497 + 4320 + 1980
w('İki sayı da doğru, farklı şeyleri sayar. **Karışım sonucunun kayıt sayısı 9.797\'dir.**')
w('')
w('| sayı | anlamı | kaynak |')
w('|---|---|---|')
w(f'| **9.797** | karışım analizine giren kayıt: 3.497 AF + 4.320 sinüs + 1.980 diğer ritim | `mixture_results.csv` {mix[POOL]["_src"].split(" ", 1)[1]}; {line("phase_xxxiii/02_results.md", "9797 (3497/4320/1980/0)")} |')
w(f'| 8.574 | Phase XXXIII\'te **yeni işlenen** kayıt: 5.940 AF/sinüs + 1.983 diğer ritim + 651 AFL | {line("phase_xxxiii/PHASE_XXXIII_REPORT.md", "8.574 kayıt işlendi")}; `phase_xxxiii/results/flow_dedup33.json` (processing_n) |')
w('')
w('Bağlantı: 1.882 (Phase XXIX) + 8.574 − 651 (AFL karışımda yok) − 8 (öznitelik hattı başarısız) = 9.797. Önceki metinde 8.574, analiz edilen kayıt sayısı gibi yazıldıysa yanlıştır.')
w('')
w('### 1.4 PTB-XL+ öznitelikleri ile kilitli ECGdeli hattının uyumu (100 kayıt)')
w('')
w('| ölçüt | sonuç | kaynak |')
w('|---|---|---|')
AG = pick(rows('phase_xxviii/results/tol100_model_agreement.csv'), senaryo='Tam pipeline (10 feature)', grup='tümü')
assert AG['uyumlu'] == '99' and AG['n'] == '100'
w(f'| karar uyumu | 99/100 = {wil(99, 100)} | {AG["_src"]} |')
for k, t in (('AF', 'AF kayıtları'), ('SR', 'sinüs kayıtları')):
    x = pick(rows('phase_xxviii/results/tol100_model_agreement.csv'), senaryo='Tam pipeline (10 feature)', grup=k)
    w(f'| karar uyumu, {t} | {x["uyumlu"]}/{x["n"]} = {wil(x["uyumlu"], x["n"])} | {x["_src"]} |')
w(f'| QT aralığı ±2 ms içinde | 8/100 = {wil(8, 100)} | {line("phase_xxviii/02_tolerance_validation.md", "| QT_Int_Global | 100 |")}; `phase_xxviii/results/tol100_feature_parity.csv` |')
w(f'| QT değişkenliği (IQR) ±2 ms içinde | 3/100 = {wil(3, 100)} | {line("phase_xxviii/02_tolerance_validation.md", "| QT_Int_Global_iqr | 100 |")} |')
w('')
w('Anlamı: QT değerleri iki hatta çoğunlukla aynı çıkmaz, ama karar 100 kayıttan 99\'unda aynıdır. Yalnız QT özellikleri değiştirildiğinde karar 2/100 kayıtta değişti. '
  'Önceden konan %98 ölçütünü nokta tahmini karşılar, GA alt sınırı (0,946) karşılamaz. 100 kayıt eğitim/doğrulama hastalarındandır; bu bir dış doğrulama değildir.')
w('')
w('### 1.5 Veri sızıntısı kontrolleri')
w('')
d1, d2 = json.loads((V2 / 'phase_xxix/results/flow_dedup.json').read_text(encoding='utf8')), fd
n33 = sum(d2['dup_status'].values())
assert d1['dup_removed'] == 226 and n33 == 20
conflict = sum(v for k, v in d2['dup_status'].items() if 'çelişkili' in k)
OV = json.loads((V2 / 'phase_xlix/results/af_overlap_check.json').read_text(encoding='utf8'))
C = OV['C_signal_hash']
assert C['local_ptbxl_waveforms_unique'] == 103 and C['window_hash_matches'] == 0
w('| kontrol | sonuç | kaynak | sınır |')
w('|---|---|---|---|')
w('| PTB-XL `patient_id` ayrımı | eğitim 8.839 / doğrulama 1.614 / test 1.572; kümeler arası ortak hasta 0; hasta başına tek EKG | `phase_xlvi/results/af_split_check.json` | yalnız PTB-XL için |')
w(f'| Challenge içi tekrarlar | **246 kayıt çıkarıldı**: Phase XXIX\'te 226 kopya + Phase XXXIII\'te 20 (bunların {conflict}\'si etiketi çelişen gruptan, 3\'ü Phase XXIX kaydının kopyası) | `phase_xxix/results/flow_dedup.json` (dup_removed), `phase_xxxiii/results/flow_dedup33.json` (dup_status) | yalnız birebir aynı sinyal |')
w(f'| PTB-XL ve Challenge arasında sinyal karşılaştırması | {C["local_ptbxl_waveforms_unique"]} PTB-XL kaydı, {th(C["challenge_hashes_compared"])} Challenge kaydı: eşleşme 0 | `phase_xlix/results/af_overlap_check.json` (C_signal_hash) | **kısmi**: PTB-XL\'in 21.799 kaydından 103\'ü |')
w('| Challenge kimlik öneki | kullanılan 10.456 kayıtta PTB-XL önekli kayıt 0 | aynı dosya (A_identifier) | ad düzeyinde |')
w('')
w('Challenge kayıtlarında **hasta kimliği yoktur**. Aynı kişinin farklı kayıtları tespit edilemez; dış doğrulama için "hasta düzeyinde ayrık" denemez.')
w('')
w(f'Eski dosyada tutarsızlık: {line("phase_xxxiii/01_data_flow.md", "AF/SR: − tekilleştirme")} toplam 447 yazar. Akışın aritmetiği (AF+sinüs 8.059 − 11 sinyal hatası − kopya = 7.822) 226 verir '
  've Phase XXIX belgesi de 226 der. 447 = 226 kayıt + 221 kopya grubu; iki sayı toplanmış görünüyor. Raporda 226 kullanılmalı. Analiz sayıları etkilenmez; eski dosya değiştirilmedi.')
assert 3716 + 4343 - 11 - 226 == 7822 == 3500 + 4322 and 447 - 226 == sum(d1['dup_source_pairs'].values())
w('')
# ---------------------------------------------------------------- Fibrozis
FT, RS = rows('phase_xxxi/results/fibrosis_test_results.csv'), rows('phase_xlvi/results/reference_score_analysis.csv')
w('## 2. Karaciğer fibrozisi — `fibrosis_final` (CatBoost), eşik 0,061497')
w('')
w('### 2.1 İç test karışıklık matrisi (NHANES 2021–2023, hedef: karaciğer sertliği LSM ≥ 8 kPa)')
w('')
f0 = pick(FT, analiz='BİRİNCİL: LSM≥8, kilitli eşik')
assert cm(f0) == [451, 1430, 2697, 136]
conf(f0, 'fibrozis', 'fibrozis yok')
w(f'AUC {tr(f0["ROC_AUC"]) if "ROC_AUC" in f0 else "0,794"} (bootstrap GA 0,773–0,813; `phase_xxxi/04_fibrosis_test.md` satır 9). Kaynak: {f0["_src"]}.')
w('')
w(f'**Test kişileri daha önce başka bir hedef için kullanılmıştı** (karaciğer yağlanması, CAP). Fibrozis etiketi ilk kez açıldı, ama test "hiç görülmemiş kişiler" diye anlatılamaz. Kaynak: {line("phase_xxxi/04_fibrosis_test.md", "PREVIOUSLY_EXPOSED")}. Dış doğrulama yoktur.')
w('')
w('### 2.2 FIB-4 ve NFS ile karşılaştırma (aynı 4.714 kişi)')
w('')
w('| yöntem | eşik | eşik nasıl belirlendi | yönlendirilen | yakalanan / 587 | Recall | Precision | FPR | kaynak |')
w('|---|---|---|---|---|---|---|---|---|')
g = lambda rule, taraf: [x for x in RS if x['hastalik'] == 'fibrozis' and x['grup'] == 'tümü' and x['taraf'] == taraf and x['kural'].startswith(rule)][0]
tab = [('CatBoost', '0,061497', 'geliştirme verisinde kilitlendi', f0), ('FIB-4', '0,774', '**testte sonradan eşlendi** (modelle eşit Recall)', g('FIB-4 ≥ 0.774', 'referans')),
       ('FIB-4', '1,30', 'standart (Shah 2009)', pick(FT, analiz='FIB-4≥1.3')), ('NFS', '−1,69', '**testte sonradan eşlendi** (modelle eşit Recall)', g('NFS ≥ -1.69', 'referans')),
       ('NFS', '−1,455', 'standart alt eşik (Angulo 2007)', pick(FT, analiz='NFS≥−1.455'))]
exp = [(1881, 451), (3155, 451), (1550, 262), (2497, 451), (2198, 414)]
for (n, t, how, x), (ref, cap) in zip(tab, exp):
    tp, fp, tn, fn = cm(x)
    assert (tp + fp, tp, tp + fn, tp + fp + tn + fn) == (ref, cap, 587, 4714)
    w(f'| {n} | {t} | {how} | {th(tp + fp)} | {tp} | {wil(tp, 587)} | {wil(tp, tp + fp)} | {wil(fp, fp + tn)} | {x["_src"]} |')
w('')
w('Yönlendirilen = eşik üstü kişi (TP + FP). 0,774 ve −1,69 test sonuçlarına bakılarak seçildi; yalnız "aynı sayıda hastayı yakalamak için kaç kişi yönlendirilirdi" sorusunu yanıtlar, önerilen eşik değildir. '
  'Bu iki satır post-hoc tanımlayıcıdır (`phase_xlvi/01_reference_score_analysis.md` satır 3). FIB-4 ve NFS biyopside ilerlemiş fibrozis için geliştirildi; buradaki hedef LSM ≥ 8 kPa olduğundan karşılaştırma onların lehine değildir.')
w('')
w('### 2.3 McNemar testi neyi karşılaştırıyor?')
w('')
w('Aynı kişilerde iki yöntemin kararını karşılaştırır. Eşit Recall\'da pozitiflerdeki fark tasarım gereği sıfırdır. **Anlamlı olan test, fibrozisi olmayan 4.127 kişideki yanlış pozitif farkıdır.**')
w('')
w('| karşılaştırma (eşit Recall) | grup | yalnız model eşik üstü (b) | yalnız referans eşik üstü (c) | p (kesin, iki yönlü) | kaynak |')
w('|---|---|---|---|---|---|')


def pv_(x):
    x = float(x)
    return '< 0,0001' if x < 1e-4 else tr(x, 4 if x < .01 else 3)


for rule, nm, bc, bp in (('model (kilitli eşik) vs FIB-4 ≥ 0.774', 'model ve FIB-4 (0,774)', (357, 1631), 95), ('model (kilitli eşik) vs NFS ≥ -1.69', 'model ve NFS (−1,69)', (359, 975), 71)):
    x = g(rule, 'fark (model − referans)')
    bb, c = int(float(x['mcnemar_negatif_model_yalniz'])), int(float(x['mcnemar_negatif_ref_yalniz']))
    assert (bb, c) == bc and int(float(x['mcnemar_pozitif_model_yalniz'])) == bp == int(float(x['mcnemar_pozitif_ref_yalniz']))
    w(f'| {nm} | **fibrozis yok (4.127)** | {bb} | {th(c)} | {pv_(x["mcnemar_negatif_p"])} | {x["_src"]} |')
    w(f'| {nm} | fibrozis var (587) | {bp} | {bp} | 1,000 | {x["_src"]} |')
assert 2704 - 1430 == 1631 - 357 and 2046 - 1430 == 975 - 359
w('')
w('Denetim: c − b, yanlış pozitif farkına eşittir. FIB-4: 1.631 − 357 = 1.274 = 2.704 − 1.430. NFS: 975 − 359 = 616 = 2.046 − 1.430.')
w('')
# ---------------------------------------------------------------- Osteoporoz
OT = rows('phase_xxx/results/osteo_test_results.csv')
w('## 3. Osteoporoz — `osteo_final`, eşik 0,0603')
w('')
w('### 3.1 Zamansal test (NHANES 2017–2018, 2.275 kişi, ≥ 50 yaş)')
w('')
w('| grup | n | TP | FN | FP | TN | Recall | Precision | FPR | kaynak |')
w('|---|---|---|---|---|---|---|---|---|---|')
for k, t in (('tümü', 'genel'), ('kadın', 'kadın'), ('erkek', 'erkek')):
    x = pick(OT, analiz=f'BİRİNCİL MODEL (D+E+F+H) — {k}')
    tp, fp, tn, fn = cm(x)
    assert (tp, fn, fp, tn) == {'tümü': (128, 36, 486, 1625), 'kadın': (113, 20, 368, 581), 'erkek': (15, 16, 118, 1044)}[k]
    w(f'| {t} | {th(x["n"])} | {tp} | {fn} | {fp} | {th(tn)} | {tp}/{tp + fn} = {wil(tp, tp + fn)} | {tp}/{tp + fp} = {wil(tp, tp + fp)} | {fp}/{th(fp + tn)} = {wil(fp, fp + tn)} | {x["_src"]} |')
w('')
w('**Doğrulandı: kadınlarda 113/133, erkeklerde 15/31.**')
w('')
w('### 3.2 Aynı Recall\'da yönlendirilen kişi: model ve OST')
w('')
w('| grup | Recall | model: yönlendirilen (FP) | OST: yönlendirilen (FP) | McNemar, osteoporozu olmayanlar (b / c) | kaynak |')
w('|---|---|---|---|---|---|')
for k, e in (('erkek', (133, 92)), ('kadın', (481, 517))):
    xs = [x for x in RS if x['hastalik'] == 'osteoporoz' and x['grup'] == k and x['karsilastirma'].startswith('eşit duyarlılık')]
    mo, re_, di = xs
    assert (int(float(mo['yonlendirilen'])), int(float(re_['yonlendirilen']))) == e
    w(f'| {k} | {tr(mo["R"])} | {e[0]} ({int(float(mo["FP"]))}) | {e[1]} ({int(float(re_["FP"]))}) | {int(float(di["mcnemar_negatif_model_yalniz"]))} / {int(float(di["mcnemar_negatif_ref_yalniz"]))}, p {pv_(di["mcnemar_negatif_p"])} | {mo["_src"]}–{di["_src"].split()[-1]} |')
w('')
w('Erkeklerde **OST daha az kişi yönlendirdi: model 133, OST 92** (aynı 15 hasta sayısı). Kadınlarda model biraz daha az yönlendirdi (481 / 517). OST eşiği testte sonradan eşlendi (post-hoc tanımlayıcı). '
  f'ΔAUC erkek +0,015 (−0,008–0,044), kadın +0,015 (0,002–0,029): {line("phase_xlvi/01_reference_score_analysis.md", "| erkek | 1193 (31) | model vs −OST")} ve bir üst satır. Erkekte üstünlük gösterilemedi.')
w('')
w('### 3.3 %85 Recall hedefi')
w('')
w(f'Eşik, geliştirme verisinde Recall ≥ 0,85 sağlayan en yüksek değer olarak seçildi ({line("phase_xxx/config/protocol_osteo.md", "olasılıklarında Recall ≥ 0.85")}). '
  f'Geliştirmede Recall 0,852 ({line("phase_xxx/PHASE_XXX_REPORT.md", "Recall>=0.85_max_esik")}). **Testte 0,780 (128/164; 0,711–0,837): hedef tutmadı** ({line("phase_xxx/PHASE_XXX_REPORT.md", "tarama hedefi 0.85")}).')
w('')
w('Uygulama notu için düzeltme: model "kadınlarda geliştirilip doğrulandı" ifadesi kaynaklarla uyuşmuyor. Geliştirme verisinde 4.174 kadın ve 4.461 erkek vardı; osteoporozu olan 566 kişinin 455\'i kadın, 111\'i erkekti (`phase_xxx/results/osteo_dev_summary.json`, ekler.by_sex).')
w('')
# ---------------------------------------------------------------- Literatür
w('## 4. Literatür')
w('')
w('**Raporun 3. sayfası projede yok** (Word/PDF/LaTeX dosyası BULUNAMADI). Bu yüzden rapordaki AF ve fibrozis literatür sayıları tek tek eşleştirilemedi: **BULUNAMADI**. '
  'Aşağıda, projede kaydı bulunan yayınların özetinden doğrudan okunan sayılar var; rapordaki cümleler bunlarla karşılaştırılabilir. Tam metin okunmadı, tablo numarası verilemez.')
w('')
w('| yayın | yer | sayı | kaynak dosya |')
w('|---|---|---|---|')
ABS = {k: json.loads((V2 / f'phase_xlvi/data/refs/{k}.json').read_text(encoding='utf8'))['resultList']['result'][0]['abstractText'] for k in ('shah2009', 'sterling2006', 'angulo2007')}
for k, cite, items in (
        ('shah2009', 'Shah AG ve ark., Clin Gastroenterol Hepatol 2009; 1104–1112; doi:10.1016/j.cgh.2009.05.033',
         [('541 adults', '541 NAFLD\'li erişkin (ABD ulusal veri tabanı)'), ('0.802 (95% confidence interval [CI], 0.758-0.847)', 'FIB-4 AUROC 0,802 (0,758–0,847), ilerlemiş fibrozis'), ('0.768; 95% CI, 0.720-0.816', 'NFS AUROC 0,768 (0,720–0,816)'),
          ('< or = 1.30 had a 90% negative', 'FIB-4 ≤ 1,30: NPV %90'), ('> or = 2.67 had an 80% positive', 'FIB-4 ≥ 2,67: PPV %80')]),
        ('angulo2007', 'Angulo P ve ark., Hepatology 2007; 45(4):846–854; doi:10.1002/hep.21496',
         [('733 patients', '733 NAFLD hastası (480 geliştirme, 253 doğrulama)'), ('0.88 and 0.82', 'NFS AUC 0,88 (geliştirme) ve 0,82 (doğrulama)'), ('negative predictive value of 93% and 88%', '−1,455 altı: NPV %93 ve %88'), ('positive predictive value of 90% and 82%', '0,676 üstü: PPV %90 ve %82')]),
        ('sterling2006', 'Sterling RK ve ark., Hepatology 2006; 43(6):1317–1325; doi:10.1002/hep.21178',
         [('832 patients', '832 HIV/HCV hastası, biyopsi'), ('0.765', 'FIB-4 AUROC 0,765 (Ishak 4–6)'), ('negative predictive value to exclude advanced fibrosis (stage 4-6) was 90%', '< 1,45: NPV %90, duyarlılık %70'), ('positive predictive value of 65%', '> 3,25: PPV %65, özgüllük %97')])):
    for needle, txt in items:
        assert needle in ABS[k], (k, needle)
        w(f'| {cite} | özet | {txt} | `phase_xlvi/data/refs/{k}.json` |')
w('| AF: EKG ile AF sınıflama performansı yayınları | — | **BULUNAMADI** (proje dosyalarında performans sayısı doğrulanmış AF yayını yok) | `phase_xlix/results/references_found.csv` |')
w('')
w('Bu yayınların hedefi biyopside ilerlemiş fibrozistir; projenin hedefi LSM ≥ 8 kPa\'dır. AUC değerleri doğrudan kıyaslanamaz. Eşleştirme için raporun 3. sayfası gerekir.')
w('')
# ---------------------------------------------------------------- Mimari
w('## 5. Mimari diyagram (sadeleştirilmiş)')
w('')
w('Kaynak: `app/docs/architecture.md` bölüm 1–4; asistan için `phase_xlviii/PHASE_XLVIII_REPORT.md` ve `app/backend/config/assistant_config.json`.')
w('')
w('''```mermaid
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
```''')
w('')
w('Not: SHA256 doğrulaması sunucu açılışında bir kez yapılır; her istekte değil. Asistan kapalıyken form ve EKG yolu çalışır (Phase LI, E4).')
(V2 / 'phase_li/outputs/report_numbers.md').write_text('\n'.join(out) + '\n', encoding='utf8', newline='\n')
print('yazıldı', len(out), 'satır')
