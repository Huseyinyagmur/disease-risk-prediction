"""Phase LI-b — kullanıcı kararı 1: osteoporoz düzeltmesi UYGULANMAZ (age_cap80 ve 0,1 BMI kalır); bilinen sınırlılık
olarak sonuç kartı ve model kartına not eklenir. Yalnız app_config.json > ui.limitations_extra_tr / limitations_extra_source.
(Asistan bilgi tabanı bu alanı indekslemez: app/backend/assistant/scripts/build_index.py.) Tekrar çalıştırılabilir."""
import json
from pathlib import Path

P = Path(__file__).resolve().parents[2] / 'app/backend/config/app_config.json'
NOTE = '80 yaş üstü kişiler 80 yaşında kabul edilir.'
cfg = json.loads(P.read_text(encoding='utf8'))
ui = cfg['ui']
ui['limitations_extra_tr']['osteo_final'] = [NOTE]
src = ui['limitations_extra_source']
add = (' Phase LI-b (kullanıcı kararı 1): osteo_final için "80 yaş üstü kişiler 80 yaşında kabul edilir" (age_cap80 korunur; '
       'phase_li_b/PHASE_LI_B_REPORT.md A3–A4: zamansal testte karar etkisi 0, geliştirmede 7.513 kişiden 15).')
if 'Phase LI-b' not in src:
    ui['limitations_extra_source'] = src + add
txt = json.dumps(cfg, ensure_ascii=False, indent=1) + '\n'
P.write_bytes(txt.replace('\n', '\r\n').encode('utf8') if b'\r\n' in P.read_bytes() else txt.encode('utf8'))
print('ok')
