"""Phase LII-A1 — RR+QRS küçük AF modeli: kapılar G1–G3, küçük model fit, validation'da BALANCED eşik, kilit.
İç test ve dış test dosyaları bu betikte OKUNMAZ. Çalıştırma: Focused_Current_Disease_Improvement_2026/.venv python.
Yeniden başlatılırsa: results/a_lock.json varsa hiçbir şey yapmaz (kilit değiştirilmez)."""
import hashlib, json, sys, time
sys.dont_write_bytecode = True  # önceki faz klasörüne __pycache__ yazılmasın
from pathlib import Path
import numpy as np, pandas as pd, joblib

P = Path(__file__).resolve().parents[1]
V2 = P.parent
P21 = V2 / 'All_Disease_Improvement_Phase21'
sys.path.insert(0, str(P21 / 'src'))
sys.path.insert(0, str(P21 / 'src/training'))
import run as R  # noqa: E402  (yalnız fonksiyonlar; main çağrılmaz, persist çağrılmaz)
from common import CalibratedResearchModel, SEED  # noqa: E402
from features.thresholds import thresholds  # noqa: E402

LOG = P / 'logs/a1_fit_lock.log'
LOCK = P / 'results/a_lock.json'
FULL = ['age', 'sex', 'RR_Mean_Global', 'RR_Mean_Global_iqr', 'QRS_Dur_Global', 'QRS_Dur_Global_iqr',
        'PR_Int_Global', 'PR_Int_Global_iqr', 'P_Dur_Global', 'P_Dur_Global_iqr', 'QT_Int_Global', 'QT_Int_Global_iqr']
SMALL = FULL[:6]
THR_FULL = 0.2360882763700418


