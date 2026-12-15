"""Phase LI — D: 5 strict-xfail parity testinin somut karşılığı ve karar etkisi. Model fit edilmez, eşik değişmez.
1) Her xfail için gerçek geliştirme kişisinden bir örnek (yalnız BMI/yaş; tam profil yazılmaz): eğitim değeri vs uygulama değeri.
2) SENTETİK kişiler: "eğitim tipi" girdi (BMI 0,01; osteo'da ayrıca kırpılmamış yaş 81–85) ile "uygulama" girdisi (BMI 0,1; yaş ≤ 80)
   aynı modelde skorlanır. Eğitim tipi skoru eşiğin ±%5'inde (göreli) olan İLK 20 örnekte (seçim karar farkına bakmaz) ve
   daha büyük bir örnekte (en çok 2.000) karar değişimi sayılır.
3) Geliştirme havuzunun tamamı: uygulama yuvarlaması kaç kişinin kararını değiştirirdi?
Skorlar dosyaya yazılmaz (yalnız sayılar). Test/mühürlü dosya okunmaz.
Kullanım: app/backend/.venv/Scripts/python.exe -B phase_li/scripts/d_xfail.py"""
import json
import sys
import warnings
from pathlib import Path

sys.dont_write_bytecode = True
warnings.filterwarnings('ignore')
V2 = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(V2 / 'app/backend'), str(V2 / 'app/backend/tests')]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import parity_lib as PL  # noqa: E402
from conftest import LABS, base_person  # noqa: E402
from healthrisk_api import features as FT  # noqa: E402
from healthrisk_api.service import Service  # noqa: E402
from healthrisk_api.transforms import round_half_up  # noqa: E402
from healthrisk_api.validation import ValidationError422, validate_fields  # noqa: E402

SEED, BAND, N20, NBIG = 20261214, 0.05, 20, 2000
MODELS = ['dm_A', 'dm_B', 'osteo_final', 'ckd_A', 'ckd_B']
DEV = {'dm_A': 'phase_xlii/data/processed/dm_dev.pkl', 'dm_B': 'phase_xlii/data/processed/dm_dev.pkl', 'ckd_A': 'phase_xxxv/data/processed/ckd_dev.pkl',
       'ckd_B': 'phase_xxxv/data/processed/ckd_dev.pkl', 'osteo_final': 'phase_xxx/data/processed/osteo_dev.pkl'}
svc = Service()


def synth(rng, mid):
    osteo = mid == 'osteo_final'
    fem = rng.random() < (0.7 if osteo else 0.5)
    age = int(rng.integers(50, 86) if osteo else rng.integers(20, 81))
    h = round(float(rng.normal(162 if fem else 175, 7)), 1)
    b = float(rng.uniform(17, 34) if osteo else rng.uniform(18, 45))
    s = float(rng.uniform(100, 175))
    f = base_person(age_years=age, sex='female' if fem else 'male', pregnant=False if fem else None, height_cm=h, weight_kg=round(b * (h / 100) ** 2, 1),
                    waist_cm=round(float(b * 2.4 + rng.normal(25, 6)), 1), smoking_status=str(rng.choice(['never', 'former', 'current'])),
                    alcohol_drinks_per_day=round(float(rng.uniform(0, 4)), 2), told_hypertension=bool(rng.random() < .4),
                    family_hx_diabetes=bool(rng.random() < .4), recreational_activity=bool(rng.random() < .5), race_ethnicity=str(rng.choice(list(PL.RACE1.values()))),
                    fracture_after_age20=bool(rng.random() < .3), parent_hip_fracture=bool(rng.random() < .15), glucocorticoid_ge1month=bool(rng.random() < .1),
                    **{f'sbp_{i}_mmhg': round(s + float(rng.normal(0, 4))) for i in (1, 2, 3)}, **{f'dbp_{i}_mmhg': round(s * .6 + float(rng.normal(0, 3))) for i in (1, 2, 3)})
    f['on_bp_medication'] = bool(f['told_hypertension'] and rng.random() < .7)
    if not fem:
        for k in ('menses_absent_12m', 'age_last_period_years', 'hrt_ever', 'gestational_diabetes_hx'):
            f.pop(k, None)
    labs = dict(LABS)
    for k in ('total_chol_mgdl', 'hdl_mgdl', 'tg_mgdl', 'alt_ul', 'ast_ul', 'ggt_ul', 'uric_acid_mgdl', 'alp_ul'):
        labs[k] = round(labs[k] * float(np.exp(rng.normal(0, .3))), 1)
    f.update({k: v for k, v in labs.items() if k not in ('creatinine_mgdl', 'urine_albumin_mgl', 'urine_creatinine_mgdl')})
    f.update(hba1c_pct=round(float(rng.uniform(4.8, 6.4)), 1))
    if mid == 'ckd_B':                                      # conftest LABS'ta yok, yalnız ckd_B ister
        f['hemoglobin_gdl'] = round(float(rng.normal(13.2 if fem else 14.8, 1.2)), 1)
    return f


def _df(e, recs):
    """features.to_frame ile aynı sıra ve tipler, çok satır."""
    d = pd.DataFrame(recs, columns=[f['name'] for f in e['features']])
    for f in e['features']:
        d[f['name']] = d[f['name']].astype(np.float64 if f['model_dtype'] == 'float' else object)
    return d


