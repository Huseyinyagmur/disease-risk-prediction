"""Phase LII-B — karaciğer sertliği terminolojisi (yalnız görünen metin). app_config.json > ui:
disease_names_tr.liver_fibrosis, model_names_tr.fibrosis_final -> "Karaciğer sertliği (LSM ≥ 8 kPa)";
model_notes_tr.fibrosis_final -> 8–12 kPa notu (sonuç kartı + model kartı). Model kimliği, registry, eşik, model dosyası
ve asistanın kilitli KB'si DEĞİŞMEZ. Tekrar çalıştırılabilir (idempotent)."""
import json
from pathlib import Path

P = Path(__file__).resolve().parents[2] / 'app/backend/config/app_config.json'
NAME = 'Karaciğer sertliği (LSM ≥ 8 kPa)'
NOTE = "8–12 kPa aralığı tek başına kesin fibrozis tanısı değildir; sonuç FibroScan'e yönlendirme amaçlıdır."
raw = P.read_bytes()
cfg = json.loads(raw.decode('utf8'))
ui = cfg['ui']
before = dict(disease=ui['disease_names_tr']['liver_fibrosis'], model=ui['model_names_tr']['fibrosis_final'],
              note=ui['model_notes_tr'].get('fibrosis_final'))
ui['disease_names_tr']['liver_fibrosis'] = NAME
ui['model_names_tr']['fibrosis_final'] = NAME
ui['model_notes_tr']['fibrosis_final'] = NOTE
add = (' Phase LII (danışman isteği): fibrosis_final için karaciğer sertliği (LSM ≥ 8 kPa) terminolojisi ve 8–12 kPa notu; '
       'model kimliği/registry/eşik değişmedi.')
if 'Phase LII' not in ui['model_notes_source']:
    ui['model_notes_source'] += add
txt = json.dumps(cfg, ensure_ascii=False, indent=1) + '\n'
P.write_bytes(txt.replace('\n', '\r\n').encode('utf8') if b'\r\n' in raw else txt.encode('utf8'))
print(json.dumps(dict(before=before, after=dict(disease=NAME, model=NAME, note=NOTE)), ensure_ascii=False, indent=1))
