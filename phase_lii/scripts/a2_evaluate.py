"""Phase LII-A2 — tam model (af_S4_DEVICE, eşik 0,23609) ve RR+QRS küçük model (kilitli eşik) yan yana.
Aşamalar (her biri kendi dosyasına yazar; dosya varsa atlanır): dev (OOF + validation), internal (iç test, bir kez),
external (Phase XXXIII records33 status=ok; XXXIII t4_analyze fonksiyonları birebir). Eşik/model değişmez.
'MODEL' satırları = küçük model, 'BASELINE' / base_* = tam model; dAUC = küçük − tam (eşleştirilmiş)."""
import hashlib, json, sys, time
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd, joblib

P = Path(__file__).resolve().parents[1]
V2 = P.parent
P21 = V2 / 'All_Disease_Improvement_Phase21'
P33 = V2 / 'phase_xxxiii'
sys.path.insert(0, str(P21 / 'src'))
sys.path.insert(0, str(P33 / 'scripts'))
import t4_analyze as T  # noqa: E402  (yalnız fonksiyonlar)

LOG = P / 'logs/a2_evaluate.log'
OUT = P / 'results/a'
FULL = ['age', 'sex', 'RR_Mean_Global', 'RR_Mean_Global_iqr', 'QRS_Dur_Global', 'QRS_Dur_Global_iqr',
        'PR_Int_Global', 'PR_Int_Global_iqr', 'P_Dur_Global', 'P_Dur_Global_iqr', 'QT_Int_Global', 'QT_Int_Global_iqr']
SMALL = FULL[:6]
THR_F = 0.2360882763700418


