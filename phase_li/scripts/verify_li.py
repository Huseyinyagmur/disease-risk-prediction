"""Phase LI bütünlük denetimi: outputs/sha_before.json ve sha_after.json karşılaştırılır → outputs/verification_li.json.
phase_li/ hariç; izinli değişiklik: app/ ve README.md (görev E1). Kullanım: python -B phase_li/scripts/verify_li.py"""
import json
from pathlib import Path

O = Path(__file__).resolve().parents[1] / 'outputs'
b, a = (json.loads((O / f'sha_{k}.json').read_text(encoding='utf8')) for k in ('before', 'after'))
b, a = ({k: v for k, v in d.items() if not k.startswith('phase_li/')} for d in (b, a))
ch, de, ad = sorted(k for k in b if k in a and a[k] != b[k]), sorted(set(b) - set(a)), sorted(set(a) - set(b))
ok = lambda k: k.startswith('app/') or k == 'README.md'
LOGIC = ('app/backend/healthrisk_api/',)
r = dict(n_before=len(b), n_after=len(a), changed=ch, deleted=de, added=ad, changed_outside=[k for k in ch if not ok(k)], deleted_outside=[k for k in de if not ok(k)],
         added_outside=[k for k in ad if not ok(k)], backend_code_changed=[k for k in ch + de + ad if k.startswith(LOGIC)],
         joblib_changed=[k for k in ch + de + ad if k.endswith('.joblib')])
r['ok'] = not (r['changed_outside'] or r['deleted_outside'] or r['added_outside'] or r['backend_code_changed'] or r['joblib_changed'] or de)
(O / 'verification_li.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf8', newline='\n')
print(json.dumps(r, ensure_ascii=False, indent=1))
