"""Phase LII-D6 ek kanıtı: osteo_final'da 85 yaş modele 80 olarak girer (age_cap80). Arayüz modele giden değeri
göstermediği için uygulamanın kendi dönüşüm yolu (validate_fields -> Service.feature_vector) sentetik kişiyle ölçülür.
Olasılık yazılmaz; yalnız modele giden 'age' değeri ve araştırma sınıfı. Kullanım: app/backend/.venv python -B."""
import json, sys
sys.dont_write_bytecode = True
from pathlib import Path

V2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(V2 / 'app/backend'))
from healthrisk_api.service import Service  # noqa: E402
from healthrisk_api.validation import validate_fields  # noqa: E402

svc = Service()
# app/backend/tests/conftest.py base_person ile aynı sentetik kişi (gerçek kişi değildir)
base = dict(sex='female', pregnant=False, race_ethnicity='nh_white', height_cm=165, weight_kg=72, smoking_status='never',
            alcohol_drinks_per_day=0.2, glucocorticoid_ge1month=False, fracture_hip=False, fracture_wrist=False,
            fracture_spine=False, fracture_after_age20=False, parent_hip_fracture=False, menses_absent_12m=True,
            age_last_period_years=50, hrt_ever=False)
rows = []
for age in (62, 79, 80, 85, 89):
    F, _ = validate_fields(dict(base, age_years=age), svc.schema, svc.extra_fields, svc.conversions)
    fr = svc.feature_vector('osteo_final', F)
    r = svc.predict_model('osteo_final', F)
    rows.append(dict(girilen_yas=age, modele_giden_age=fr.values['age'], durum=r['status'],
                     sinif=(r['decision'] or {}).get('research_class')))
same = rows[2]['sinif'] == rows[3]['sinif'] == rows[4]['sinif']
out = dict(model='osteo_final', transform='age_cap80', satirlar=rows, ayni_sinif_80_85_89=same,
           sonuc=all(r['modele_giden_age'] == min(r['girilen_yas'], 80) for r in rows))
(V2 / 'phase_lii/results/d6_age_cap_check.json').write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf8')
print(json.dumps(out, indent=1, ensure_ascii=False))
