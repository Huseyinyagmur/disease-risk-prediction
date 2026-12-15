"""Phase LI — A: uygulama kapsama oranı (fibrozis NHANES L iç testi; osteoporoz NHANES J zamansal testi).

Soru: kilitli test kümesindeki kişilerin kaçına UYGULAMA sonuç üretebilirdi? Model yeniden fit edilmez; eşik, feature ve
test kümesi değişmez; sonuç model/eşik seçimi için kullanılmaz (POST-HOC, tanımlayıcı).

Yol: ham NHANES XPT (imputation ÖNCESİ) -> form alanları -> uygulamanın gerçek kodu
(validation.validate_fields -> Service.precheck/predict_model; sunucudaki /predict ile aynı işlevler).
Kapı: aynı kişilerde orijinal pipeline (feature tablosu + pipeline içi imputer) kayıtlı TP/FP/TN/FN'yi birebir
üretmezse betik durur. Ek kontrol: 200 kişi gerçek HTTP uç noktalarından (/predict, /eligibility) geçirilir.
Kişi düzeyi sağlık değeri çıktıya yazılmaz; yalnız toplam sayılar.

Çalıştırma: app/backend/.venv/Scripts/python.exe -B phase_li/scripts/a_coverage.py"""
import hashlib
import importlib.util
import json
import math
import sys
import warnings
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
warnings.filterwarnings('ignore')
V2 = Path(__file__).resolve().parents[2]
BACKEND = V2 / 'app/backend'
sys.path[:0] = [str(BACKEND), str(BACKEND / 'tests')]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import parity_lib as PL  # noqa: E402  (yalnız ham kod çeviren küçük yardımcılar)
from healthrisk_api.service import Service  # noqa: E402
from healthrisk_api.validation import ValidationError422, validate_fields  # noqa: E402

