"""Phase LI-b / B — asistan yeniden koşusu (kurulu Ollama). Kilitli değerlendiriciler değiştirilmeden çağrılır; yalnız çıktı
klasörü phase_li_b'ye yönlendirilir. Asistan modeli, promptu, sorular ve ölçütler aynıdır.
Çalıştırma: app/backend/.venv/Scripts/python.exe -B phase_li_b/scripts/b_rerun.py"""
import datetime
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
V2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(V2 / 'phase_xlviii/scripts'))
import run_eval  # noqa: E402
import run_v3  # noqa: E402

OUT = V2 / 'phase_li_b/results'
ver = lambda: json.load(urllib.request.urlopen('http://127.0.0.1:11434/api/version'))['version']
now = lambda: datetime.datetime.now().astimezone().isoformat(timespec='seconds')
sha = lambda p: hashlib.sha256((V2 / p).read_bytes()).hexdigest()

meta = dict(start=now(), ollama_before=ver(), sha={p: sha(p) for p in (
    'phase_xlviii/eval/questions.json', 'phase_xlviii/eval/v3_questions.json', 'phase_xlviii/scripts/run_eval.py',
    'phase_xlviii/scripts/run_v3.py', 'app/backend/assistant/assistant_config.json', 'app/backend/assistant/assistant_lock.json')})
sys.argv = ['run_eval.py', str(V2 / 'phase_xlviii/eval/questions.json'), str(OUT / 'b_eval67'), '--repeat', '2']
run_eval.main()
run_v3.OUT = OUT / 'b_v3'
run_v3.main()
meta.update(end=now(), ollama_after=ver())
assert meta['ollama_before'] == meta['ollama_after']
(OUT / 'b_run_meta.json').write_text(json.dumps(meta, indent=1), encoding='utf8', newline='\n')
print('TAMAM', meta)
