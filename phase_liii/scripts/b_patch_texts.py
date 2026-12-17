"""Phase LIII-b/d — yalnız metin yamaları (idempotent):
 b1. assistant_config.json texts_tr.refuse_scope: "karaciğer fibrozisi" -> "karaciğer sertliği (LSM ≥ 8 kPa)".
 b2. README.md model tablosu satır adı: "Karaciğer fibrozisi (`fibrosis_final`)" -> "Karaciğer sertliği (LSM ≥ 8 kPa) (`fibrosis_final`)".
 d.  app_config.json ui.reason_rules_tr: "^EKG pipeline başarısız: kayıt 10 sn'den kısa" kuralına next_step eklenir
     (kısa EKG ABSTAIN için "Ne yapmalıyım?" metni). Diğer kurallar ve next_steps_tr değişmez.
Registry, model, eşik ve KB bu betikte değişmez. Dosyaların satır sonu biçimi korunur."""
import json
from pathlib import Path

V2 = Path(__file__).resolve().parents[2]
SHORT_RE = "^EKG pipeline başarısız: kayıt 10 sn'den kısa"
NEXT = 'En az 10 saniyelik (5.000 örnek) bir 12 kanallı EKG kaydı yükleyin.'
log = []


def rw(path, fn):
    raw = path.read_bytes()
    crlf = b'\r\n' in raw
    s = raw.decode('utf8').replace('\r\n', '\n')
    new = fn(s)
    if new != s:
        path.write_bytes((new.replace('\n', '\r\n') if crlf else new).encode('utf8'))
        log.append(f'değişti: {path.relative_to(V2).as_posix()}')
    else:
        log.append(f'zaten güncel: {path.relative_to(V2).as_posix()}')


def asst(s):
    """Dosya özel biçimli (kompakt diziler); JSON yeniden yazılmaz, yalnız refuse_scope satırında metin değişir."""
    lines = s.split('\n')
    idx = [i for i, l in enumerate(lines) if l.lstrip().startswith('"refuse_scope":')]
    assert len(idx) == 1
    l = lines[idx[0]]
    if 'karaciğer fibrozisi' in l:
        assert l.count('karaciğer fibrozisi') == 1
        lines[idx[0]] = l.replace('karaciğer fibrozisi', 'karaciğer sertliği (LSM ≥ 8 kPa)')
    out = '\n'.join(lines)
    json.loads(out)
    return out


def readme(s):
    a, b = 'Karaciğer fibrozisi (`fibrosis_final`)', 'Karaciğer sertliği (LSM ≥ 8 kPa) (`fibrosis_final`)'
    assert s.count(a) + s.count(b) == 1
    return s.replace(a, b)


def appcfg(s):
    cfg = json.loads(s)
    hits = [r for r in cfg['ui']['reason_rules_tr'] if r['re'] == SHORT_RE]
    assert len(hits) == 1, hits
    hits[0]['next_step'] = NEXT
    return json.dumps(cfg, ensure_ascii=False, indent=1) + '\n'


# biçim kontrolü: yeniden serileştirme dosyayı başka yerde değiştirmemeli
for p in (V2 / 'app/backend/config/app_config.json',):
    s = p.read_bytes().decode('utf8').replace('\r\n', '\n')
    assert json.dumps(json.loads(s), ensure_ascii=False, indent=1) + '\n' == s, f'biçim farklı: {p}'
rw(V2 / 'app/backend/assistant/assistant_config.json', asst)
rw(V2 / 'README.md', readme)
rw(V2 / 'app/backend/config/app_config.json', appcfg)
print('\n'.join(log))