OUT = V2 / 'phase_li/outputs'
SEED = 20261214
N_HTTP = 200
_v, _num, _yn = PL._v, PL._num, PL._yn


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def imp(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return dict(k=int(k), n=0, p=None, lo=None, hi=None)
    p = k / n
    d = 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return dict(k=int(k), n=int(n), p=p, lo=c - h, hi=c + h)


def metrics(y, d):
    y, d = np.asarray(y).astype(bool), np.asarray(d).astype(bool)
    tp, fp, fn, tn = int((y & d).sum()), int((~y & d).sum()), int((y & ~d).sum()), int((~y & ~d).sum())
    return dict(n=len(y), pos=int(y.sum()), TP=tp, FP=fp, FN=fn, TN=tn, precision=wilson(tp, tp + fp), recall=wilson(tp, tp + fn),
                fpr=wilson(fp, fp + tn), npv=wilson(tn, tn + fn), referral=wilson(tp + fp, len(y)))


# ------------------------------------------------------------------ ham -> form
def pregnancy(r, mode):
    """Formdaki gebelik sorusu (yalnız kadın). RIDEXPRG NHANES'te yalnız 20–44 yaş kadında dolu.
    ana      : 2 -> hayır; 3 (belirlenemedi) -> "bilmiyorum"; kayıt yok -> 45+ yaşta hayır, 20–44'te yanıtsız
    hepsi_hayir: tüm kadınlarda hayır (gebelik eksiksiz yanıtlanmış varsayımı)
    kati     : yalnız ham kayıt; kayıt yoksa yanıtsız"""
    if _v(r.RIAGENDR) != 2:
        return None
    if mode == 'hepsi_hayir':
        return False
    p = _v(r.RIDEXPRG)
    if p == 1:
        return True
    if p == 2:
        return False
    if p == 3:
        return 'unknown'
    return False if (mode == 'ana' and r.RIDAGEYR >= 45) else None


def fib_forms(test, mode):
    t3 = imp('p31_t3_fib', V2 / 'phase_xxxi/scripts/t3_fib_data.py')
    f_ = lambda b: t3.P30R / 'L' / f'{b}_L.xpt'
    d = t3.x(f_('DEMO'), ['RIDAGEYR', 'RIAGENDR', 'RIDEXPRG']).join(t3.x(f_('BMX'), ['BMXWT', 'BMXHT', 'BMXWAIST']))
    d = d.join(t3.x(f_('BIOPRO'), ['LBXSATSI', 'LBXSASSI', 'LBXSGTSI', 'LBXSAPSI', 'LBXSAL', 'LBXSGL', 'LBXSTR']))
    d = d.join(t3.x(t3.P31 / 'data/raw/L/CBC_L.xpt', ['LBXPLTSI'])).join(t3.x(f_('GHB'), ['LBXGH']))
    d = d.join(t3.x(f_('HDL'), ['LBDHDD'])).join(t3.x(f_('DIQ'), ['DIQ010', 'DIQ050', 'DIQ070']))
    d = d.join(t3.x(f_('ALQ'), ['ALQ111', 'ALQ121', 'ALQ130']))
    d = d.loc[[float(i.split('_', 1)[1]) for i in test.index]]
    freq = d.ALQ121.map(t3.ALQ121_PER_YEAR)
    dpd = (freq * d.ALQ130.where(d.ALQ130.between(1, 15)) / 365).where(freq.ne(0), 0.0).where(~d.ALQ111.eq(2), 0.0)
    rows = {}
    for pid, (seqn, r) in zip(test.index, d.iterrows()):
        rows[pid] = PL._clean(dict(
            age_years=_num(r.RIDAGEYR), sex=PL._sex(r.RIAGENDR), pregnant=pregnancy(r, mode), height_cm=_num(r.BMXHT),
            weight_kg=_num(r.BMXWT), waist_cm=_num(r.BMXWAIST), alt_ul=_num(r.LBXSATSI), ast_ul=_num(r.LBXSASSI),
            ggt_ul=_num(r.LBXSGTSI), alp_ul=_num(r.LBXSAPSI), albumin_gdl=_num(r.LBXSAL), platelets_k_ul=_num(r.LBXPLTSI),
            glucose_serum_mgdl=_num(r.LBXSGL), hba1c_pct=_num(r.LBXGH), tg_mgdl=_num(r.LBXSTR), hdl_mgdl=_num(r.LBDHDD),
            told_diabetes={1: True, 2: False, 3: False}.get(_v(r.DIQ010)), on_insulin=_yn(r.DIQ050),
            on_diabetes_pills=_yn(r.DIQ070), alcohol_drinks_per_day=_num(dpd.loc[seqn])))
    return rows, d


def osteo_forms(test, mode):
    t2 = imp('p30_t2_osteo', V2 / 'phase_xxx/scripts/t2_osteo_data.py')
    c = 'J'
    d = t2.x(c, 'DEMO', ['RIDAGEYR', 'RIAGENDR']).join(t2.x(c, 'BMX', ['BMXWT', 'BMXHT'])).join(t2.x(c, 'SMQ', ['SMQ020', 'SMQ040']))
    d = d.join(t2.x(c, 'ALQ', ['ALQ111', 'ALQ121', 'ALQ130']))
    d = d.join(t2.x(c, 'OSQ', ['OSQ010A', 'OSQ010B', 'OSQ010C', 'OSQ080', 'OSQ130', 'OSQ170', 'OSQ200']))
    d = d.join(t2.x(c, 'RHQ', ['RHQ031', 'RHQ060', 'RHQ540']))
    d = d.loc[[float(i.split('_', 1)[1]) for i in test.index]]
    dpd = t2.alcohol_dpd(d, c)
    rows = {}
    for pid, (seqn, r) in zip(test.index, d.iterrows()):
        o170, o200 = _v(r.OSQ170), _v(r.OSQ200)
        parent = True if (o170 == 1 or o200 == 1) else False if (o170 == 2 and o200 == 2) else None
        f = dict(age_years=_num(r.RIDAGEYR), sex=PL._sex(r.RIAGENDR), weight_kg=_num(r.BMXWT), height_cm=_num(r.BMXHT),
                 smoking_status=PL._smoking(r.SMQ020, r.SMQ040), alcohol_drinks_per_day=_num(dpd.loc[seqn]),
                 glucocorticoid_ge1month=_yn(r.OSQ130), fracture_hip=_yn(r.OSQ010A), fracture_wrist=_yn(r.OSQ010B),
                 fracture_spine=_yn(r.OSQ010C), fracture_after_age20=_yn(r.OSQ080), parent_hip_fracture=parent)
        if _v(r.RIAGENDR) == 2:
            a = _num(r.RHQ060)
            f.update(menses_absent_12m={1: False, 2: True}.get(_v(r.RHQ031)), hrt_ever=_yn(r.RHQ540),
                     age_last_period_years=a if (a is not None and 10 <= a <= 70) else None)
        rows[pid] = PL._clean(f)
    return rows, d


# ------------------------------------------------------------------ uygulama yolu
def app_path(svc, mid, fields):
    """(durum, karar, nedenler) — durum: SONUC / EKSIK / KAPSAM_DISI / ARALIK_DISI / DIGER_ABSTAIN / TEKNIK_HATA"""
    try:
        F, _ = validate_fields(fields, svc.schema, svc.extra_fields, svc.conversions)
    except ValidationError422 as ex:
        return 'ARALIK_DISI', None, sorted({e['loc'][1] if len(e['loc']) > 1 else '?' for e in ex.errors})
    try:
        r = svc.predict_model(mid, F)
    except Exception as ex:                              # değer yazılmaz, yalnız tür
        return 'TEKNIK_HATA', None, [type(ex).__name__]
    if r['status'] == 'OK':
        return 'SONUC', r['decision']['research_class'] == 'ESIK_USTU', []
    if r['status'] == 'NOT_APPLICABLE':
        out = any('aralığı dışında' in x for x in r['reasons'])
        return ('ARALIK_DISI' if out else 'KAPSAM_DISI'), None, [x.split('=')[0].split(':')[0] for x in r['reasons']]
    if r['missing_fields']:
        return 'EKSIK', None, list(r['missing_fields'])
    return 'DIGER_ABSTAIN', None, [x.split('(')[0].strip() for x in r['reasons']]


def run(svc, rows, mid):
    res = {p: app_path(svc, mid, f) for p, f in rows.items()}
    return pd.DataFrame([dict(pid=p, durum=s, karar=k, neden=tuple(n)) for p, (s, k, n) in res.items()]).set_index('pid')


def summarise(app, y, orig_dec):
    ok = (app.durum == 'SONUC').to_numpy()
    non = app[~ok]
    miss = app[app.durum == 'EKSIK']
    k_miss = miss.neden.map(len)
    dec = app.karar[ok].astype(bool).to_numpy()
    return dict(
        coverage=wilson(int(ok.sum()), len(app)), status_counts=dict(Counter(app.durum)),
        answered=metrics(y[ok], dec), original_all=metrics(y, orig_dec),
        original_on_answered=metrics(y[ok], orig_dec[ok]), original_on_unanswered=metrics(y[~ok], orig_dec[~ok]),
        unanswered_pos=wilson(int(y[~ok].sum()), int(y.sum())), coverage_in_pos=wilson(int(y[ok].sum()), int(y.sum())),
        coverage_in_neg=wilson(int((y[ok] == 0).sum()), int((y == 0).sum())),
        agreement=dict(n=int(ok.sum()), mismatch=int((dec != orig_dec[ok]).sum()),
                       mismatch_pids=[str(p) for p in app.index[ok][dec != orig_dec[ok]]]),
        missing_field_freq=dict(Counter(x for n in miss.neden for x in n).most_common()),
        missing_only_this_field=dict(Counter(n[0] for n in miss.neden if len(n) == 1).most_common()),
        n_missing_fields_per_person=dict(sorted(Counter(k_miss).items())),
        missing_patterns_top=[dict(alanlar=list(k), n=v) for k, v in Counter(miss.neden).most_common(10)],
        other_reasons={s: dict(Counter(x for n in non[non.durum == s].neden for x in n))
                       for s in set(non.durum) - {'EKSIK'}})


def feature_diffs(svc, mid, rows, test, app):
    """Yanıt verilenlerde uygulamanın feature vektörü ile orijinal feature tablosu farkları (değer yazılmaz)."""
    cnt, mx = Counter(), {}
    st = svc.models[mid]
    names = [f['name'] for f in st['entry']['features']]
    for p in app.index[app.durum == 'SONUC']:
        F, _ = validate_fields(rows[p], svc.schema, svc.extra_fields, svc.conversions)
        fr = svc.feature_vector(mid, F)
        for n in names:
            eq, d = PL._eq(_v(test.at[p, n]), None if n in fr.structural_blank else fr.values[n])
            if not eq:
                cnt[n] += 1
                mx[n] = max(mx.get(n, 0.0), d if d is not None else float('nan'))
    return {n: dict(n=c, max_abs_delta=mx[n]) for n, c in cnt.items()}


def http_check(svc, mid, rows, app):
    """Rastgele 200 kişi gerçek uç noktalardan: /predict ve /eligibility aynı durumu vermeli."""
    from fastapi.testclient import TestClient
    from healthrisk_api import main
    main._SERVICE = svc
    c = TestClient(main.app)
    pids = list(pd.Series(app.index).sample(min(N_HTTP, len(app)), random_state=SEED))
    bad_p = bad_e = 0
    for p in pids:
        r = c.post('/predict', json={'fields': rows[p]})
        s = app.at[p, 'durum']
        if r.status_code == 422:
            bad_p += s != 'ARALIK_DISI'
        else:
            x = next(z for z in r.json()['results'] if z['model_id'] == mid)
            exp = {'SONUC': 'OK', 'EKSIK': 'ABSTAIN', 'DIGER_ABSTAIN': 'ABSTAIN', 'KAPSAM_DISI': 'NOT_APPLICABLE',
                   'ARALIK_DISI': 'NOT_APPLICABLE'}.get(s)
            ok = x['status'] == exp and (s != 'SONUC' or (x['decision']['research_class'] == 'ESIK_USTU') == bool(app.at[p, 'karar']))
            bad_p += not ok
        e = next(z for z in c.post('/eligibility', json={'fields': rows[p]}).json()['models'] if z['model_id'] == mid)
        if s in ('SONUC', 'EKSIK', 'KAPSAM_DISI', 'DIGER_ABSTAIN'):
            bad_e += e['state'] != {'SONUC': 'READY', 'EKSIK': 'MISSING', 'KAPSAM_DISI': 'OUT_OF_SCOPE', 'DIGER_ABSTAIN': 'ABSTAIN'}[s]
    return dict(n=len(pids), seed=SEED, predict_disagree=int(bad_p), eligibility_disagree=int(bad_e))


CFG = dict(
    fibrosis_final=dict(lock='phase_xxxi/config/fibrosis_model_lock.json', test='phase_xxxi/data/processed/fib_test_sealed.pkl',
                        opened='phase_xxxi/results/fibrosis_test_opened.json', rec='phase_xxxi/results/fibrosis_test_results.csv',
                        row='BİRİNCİL: LSM≥8, kilitli eşik', forms=fib_forms, modes=['ana', 'hepsi_hayir', 'kati'],
                        raw='phase_xxx/data/raw/L/*_L.xpt + phase_xxxi/data/raw/L/CBC_L.xpt'),
    osteo_final=dict(lock='phase_xxx/config/osteo_model_lock.json', test='phase_xxx/data/processed/osteo_test_sealed.pkl',
                     opened='phase_xxx/results/osteo_test_opened.json', rec='phase_xxx/results/osteo_test_results.csv',
                     row='BİRİNCİL MODEL (D+E+F+H) — tümü', forms=osteo_forms, modes=['ana'], raw='phase_xxx/data/raw/J/*_J.xpt'))


def main():
    svc = Service()
    assert not svc.global_problems, svc.global_problems
    out = dict(label='POST-HOC TANIMLAYICI: uygulama yolu ölçümü; model/eşik/feature değişmedi', seed=SEED)
    for mid, c in CFG.items():
        lock = json.loads((V2 / c['lock']).read_text(encoding='utf8'))
        assert (V2 / c['opened']).exists(), 'test daha önce açılmamış: bu analiz yapılamaz'
        st = svc.models[mid]
        thr = float(st['entry']['thresholds']['primary']['value'])
        assert st['enabled'] and thr == lock['threshold'] and st['entry']['model_file']['sha256'] == lock['model_sha256']
        test = pd.read_pickle(V2 / c['test'])
        y = test.target.to_numpy().astype(int)
        orig = st['obj'].predict_proba(test[lock['features']])[:, 1] >= thr       # orijinal pipeline (imputer dahil)
        m = metrics(y, orig)
        rec = pd.read_csv(V2 / c['rec'])
        rec = rec[rec.analiz == c['row']].iloc[0]
        gate = {k: (int(rec[k]), m[k]) for k in ('TP', 'FP', 'TN', 'FN')}
        assert all(a == b for a, b in gate.values()), f'KAPI: kayıtlı sonuç üretilemedi {gate}'
        block = dict(n_test=len(test), n_pos=int(y.sum()), threshold=thr, gate_recorded_vs_recomputed=gate,
                     sources=dict(test_table=c['test'], test_table_sha256=sha(V2 / c['test']), raw=c['raw'],
                                  recorded_result=c['rec'], opened_record=c['opened'], model=st['entry']['model_file']['path']),
                     original_missing_imputed={k: int(test[k].isna().sum()) for k in lock['features'] if test[k].isna().any()},
                     original_any_missing=int(test[lock['features']].isna().any(axis=1).sum()))
        for mode in c['modes']:
            rows, raw = c['forms'](test, mode)
            app = run(svc, rows, mid)
            s = summarise(app, y, orig)
            if mode == 'ana':
                s['feature_diffs_on_answered'] = feature_diffs(svc, mid, rows, test, app)
                s['http_check'] = http_check(svc, mid, rows, app)
                for sx in ('female', 'male'):
                    k = (test.sex == sx).to_numpy()
                    a = app[k]
                    ok = (a.durum == 'SONUC').to_numpy()
                    s[f'sex_{sx}'] = dict(coverage=wilson(int(ok.sum()), int(k.sum())),
                                          answered=metrics(y[k][ok], a.karar[ok].astype(bool).to_numpy()), original=metrics(y[k], orig[k]))
                if mid == 'fibrosis_final':
                    f = raw.RIAGENDR.eq(2).to_numpy()
                    block['pregnancy_raw'] = dict(kadin=int(f.sum()), **{str(k): int(v) for k, v in Counter(
                        raw.RIDEXPRG[f].map(lambda z: 'kayit_yok' if pd.isna(z) else f'kod_{int(z)}')).items()},
                        kayit_yok_20_44=int((f & raw.RIDEXPRG.isna() & raw.RIDAGEYR.lt(45)).sum()))
                    block['alcohol_raw_missing'] = dict(
                        ALQ_yanit_yok=int(raw[['ALQ111', 'ALQ121', 'ALQ130']].isna().all(axis=1).sum()))
            block[f'mode_{mode}'] = s
        out[mid] = block
    (OUT / 'a_coverage.json').write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding='utf8', newline='\n')
    for mid in CFG:
        s = out[mid]['mode_ana']
        print(mid, json.dumps({k: s[k] for k in ('coverage', 'status_counts', 'answered', 'unanswered_pos', 'agreement', 'missing_field_freq',
                                                 'missing_only_this_field', 'other_reasons', 'feature_diffs_on_answered', 'http_check')},
                              ensure_ascii=False, default=str, indent=1))


if __name__ == '__main__':
    main()
