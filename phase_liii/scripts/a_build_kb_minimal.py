"""Phase LIII-a — asistan KB'sinin yalnız ad değişikliği (+ 8–12 kPa notu) için asgari yeniden üretimi.

build_index.py'nin kendi fonksiyonları kullanılır (iç belgeler, parçalama, gömme, manifest biçimi aynı). Fark:
metni (doc_id, section, part, text) eski indekstekiyle birebir aynı olan parçaların gömme vektörü ESKİ indeksten
bayt düzeyinde kopyalanır; yalnız yeni/değişen parçalar yerel Ollama bge-m3 ile gömülür. Neden: indeks Ollama
0.40.16 ile üretilmişti; 0.40.22 ile tam yeniden gömme değişmeyen 471 parçada da vektörü kaydırıyor
(max |Δ| 0,002; phase_liii/results/a_kb_diff_full_rebuild.json). "Başka içerik değişmez" şartı vektör düzeyinde korunur.
Girdi: phase_liii/outputs/kb_before/index (Phase LII'deki kilitli indeks). Yeniden çalıştırılabilir; sonuç deterministiktir."""
import hashlib, importlib.util, json, sys
from array import array
from pathlib import Path
import httpx

V2 = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('build_index', V2 / 'app/backend/assistant/scripts/build_index.py')
B = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(B)
OLD = V2 / 'phase_liii/outputs/kb_before/index'

lock = json.loads(B.LOCK.read_text(encoding='utf8'))
em = lock['embed_model']
have = {m['name']: m['digest'] for m in httpx.get(B.OLLAMA + '/api/tags', timeout=10).json()['models']}
assert have.get(em['name']) == em['digest'], 'gömme modeli digest uyuşmuyor'
src = json.loads((B.KB / 'sources.json').read_text(encoding='utf8'))
for r in src['text_sources']:
    assert B.sha((B.ASSIST / r['text_file']).read_bytes()) == r['text_sha256'], r['text_file']

B.build_internal()
chunks = []
for f in sorted(B.INT.glob('*.md')):
    chunks += B.chunk_doc(f, 'internal')
for f in sorted((B.KB / 'external').glob('*.md')):
    chunks += B.chunk_doc(f, 'external')
for i, c in enumerate(chunks):
    c['chunk_id'] = f'{c["doc_id"]}#{i:04d}'

old_ch = [json.loads(l) for l in (OLD / 'chunks.jsonl').read_text(encoding='utf8').splitlines()]
old_raw = (OLD / 'embeddings.f32').read_bytes()
dim = len(old_raw) // 4 // len(old_ch)
key = lambda c: (c['doc_id'], c['section'], c['part'], c['text'])
old_vec = {key(c): old_raw[i * dim * 4:(i + 1) * dim * 4] for i, c in enumerate(old_ch)}
need = [i for i, c in enumerate(chunks) if key(c) not in old_vec]
texts = [f'{chunks[i]["title"]} — {chunks[i]["section"]}\n{chunks[i]["text"]}' for i in need]
new_vecs = [B.norm(v) for v in B.embed(texts, em['name'])] if need else []
blob = bytearray()
fresh = dict(zip(need, new_vecs))
for i, c in enumerate(chunks):
    if i in fresh:
        a = array('f', fresh[i])
        if sys.byteorder != 'little':
            a.byteswap()
        blob += a.tobytes()
    else:
        blob += old_vec[key(c)]
blob = bytes(blob)
cj = ''.join(json.dumps(c, ensure_ascii=False, sort_keys=True) + '\n' for c in chunks).encode('utf8')
(B.IDX / 'chunks.jsonl').write_bytes(cj)
(B.IDX / 'embeddings.f32').write_bytes(blob)
docs = sorted({c['doc_id'] for c in chunks})
man = dict(phase='XLVIII', generated_by='app/backend/assistant/scripts/build_index.py', embed_model=em,
           dim=dim, n_chunks=len(chunks), n_docs=len(docs), max_chars=B.MAX_CHARS,
           files={'chunks.jsonl': B.sha(cj), 'embeddings.f32': B.sha(blob),
                  '../sources.json': B.sha((B.KB / 'sources.json').read_bytes())},
           documents={f'{k}/{p.name}': B.sha(p.read_bytes()) for k in ('internal', 'external') for p in sorted((B.KB / k).glob('*.md'))})
man['phase_liii_note'] = ('Phase LIII: yalnız ad değişikliği + 8–12 kPa notu; metni değişmeyen parçaların vektörleri v2 indeksten '
                          'bayt düzeyinde korundu, yalnız yeni/değişen parçalar Ollama 0.40.22 + bge-m3 ile gömüldü '
                          '(phase_liii/scripts/a_build_kb_minimal.py).')
mp = B.IDX / 'manifest.json'
mp.write_text(json.dumps(man, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')
out = dict(n_chunks=len(chunks), reused=len(chunks) - len(need), embedded=len(need),
           embedded_chunks=[dict(chunk_id=chunks[i]['chunk_id'], section=chunks[i]['section'], part=chunks[i]['part']) for i in need],
           manifest_sha256=hashlib.sha256(mp.read_bytes()).hexdigest(), files=man['files'])
(V2 / 'phase_liii/results/a_kb_minimal_build.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
print(json.dumps(out, ensure_ascii=False, indent=1))
