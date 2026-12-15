"""Phase LI-b / A — aynı test kişisi, iki ön işleme yolu: (a) kilitli eğitim pipeline'ı, (b) app/backend.

Model, eşik, feature ve test kümesi değişmez; sonuç hiçbir seçim için kullanılmaz (POST-HOC ölçüm).
Kapı: (a) yolu kayıtlı test sonucunu (TP/FP/TN/FN; DM ve böbrekte ayrıca kişi düzeyi skor) üretmezse betik durur.
(b) iki biçimde ölçülür:
  b1 GERÇEK UYGULAMA: validate_fields -> Service.predict_model. Eksik alan varsa sonuç YOK (çekimser).
  b2 TEKNİK EŞİT PAYDA: uygulamanın dönüşümleri, üretemediği feature NaN -> kilitli pipeline'ın kendi imputer'ı.
     Uygulama bunu YAPMAZ; yalnız bütün test kişilerinde dönüşüm farkını ölçmek içindir.
Ham XPT -> form alanı eşlemesi: app/backend/tests/parity_lib.py (değiştirilmeden; yalnız örnekleme yerine tüm satırlar verilir).
Çalıştırma: app/backend/.venv/Scripts/python.exe -B phase_li_b/scripts/a_two_path.py"""
import importlib.util
import json
import sys
import warnings
from pathlib import Path

sys.dont_write_bytecode = True
warnings.filterwarnings('ignore')
V2 = Path(__file__).resolve().parents[2]
s_ = importlib.util.spec_from_file_location('li_a', V2 / 'phase_li/scripts/a_coverage.py')
A = importlib.util.module_from_spec(s_)
s_.loader.exec_module(A)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PL, T = A.PL, __import__('healthrisk_api.transforms', fromlist=['x'])
OUT = V2 / 'phase_li_b/outputs'
RES = V2 / 'phase_li_b/results'
svc = A.Service()
assert not svc.global_problems


def forms(mid, frame):
    """parity_lib adaptörü, örneklem yerine verilen tablonun tamamıyla."""
    keep = PL.sample
    PL.sample = lambda dev, cols, **k: (frame, len(frame))
    try:
        return PL.CASES[mid](mid)[2]
    finally:
        PL.sample = keep


def load_test(mid):
    if mid == 'osteo_final':
        d = pd.read_pickle(V2 / 'phase_xxx/data/processed/osteo_test_sealed.pkl')
        r = pd.read_csv(V2 / 'phase_xxx/results/osteo_test_results.csv')
        assert (V2 / 'phase_xxx/results/osteo_test_opened.json').exists()
        return d, d.target.to_numpy().astype(int), r[r.analiz == 'BİRİNCİL MODEL (D+E+F+H) — tümü'].iloc[0], None
    ph, cyc = ('phase_xlii', None) if mid[:2] == 'dm' else ('phase_xxxv', 'I')
    assert (V2 / ph / 'results/test_opened.json').exists()
    t1 = A.imp(f't1_{ph}', V2 / ph / 'scripts/t1_data.py')
    d = t1.build_set(t1.TEST_CYCLES)[1] if cyc is None else t1.build(cyc)[0]
    r = pd.read_csv(V2 / ph / 'results/test_operating_points.csv')
    L = mid[-1]
    r = r[r.model.isin([L, f'Model {L} (LR)']) & r.nokta.str.startswith('birincil')]
    assert len(r) == 1
    p = pd.read_csv(V2 / ph / 'results/test_predictions.csv').set_index('SEQN')
    assert list(p.index) == list(d.index) and (p.y.to_numpy() == d.y.to_numpy()).all()
    return d, d.y.to_numpy().astype(int), r.iloc[0], p[('score_' if cyc is None else 'p_') + L].to_numpy()


def load_dev(mid):
    p = {'os': 'phase_xxx/data/processed/osteo_dev.pkl', 'dm': 'phase_xlii/data/processed/dm_dev.pkl',
         'ck': 'phase_xxxv/data/processed/ckd_dev.pkl'}[mid[:2]]
    d = pd.read_pickle(V2 / p)
    return d, (d.target if 'target' in d else d.y).to_numpy().astype(int), None, None


