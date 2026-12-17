"""Phase LII-A3 — dış testte (Phase XXXIII B kümesi, havuz) ritim alt gruplarında iki modelin yanlış pozitif kayıtlarının
örtüşmesi (ikisi de / yalnız tam / yalnız küçük). Kilitli modeller ve eşikler; yeni seçim yok. Kayıt kimliği yazılmaz."""
import json, sys
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd, joblib

P = Path(__file__).resolve().parents[1]
V2 = P.parent
P21 = V2 / 'All_Disease_Improvement_Phase21'
sys.path.insert(0, str(P21 / 'src'))
FULL = ['age', 'sex', 'RR_Mean_Global', 'RR_Mean_Global_iqr', 'QRS_Dur_Global', 'QRS_Dur_Global_iqr',
        'PR_Int_Global', 'PR_Int_Global_iqr', 'P_Dur_Global', 'P_Dur_Global_iqr', 'QT_Int_Global', 'QT_Int_Global_iqr']
lock = json.loads((P / 'results/a_lock.json').read_text(encoding='utf8'))
small, full = joblib.load(V2 / lock['model_file']), joblib.load(P21 / 'models/af_S4_DEVICE.joblib')
d = pd.read_csv(V2 / 'phase_xxxiii/results/records33.csv', dtype={'dx': str})
d = d[d.status.eq('ok') & d.grp.eq('OTHER')].copy()
X = d[FULL].copy(); X[FULL[2:]] = X[FULL[2:]].astype(float)
d['f'] = full.predict_proba(X)[:, 1] >= 0.2360882763700418
d['s'] = small.predict_proba(X[FULL[:6]])[:, 1] >= lock['threshold']
rows = []
for rg in ['Sinüs taşikardisi', 'Sinüs bradikardisi', 'Sinüs aritmisi', 'PAC/SVPB', 'PVC', 'Pacing', 'Diğer']:
    h = d[d[f'r_{rg}']]
    rows.append(dict(ritim=rg, n=len(h), FP_tam=int(h.f.sum()), FP_kucuk=int(h.s.sum()), ikisi_de=int((h.f & h.s).sum()),
                     yalniz_tam=int((h.f & ~h.s).sum()), yalniz_kucuk=int((~h.f & h.s).sum())))
h = d
rows.append(dict(ritim='Tüm diğer ritimler (B, havuz)', n=len(h), FP_tam=int(h.f.sum()), FP_kucuk=int(h.s.sum()),
                 ikisi_de=int((h.f & h.s).sum()), yalniz_tam=int((h.f & ~h.s).sum()), yalniz_kucuk=int((~h.f & h.s).sum())))
out = pd.DataFrame(rows)
out.to_csv(P / 'results/a/external_rhythm_fp_overlap.csv', index=False)
print(out.to_string())
