"""Phase LIII-a — eski ve yeni KB indeksinin parça ve gömme düzeyinde farkı.
Eşleme anahtarı: (doc_id, section, part, text). Değişmeyen parçalarda gömme vektörü farkı (max |Δ|, kosinüs) ölçülür.
Çıktı: phase_liii/results/a_kb_diff.json (+ değişen parçaların eski/yeni metni)."""
import hashlib, json, sys
from pathlib import Path
import numpy as np

V2 = Path(__file__).resolve().parents[2]
OLD = V2 / 'phase_liii/outputs/kb_before/index'
NEW = V2 / 'app/backend/assistant/kb/index'


def load(d):
    ch = [json.loads(l) for l in (d / 'chunks.jsonl').read_text(encoding='utf8').splitlines()]
    v = np.fromfile(d / 'embeddings.f32', dtype='<f4').reshape(len(ch), -1)
    return ch, v


key = lambda c: (c['doc_id'], c['section'], c['part'], c['text'])
oc, ov = load(OLD)
nc, nv = load(NEW)
om = {key(c): i for i, c in enumerate(oc)}
nm = {key(c): i for i, c in enumerate(nc)}
same = [k for k in nm if k in om]
added = [k for k in nm if k not in om]
removed = [k for k in om if k not in nm]
d = np.array([np.abs(nv[nm[k]] - ov[om[k]]).max() for k in same])
cos = np.array([float(nv[nm[k]] @ ov[om[k]]) for k in same])
other_meta = [k for k in same if {x: oc[om[k]][x] for x in oc[om[k]] if x != 'chunk_id'} != {x: nc[nm[k]][x] for x in nc[nm[k]] if x != 'chunk_id'}]
out = dict(old_n=len(oc), new_n=len(nc), unchanged=len(same), added=len(added), removed=len(removed),
           unchanged_metadata_diff=len(other_meta),
           unchanged_embedding_max_abs_diff=float(d.max()), unchanged_embedding_min_cosine=float(cos.min()),
           unchanged_bitwise_identical=int((d == 0).sum()),
           removed_chunks=[dict(doc_id=k[0], section=k[1], part=k[2], text=k[3]) for k in removed],
           added_chunks=[dict(doc_id=k[0], section=k[1], part=k[2], text=k[3]) for k in added],
           sha256={f: dict(old=hashlib.sha256((OLD / f).read_bytes()).hexdigest(), new=hashlib.sha256((NEW / f).read_bytes()).hexdigest())
                   for f in ('chunks.jsonl', 'embeddings.f32', 'manifest.json')})
(V2 / 'phase_liii/results/a_kb_diff.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
print(json.dumps({k: v for k, v in out.items() if k not in ('removed_chunks', 'added_chunks')}, ensure_ascii=False, indent=1))
for k in removed: print('- ', k[0], '|', k[1], '|', k[2], '|', k[3][:150].replace('\n', ' '))
for k in added: print('+ ', k[0], '|', k[1], '|', k[2], '|', k[3][:150].replace('\n', ' '))