def analyse(mid, role):
    test, y, rec, rec_score = (load_test if role == 'test' else load_dev)(mid)
    st = svc.models[mid]
    thr = float(st['entry']['thresholds']['primary']['value'])
    names = [f['name'] for f in st['entry']['features']]
    score = lambda X: st['obj'].predict_proba(X[names])[:, 1]
    Xa = test[names].copy()
    pa = score(Xa)
    da = pa >= thr
    ma = A.metrics(y, da)
    gate = None
    if role == 'test':
        gate = {k: [int(rec[k]), ma[k]] for k in ('TP', 'FP', 'TN', 'FN')}
        assert all(u == v for u, v in gate.values()), f'KAPI {mid} {gate}'
        if rec_score is not None:
            gate['max_abs_score_delta'] = float(np.abs(rec_score - pa).max())
            assert gate['max_abs_score_delta'] < 1e-9
    rows = forms(mid, test)
    assert list(rows) and set(rows) == set(test.index)
    app = A.run(svc, {p: rows[p] for p in test.index}, mid)
    ok = (app.durum == 'SONUC').to_numpy()
    d1 = np.zeros(len(y), bool)
    d1[ok] = app.karar[ok].astype(bool)
    # ---- b2
    Xb, usable = Xa.copy(), np.ones(len(y), bool)
    cols = {n: list(Xa[n]) for n in names}
    n_blank = {n: 0 for n in names}                        # eğitimde değer var, uygulama üretemiyor
    for i, p in enumerate(test.index):
        try:
            F, _ = A.validate_fields(rows[p], svc.schema, svc.extra_fields, svc.conversions)
        except A.ValidationError422:
            usable[i] = False
            continue
        fr = svc.feature_vector(mid, F)
        if fr.not_applicable or fr.unknown or fr.internal:
            usable[i] = False
            continue
        for n in names:
            v = fr.values.get(n)
            had = PL._v(Xa[n].iat[i]) is not None
            if v is None:
                n_blank[n] += had
            # eksik gösterimi: iki yolda da eksikse eğitim hücresi aynen (None/nan farkı pipeline'da ayrı davranır);
            # yalnız uygulamada eksikse eğitimdeki eksik işareti np.nan
            cols[n][i] = (Xa[n].iat[i] if not had else np.nan) if v is None else v
    for n in names:
        Xb[n] = pd.Series(cols[n], index=Xa.index, dtype=Xa[n].dtype)
    pb = score(Xb)
    db = pb >= thr
    # ---- feature farkları ve kaynak ayrıştırma
    def differ(n):
        u, v = Xa[n], Xb[n]
        if u.dtype.kind == 'f':
            return ~(np.isclose(u.astype(float), v.astype(float), atol=1e-9, rtol=0) | (u.isna() & v.isna())).astype(bool)
        return np.array([PL._v(a) != PL._v(b) for a, b in zip(u, v)])
    diff = {n: np.asarray(differ(n)) & usable for n in names}
    diff = {n: m for n, m in diff.items() if m.any()}
    fl1, fl2 = ok & (d1 != da), usable & (db != da)
    table = []
    for n, m in diff.items():
        Xs = Xb.copy()
        Xs[n] = Xa[n]                                       # yalnız bu feature eğitimdeki değere çevrilir
        fixed = (score(Xs) >= thr) == da
        Xo = Xa.copy()
        Xo[n] = Xb[n]                                       # yalnız bu feature uygulamadaki değere çevrilir
        dl = (Xb[n].astype(float) - Xa[n].astype(float)).abs() if Xa[n].dtype.kind == 'f' else None
        table.append(dict(feature=n, n_fark=int(m.sum()), n_fark_sonuc_uretilen=int((m & ok).sum()), max_abs_fark=None if dl is None else float(np.nanmax(dl[m])) if dl[m].notna().any() else None,
                          egitimde_var_uygulamada_yok=n_blank[n], tek_basina_karar_degistiren=int((((score(Xo) >= thr) != da) & usable).sum()),
                          duzeltilirse_geri_gelen_b2=int((fl2 & fixed).sum()), duzeltilirse_geri_gelen_b1=int((fl1 & fixed).sum())))
    # ---- gruplar
    if 'sex' in test:
        fem = (test.sex == 'female').to_numpy()
    else:
        fem = (test.sex_female == 1).to_numpy() if 'sex_female' in test else (test.sex_male == 0).to_numpy()
    G = {'genel': np.ones(len(y), bool), 'kadin': fem, 'erkek': ~fem, 'yas80+': test.age.to_numpy() >= 80}
    cell = lambda t, d: ('TP' if d else 'FN') if t else ('FP' if d else 'TN')
    groups = {}
    for g, m in G.items():
        k = m & ok
        mv = lambda fl, dd: {f'{cell(t, a)}->{cell(t, b)}': 0 for t, a, b in zip(y[fl & m], da[fl & m], dd[fl & m])}
        def moves(fl, dd):
            o = mv(fl, dd)
            for t, a, b in zip(y[fl & m], da[fl & m], dd[fl & m]):
                o[f'{cell(t, a)}->{cell(t, b)}'] += 1
            return o
        groups[g] = dict(n=int(m.sum()), n_sonuc_yok=int((m & ~ok).sum()), sonuc_yok_hucreler={c: int(sum(cell(t, a) == c for t, a in zip(y[m & ~ok], da[m & ~ok]))) for c in ('TP', 'FP', 'FN', 'TN')},
                         b1_karar_degisen=int((fl1 & m).sum()), b1_gecis=moves(fl1, d1), b2_n=int((m & usable).sum()), b2_karar_degisen=int((fl2 & m).sum()), b2_gecis=moves(fl2, db),
                         egitim_yolu_tum=A.metrics(y[m], da[m]), egitim_yolu_sonuc_uretilenlerde=A.metrics(y[k], da[k]), uygulama_b1=A.metrics(y[k], d1[k]),
                         uygulama_b2=A.metrics(y[m & usable], db[m & usable]), egitim_yolu_b2_kisilerinde=A.metrics(y[m & usable], da[m & usable]))
    persons = []                                            # kararı değişenler: SEQN yok, yalnız fark eden feature'lar
    for j, i in enumerate(np.flatnonzero(fl1 | fl2), 1):
        ch = [n for n in diff if diff[n][i]]
        persons.append(dict(model=mid, rol=role, satir=j, dongu=str(test.cycle.iat[i]), cinsiyet='kadin' if fem[i] else 'erkek', uygulama_sonuc_uretti=bool(ok[i]),
                            egitim_hucre=cell(y[i], da[i]), uygulama_hucre=cell(y[i], db[i]), skor_esik_orani_egitim=round(pa[i] / thr, 5), skor_esik_orani_uygulama=round(pb[i] / thr, 5),
                            farkli_feature='; '.join(f'{n}: {PL._v(Xa[n].iat[i])} -> {PL._v(Xb[n].iat[i])}' for n in ch)))
    # ---- önerilen düzeltme adaylarının etkisi (YALNIZ HESAP; uygulanmaz)
    cand = {}
    bmi_raw = np.array([(rows[p]['weight_kg'] / (rows[p]['height_cm'] / 100) ** 2) if {'weight_kg', 'height_cm'} <= set(rows[p]) else np.nan for p in test.index])
    r2 = np.array([T.round_half_up(v, 2) if v == v else np.nan for v in bmi_raw])
    raw_age = np.array([rows[p].get('age_years', np.nan) for p in test.index], float)
    defs = {'BMI 0,01 yuvarlama': dict(bmi=r2)}
    if mid == 'osteo_final':
        defs['yaş tavanı 85'] = dict(age=np.minimum(raw_age, 85))
        defs['yaş tavanı 85 + BMI 0,01'] = dict(age=np.minimum(raw_age, 85), bmi=r2)
    for n, ch in defs.items():
        X = Xb.copy()
        for c, v in ch.items():
            X[c] = np.where(np.isnan(v), Xb[c], v)
        f = usable & ((score(X) >= thr) != da)
        cand[n] = dict(kalan_uyusmazlik=int(f.sum()), duzelen=int((fl2 & ~f).sum()), yeni_bozulan=int((f & ~fl2).sum()), kalan_sonuc_uretilenlerde=int((f & ok).sum()),
                       duzelen_sonuc_uretilenlerde=int((fl2 & ~f & ok).sum()), yeni_bozulan_sonuc_uretilenlerde=int((f & ~fl2 & ok).sum()))
    return dict(model=mid, rol=role, n=len(y), pos=int(y.sum()), esik=thr, kapi=gate, dongu=test.cycle.value_counts().to_dict(), yas_max=float(test.age.max()), n_yas_80_ustu=int((test.age > 80).sum()),
                durum=app.durum.value_counts().to_dict(), eksik_alan=pd.Series([x for n in app.neden[app.durum == 'EKSIK'] for x in n]).value_counts().to_dict(),
                diger_neden=pd.Series([x for n in app.neden[~app.durum.isin(['EKSIK', 'SONUC'])] for x in n], dtype=object).value_counts().to_dict(), b2_kullanilamayan=int((~usable).sum()),
                b1_b2_tutarli=bool((d1[ok] == db[ok]).all()), feature_farklari=table, gruplar=groups, duzeltme_adaylari=cand), persons