def frames(mid, pers):
    e, u = svc.models[mid]['entry'], svc.models[mid]['usage']
    A, T = [], []
    for f in pers:
        try:
            F, _ = validate_fields(f, svc.schema, svc.extra_fields, svc.conversions)
        except ValidationError422:                          # makul aralık dışı sentetik kişi: atlanır
            continue
        fr = FT.build(e, F, u)
        if not fr.complete:
            continue
        t = dict(fr.values)
        t['bmi'] = round_half_up(f['weight_kg'] / (f['height_cm'] / 100) ** 2, 2)
        if mid == 'osteo_final':
            t['age'] = float(f['age_years'])                # NHANES D (2005–06): 85'e kadar kırpılmamış
        A.append(fr.values)
        T.append(t)
    if not A:
        raise SystemExit(f'{mid}: hiçbir sentetik kişi eksiksiz değil ({fr.reasons if hasattr(fr, "reasons") else ""})')
    return _df(e, A), _df(e, T)


out = dict(seed=SEED, band_relative=BAND, models={})
for mid in MODELS:
    st = svc.models[mid]
    thr = float(st['entry']['thresholds']['primary']['value'])
    P = lambda X: st['obj'].predict_proba(X)[:, 1]
    # 1) gerçek örnek
    s, pool, rows, _ = PL.CASES[mid](mid)
    ex = []
    for pid in s.index:
        f = rows[pid]
        if not {'weight_kg', 'height_cm'} <= set(f):
            continue
        dv, av = float(s.at[pid, 'bmi']), round_half_up(f['weight_kg'] / (f['height_cm'] / 100) ** 2, 1)
        ex.append((abs(dv - av), str(pid), dv, av))
    d, pid, dv, av = max(ex)
    r = dict(test=f'tests/test_parity.py::test_parity_strict[{mid}]', threshold=thr,
             example_bmi=dict(person=pid, expected_training=dv, app=av, abs_delta=round(d, 4)))
    if mid == 'osteo_final':
        k = s[s.age > 80]
        r['example_age'] = dict(person=str(k.index[0]), expected_training=float(k.age.iloc[0]), app=80.0, abs_delta=float(k.age.iloc[0] - 80), n_in_sample=len(k))
    # 2) sentetik, eşik çevresi
    rng = np.random.default_rng(SEED)
    near_a, near_t, gen = [], [], 0
    while sum(map(len, near_a)) < NBIG and gen < 60000:
        A, T = frames(mid, [synth(rng, mid) for _ in range(2000)])
        gen += 2000
        k = np.abs(P(T) / thr - 1) <= BAND
        near_a.append(A[k]); near_t.append(T[k])
    A, T = pd.concat(near_a, ignore_index=True)[:NBIG], pd.concat(near_t, ignore_index=True)[:NBIG]
    a, t = P(A), P(T)
    flip = (a >= thr) != (t >= thr)
    r['synthetic'] = dict(generated=gen, first20_in_band=int(min(N20, len(A))), first20_flips=int(flip[:N20].sum()), big_n_in_band=int(len(A)), big_flips=int(flip.sum()),
                          max_relative_score_change=float(np.max(np.abs(a / t - 1))))
    if mid == 'osteo_final':                                # iki etkiyi ayır
        o = T.copy(); o['bmi'] = A.bmi; f1 = (P(o) >= thr) != (t >= thr)
        old = (T.age > 80).to_numpy()
        r['synthetic'].update(bmi_only_flips=int(f1.sum()), n_age_over80=int(old.sum()), flips_age_over80=int(flip[old].sum()), flips_age_le80=int(flip[~old].sum()),
                              first20_age_over80=int(old[:N20].sum()), first20_flips_bmi_only=int(f1[:N20].sum()))
    if flip.any():
        i = int(np.flatnonzero(flip)[0])
        r['synthetic']['flip_example'] = dict(bmi_training=float(T.bmi[i]), bmi_app=float(A.bmi[i]), **({'age_training': float(T.age[i]), 'age_app': float(A.age[i])} if mid == 'osteo_final' else {}),
                                              training_class='eşik üstü' if t[i] >= thr else 'eşik altı', app_class='eşik üstü' if a[i] >= thr else 'eşik altı')
    # 3) tüm geliştirme havuzu
    names = [f['name'] for f in st['entry']['features']]
    dev = pd.read_pickle(V2 / DEV[mid])
    need = [n for n in names if n != 'age_last_period']
    dev = dev[dev[need].notna().all(axis=1)]
    X, Y = dev[names].copy(), dev[names].copy()
    Y['bmi'] = [round_half_up(round(float(v), 2), 1) for v in X.bmi]
    if mid == 'osteo_final':
        Y['age'] = np.minimum(Y.age, 80)
    px, py = P(X), P(Y)
    f3 = (px >= thr) != (py >= thr)
    r['dev_pool'] = dict(n=len(dev), bmi_differs=int((np.abs(X.bmi - Y.bmi) > 1e-9).sum()), flips=int(f3.sum()), below_to_above=int((~(px >= thr) & (py >= thr)).sum()),
                         above_to_below=int(((px >= thr) & ~(py >= thr)).sum()), n_in_band=int((np.abs(px / thr - 1) <= BAND).sum()))
    out['models'][mid] = r
    print(mid, json.dumps(r, ensure_ascii=False), flush=True)
(V2 / 'phase_li/outputs/d_xfail.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8', newline='\n')