def log(m):
    with open(LOG, 'a', encoding='utf8') as f:
        f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {m}\n')
    print(m, flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def side(y, pf, ps, thr_s, label):
    """İki model, aynı kişiler: dm (Wilson) + AUC bootstrap + eşleştirilmiş ΔAUC (küçük − tam)."""
    rows = []
    bf = T.boot_auc(y, pf)
    bs = T.boot_auc(y, ps, pf)
    for who, p, thr, b in (('TAM (af_S4_DEVICE)', pf, THR_F, bf), ('KÜÇÜK (RR+QRS)', ps, thr_s, bs)):
        r = dict(kume=label, model=who, esik=thr, **T.dm(y, p >= thr), AUC=b['AUC'], AUC_lo=b['AUC_lo'], AUC_hi=b['AUC_hi'])
        if 'dAUC' in b:
            r.update(dAUC_kucuk_eksi_tam=b['dAUC'], dAUC_lo=b['dAUC_lo'], dAUC_hi=b['dAUC_hi'])
        rows.append(r)
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lock = json.loads((P / 'results/a_lock.json').read_text(encoding='utf8'))
    assert sha(P / 'results/a_lock.json') == (P / 'results/a_lock.sha256').read_text().split()[0]
    assert sha(V2 / lock['model_file']) == lock['model_sha256']
    thr_s = lock['threshold']
    small = joblib.load(V2 / lock['model_file'])
    full = joblib.load(P21 / 'models/af_S4_DEVICE.joblib')
    assert list(full.pipeline.feature_names_in_) == FULL and list(small.pipeline.feature_names_in_) == SMALL
    log(f'başla thr_small={thr_s!r} thr_full={THR_F!r}')

    f = OUT / 'dev.csv'
    if not f.exists():
        o = pd.read_csv(P / 'results/a_dev_oof.csv.gz'); v = pd.read_csv(P / 'results/a_dev_validation.csv')
        rows = side(o.target.to_numpy(), o.oof_full.to_numpy(), o.oof_small.to_numpy(), thr_s, 'Geliştirme fit 3-kat OOF (aday)')
        rows += side(v.target.to_numpy(), v.p_full.to_numpy(), v.p_small.to_numpy(), thr_s,
                     'Geliştirme validation (eşik seçim kümesi, iyimser)')
        pd.DataFrame(rows).to_csv(f, index=False); log('dev tamam')
    else:
        log('dev atlandı (mevcut)')

    f = OUT / 'internal_test.csv'
    if not f.exists():
        t = pd.read_pickle(P21 / 'data/processed/af_test_sealed.pkl').set_index('person_id')
        sp = json.loads((P21 / 'config/af_splits.json').read_text(encoding='utf8'))
        assert sorted(t.index) == sorted(sp['test'])
        y = t.target.to_numpy()
        pf = full.predict_proba(t[FULL])[:, 1]; ps = small.predict_proba(t[SMALL])[:, 1]
        rows = side(y, pf, ps, thr_s, 'İç test PTB-XL strat_fold 10 (daha önce açılmış)')
        pd.DataFrame(rows).to_csv(f, index=False)
        log('iç test tamam: ' + json.dumps({r['model']: [r['TP'], r['FP'], r['FN'], r['TN']] for r in rows}, ensure_ascii=False))
    else:
        log('iç test atlandı (mevcut)')

    f = OUT / 'external_mixture.csv'
    if not f.exists():
        d = pd.read_csv(P33 / 'results/records33.csv', dtype={'dx': str})
        k = d.status.eq('ok')
        X = d.loc[k, FULL].copy(); X[FULL[2:]] = X[FULL[2:]].astype(float)
        pf = full.predict_proba(X)[:, 1]
        g4 = float(np.max(np.abs(pf - d.loc[k, 'p'].to_numpy())))
        log(f'G4 records33 p max|Δ|={g4:.3e}'); assert g4 < 1e-12
        d['p_full'], d['p_small'] = np.nan, np.nan
        d.loc[k, 'p_full'] = pf
        d.loc[k, 'p_small'] = small.predict_proba(X[SMALL])[:, 1]
        # T.* fonksiyonlarına: p/dec = küçük model, base/bdec = tam model
        d['p'], d['dec'] = d.p_small, d.p_small >= thr_s
        d['base'], d['bdec'] = d.p_full, d.p_full >= THR_F
        d.loc[~k, ['dec', 'bdec']] = False
        A2 = T.binary_rows(d, 'A2 — AF vs sinüs ritmi', 'AF', ['SR'])
        B = T.binary_rows(d, 'B — AF vs diğer ritimler', 'AF', ['OTHER'])
        pd.DataFrame(A2 + B).replace({'skor': {'MODEL': 'KÜÇÜK (RR+QRS)', 'BASELINE': 'TAM (af_S4_DEVICE)'}}) \
            .to_csv(OUT / 'external_binary.csv', index=False)
        pd.DataFrame(T.rhythm_rows(d)).rename(columns=lambda c: c.replace('base_', 'tam_') if c.startswith('base_') else
                                              ('kucuk_' + c if c in ('FP', 'FPR', 'FPR_lo', 'FPR_hi') else c)) \
            .to_csv(OUT / 'external_rhythm_fpr.csv', index=False)
        MX = T.mixture_rows(d, 'Karışım — AF+SR+diğer (ağırlıklı)', ['SR', 'OTHER'])
        pd.DataFrame(MX).to_csv(f, index=False)
        # G5: tam model satırları XXXIII kayıtlı MODEL satırlarıyla aynı mı (TP/FP/FN/TN)
        ref = pd.concat([pd.read_csv(P33 / 'results/a2_results.csv'), pd.read_csv(P33 / 'results/b_results.csv')])
        ref = ref[(ref.skor == 'MODEL') & ref.analiz.isin(['A2 — birincil', 'B — birincil'])]
        mine = pd.DataFrame(A2 + B); mine = mine[mine.skor == 'BASELINE']
        a = ref[['TP', 'FP', 'FN', 'TN']].to_numpy(); b = mine[['TP', 'FP', 'FN', 'TN']].to_numpy()
        g5 = bool(a.shape == b.shape and (a == b).all())
        mref = pd.read_csv(P33 / 'results/mixture_results.csv'); mref = mref[mref.analiz == 'Karışım — birincil']
        g5m = bool(np.allclose(mref[['wTP', 'wFP', 'wFN', 'wTN']].to_numpy(),
                               pd.DataFrame(MX)[['base_wTP', 'base_wFP', 'base_wFN', 'base_wTN']].to_numpy()))
        log(f'G5 tam model XXXIII birincil satırlarıyla aynı: ikili={g5} karışım={g5m}')
        (OUT / 'external_gates.json').write_text(json.dumps(dict(G4_max_abs_dp=g4, G5_binary=g5, G5_mixture=g5m,
                                                                 n_ok=int(k.sum())), indent=1), encoding='utf8')
        log('dış test tamam')
    else:
        log('dış test atlandı (mevcut)')


if __name__ == '__main__':
    main()