if __name__ == '__main__':
    out, per = {}, []
    # test kümeleri hepsi; geliştirme verisi yalnız osteoporoz (farkın kaynağını satır düzeyinde göstermek için)
    for mid in ('osteo_final', 'dm_A', 'dm_B', 'ckd_A', 'ckd_B'):
        for role in (('test', 'gelistirme') if mid == 'osteo_final' else ('test',)):
            r, p = analyse(mid, role)
            out[f'{mid}/{role}'] = r
            per += p
            g = r['gruplar']
            print(f"== {mid}/{role} n={r['n']} durum={r['durum']} kapı={r['kapi']} b1/b2 tutarlı={r['b1_b2_tutarli']} kullanılamayan={r['b2_kullanilamayan']} {r['diger_neden']}")
            for k, v in g.items():
                print('  ', k, v['n'], 'yok', v['n_sonuc_yok'], v['sonuc_yok_hucreler'], '| b1', v['b1_karar_degisen'], v['b1_gecis'], '| b2', v['b2_karar_degisen'], v['b2_gecis'])
            for t in r['feature_farklari']:
                print('   f', t)
            print('   aday', r['duzeltme_adaylari'], flush=True)
    OUT.mkdir(exist_ok=True); RES.mkdir(exist_ok=True)
    (OUT / 'a_two_path.json').write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding='utf8', newline='\n')
    pd.DataFrame(per).to_csv(RES / 'a_karar_degisen_satirlar.csv', index=False, encoding='utf-8-sig')