def log(msg):
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, 'a', encoding='utf8') as f:
        f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}\n')
    print(msg, flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    if LOCK.exists():
        log('a_lock.json mevcut — kilit değiştirilmez, çıkılıyor'); return
    proto = P / 'config/protocol_a_rrqrs.md'
    assert sha(proto) == (P / 'config/protocol_a_rrqrs.sha256').read_text().split()[0], 'protokol SHA uyuşmuyor'
    card = json.loads((P21 / 'models/af_S4_DEVICE.json').read_text(encoding='utf8'))
    assert card['required_features'] == FULL
    t = next(x for x in json.loads((P21 / 'dataset_registry.json').read_text(encoding='utf8')) if x['key'] == 'af')
    t = dict(t); t['panels'] = dict(t['panels']); t['panels']['S_RRQRS'] = SMALL
    d = pd.read_pickle(P21 / 'data/processed/af_development.pkl').set_index('person_id')
    s = json.loads((P21 / 'config/af_splits.json').read_text(encoding='utf8'))
    train, val = d.loc[s['fit']], d.loc[s['validation']]
    assert not set(s['fit']) & set(s['validation']) and not set(s['test']) & (set(s['fit']) | set(s['validation']))
    log(f'fit n={len(train)} pos={int(train.target.sum())}; validation n={len(val)} pos={int(val.target.sum())}')
    params = card['params']
    gates = {}

    def build(panel):
        e = R.pipeline(t, panel, 'LightGBM', params)
        got = e.named_steps['model'].get_params()
        exp = card['actual_estimator_parameters']
        diff = {k: (got.get(k), v) for k, v in exp.items() if got.get(k) != v}
        assert not diff, f'hiperparametre farkı: {diff}'
        return e

    out = {}
    for panel, feats in (('S4_DEVICE', FULL), ('S_RRQRS', SMALL)):
        X = train[feats]
        e = build(panel)
        tag = dict(task='af', panel=panel, family='LightGBM', strategy='phase_lii', hpo=False)
        ap, sd, oof = R.cv(e, X, train.target, train.group_id, tag)
        e.fit(X, train.target)
        m = CalibratedResearchModel(e, 'raw')
        pv = m.predict_proba(val[feats])[:, 1].astype(float)
        sc, curve = thresholds(val.target, pv)
        out[panel] = dict(model=m, oof=oof, pv=pv, sc=sc, ap=ap, sd=sd, curve=curve)
        log(f'{panel}: cv_ap={ap:.4f}±{sd:.4f} BALANCED thr={sc["BALANCED"]["threshold"]!r} '
            f'constraints_met={sc["BALANCED"]["constraints_met"]}')
    # --- kapılar
    ref_val = pd.read_csv(P21 / 'results/af_S4_DEVICE_selected_validation_predictions.csv').set_index('person_id')
    g1 = float(np.max(np.abs(ref_val.loc[val.index, 'research_score'].to_numpy() - out['S4_DEVICE']['pv'])))
    frozen = joblib.load(P21 / 'models/af_S4_DEVICE.joblib')
    g1b = float(np.max(np.abs(frozen.predict_proba(val[FULL])[:, 1] - out['S4_DEVICE']['pv'])))
    g2 = out['S4_DEVICE']['sc']['BALANCED']['threshold']
    ref_oof = pd.read_csv(P21 / 'experiments/oof/af_0705.csv.gz').set_index('person_id')
    g3 = float(np.max(np.abs(ref_oof.loc[train.index, 'raw_oof'].to_numpy() - out['S4_DEVICE']['oof'])))
    gates = dict(G1_val_pred_max_abs_diff=g1, G1b_frozen_joblib_val_max_abs_diff=g1b, G2_threshold=g2,
                 G2_equal=bool(g2 == THR_FULL), G3_oof_max_abs_diff=g3,
                 G1_pass=bool(g1 < 1e-9), G3_pass=bool(g3 < 1e-9))
    log('kapılar: ' + json.dumps(gates))
    if not (gates['G1_pass'] and gates['G2_equal'] and gates['G3_pass']):
        (P / 'results/a_gates_FAILED.json').write_text(json.dumps(gates, indent=1), encoding='utf8')
        log('KAPI BAŞARISIZ — durduruldu'); sys.exit(2)
    # --- küçük model kaydı ve kilit
    sm = out['S_RRQRS']
    mfile = P / 'results/af_rrqrs_small.joblib'
    joblib.dump(sm['model'], mfile)
    oof_df = pd.DataFrame(dict(person_id=train.index, target=train.target.to_numpy(),
                               oof_full=out['S4_DEVICE']['oof'], oof_small=sm['oof']))
    oof_df.to_csv(P / 'results/a_dev_oof.csv.gz', index=False, compression='gzip')
    val_df = pd.DataFrame(dict(person_id=val.index, target=val.target.to_numpy(),
                               p_full=out['S4_DEVICE']['pv'], p_small=sm['pv']))
    val_df.to_csv(P / 'results/a_dev_validation.csv', index=False)
    sm['curve'].to_csv(P / 'results/a_small_validation_thresholds.csv', index=False)
    lock = dict(phase='LII-A', created=time.strftime('%Y-%m-%dT%H:%M:%S'),
                protocol_sha256=sha(proto), features=SMALL, algorithm='LightGBM (Phase21 run.pipeline, raw)',
                params=params, actual_estimator_parameters=sm['model'].pipeline.named_steps['model'].get_params(),
                seed=SEED, cv_ap=sm['ap'], cv_ap_sd=sm['sd'],
                threshold=sm['sc']['BALANCED']['threshold'], threshold_rule='Phase21 thresholds() BALANCED, validation (strat_fold 9)',
                threshold_constraints_met=sm['sc']['BALANCED']['constraints_met'],
                validation_metrics_at_threshold=sm['sc']['BALANCED']['metrics'],
                full_model_threshold=THR_FULL, model_file=str(mfile.relative_to(V2)).replace('\\', '/'),
                model_sha256=sha(mfile), dev_oof_sha256=sha(P / 'results/a_dev_oof.csv.gz'),
                dev_validation_sha256=sha(P / 'results/a_dev_validation.csv'), gates=gates,
                test_accessed=False, external_accessed=False,
                note='Yalnız araştırma çıktısı; app/ ve registry\'ye eklenmez.')
    LOCK.write_text(json.dumps(lock, indent=1, ensure_ascii=False, default=float), encoding='utf8')
    (P / 'results/a_lock.sha256').write_text(f'{sha(LOCK)}  a_lock.json\n', encoding='utf8')
    log(f'KİLİTLENDİ thr_small={lock["threshold"]!r} model_sha={lock["model_sha256"]}')


if __name__ == '__main__':
    main()
