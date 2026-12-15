"""Phase LI-b — kullanıcı kararı 1: osteo_final için age_cap80 ve 0,1 BMI korunur (düzeltme uygulanmaz);
bilinen sınırlılık app_config > ui.limitations_extra_tr ile arayüzde gösterilir (phase_li_b/PHASE_LI_B_REPORT.md A3–A4)."""
from conftest import base_person

NOTE = '80 yaş üstü kişiler 80 yaşında kabul edilir.'


def test_osteo_age_note_in_schema(client):
    ui = client.get('/schema').json()['ui']
    assert ui['limitations_extra_tr']['osteo_final'] == [NOTE]
    assert 'Phase LI-b' in ui['limitations_extra_source']


def test_osteo_age_cap80_kept(service):
    """Düzeltme uygulanmadı: 85 yaşındaki kişi modele 80 olarak girer; BMI 0,1'e yuvarlanır."""
    from healthrisk_api.validation import validate_fields
    f = base_person(age_years=85, sex='female', height_cm=160.0, weight_kg=60.0)
    F, _ = validate_fields(f, service.schema, service.extra_fields, service.conversions)
    fr = service.feature_vector('osteo_final', F)
    assert fr.values['age'] == 80.0
    assert fr.values['bmi'] == 23.4                      # 60 / 1,6² = 23,4375 -> 23,4
