"""Phase LI — B: osteoporoz varsayılan seçimi ve kısa not (yalnız sunum; model, eşik, uygunluk, registry, şema değişmez).
Metindeki sayılar kaynak çıktılardan doğrulanır; tutmazsa yazılmaz. Tekrar çalıştırılabilir (V2 kökünden, python -B)."""
import json
from pathlib import Path

import csv

V2 = Path(__file__).resolve().parents[2]
P = V2 / 'app/backend/config/app_config.json'

# --- sayı doğrulaması (kayıtlı çıktılar)
rows = {r['analiz']: r for r in csv.DictReader(open(V2 / 'phase_xxx/results/osteo_test_results.csv', encoding='utf8'))}
m, o = rows['BİRİNCİL MODEL (D+E+F+H) — erkek'], rows['OST birincil (K<2, E<=3) — erkek']
assert (int(m['TP']), int(m['pos'])) == (15, 31)
assert float(o['dAUC_lo']) < 0 < float(o['dAUC_hi'])            # erkekte OST'ye üstünlük gösterilemedi
dev = {r['cinsiyet']: r for r in json.loads((V2 / 'phase_xxx/results/osteo_dev_summary.json').read_text(encoding='utf8'))['ekler']['by_sex']
       if r['yontem'] == 'MODEL (kilitli eşik)'}
assert (dev['female']['n'], dev['female']['pos'], dev['male']['n'], dev['male']['pos']) == (4174, 455, 4461, 111)

NOTE = ('Model kadın ve erkek verisiyle birlikte geliştirildi; geliştirme verisinde osteoporozu olan 566 kişinin 455\'i kadındı. '
        'Erkeklerde duyarlılık düşük (zamansal testte 31 pozitifin 15\'i yakalandı) ve OST skoruna üstünlük gösterilemedi.')

raw = P.read_bytes()
cfg = json.loads(raw.decode('utf8'))
ui = cfg['ui']
ui['default_selected_module_labels'] = ['ana modül']
ui['default_selected_source'] = ('Phase LI (danışman isteği): ilk açılışta yalnız ana modüller (AF, fibrozis) seçili; osteoporoz ve deneyseller '
                                 'seçili gelmez, listede kalır. Önceki (Phase L): ana + araştırma modülü.')
ui['model_notes_source'] = ('Phase LI (danışman isteği): sonuç ve model kartında kısa not. Sayılar: phase_xxx/results/osteo_test_results.csv '
                            '(erkek satırları), phase_xxx/results/osteo_dev_summary.json (by_sex).')
ui['model_notes_tr'] = {'osteo_final': NOTE}
txt = json.dumps(cfg, ensure_ascii=False, indent=1) + '\n'
if b'\r\n' in raw:
    txt = txt.replace('\n', '\r\n')
P.write_bytes(txt.encode('utf8'))
print('yazıldı')
