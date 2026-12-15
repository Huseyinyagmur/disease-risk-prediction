"""Phase LI — C2/C4: gerçek sunucu süreci + gerçek Octave; TEMP/TMP yalıtılmış boş bir dizine yönlendirilir.
Çalışma boyunca dizin 50 ms'de bir taranır: hr_af_* dışına yazılan dosya var mı, sonunda ne kaldı? Ayrıca ECGDeli çalışma
dizini (Octave cwd), Octave ağacı, app/backend ve kullanıcı ev dizini kökü önce/sonra karşılaştırılır. Sunucu günlüğünde dosya adı,
yaş, öznitelik değerleri aranır. Örnek kayıt: depodaki açık PTB-XL örneği; yaş SENTETİK.
Kullanım: app/backend/.venv/Scripts/python.exe -B phase_li/scripts/c_temp_audit.py <boş_geçici_dizin>"""
import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx

V2 = Path(__file__).resolve().parents[2]
B = V2 / 'app/backend'
S = V2 / 'app/frontend/public/samples'
TMP = Path(sys.argv[1]).resolve()
TMP.mkdir(parents=True, exist_ok=True)
assert not any(TMP.iterdir()), 'geçici dizin boş olmalı'
WATCH = {'ecgdeli_kaynak_ve_cwd': V2 / 'Clinical_Optimization_Phase25/src', 'octave': V2 / 'Clinical_Optimization_Phase25/runtime/octave',
         'phase26_compat': V2 / 'Strong_Model_External_Validation_Phase26/src', 'phase28_pipeline': V2 / 'phase_xxviii/pipeline', 'app_backend': B}


def snap(root, deep=True):
    out = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in ('.venv', '__pycache__')] if deep else []
        for f in files:
            try:
                st = os.stat(os.path.join(d, f))
                out[os.path.relpath(os.path.join(d, f), root)] = (st.st_size, st.st_mtime_ns)
            except OSError:
                pass
    return out


before = {k: snap(p) for k, p in WATCH.items()}
home_b = set(os.listdir(Path.home()))
seen_out, seen_in, stop = set(), set(), threading.Event()


def poll():
    while not stop.is_set():
        for d, dirs, files in os.walk(TMP):
            rel = os.path.relpath(d, TMP)
            for f in files:
                r = f if rel == '.' else os.path.join(rel, f)
                if f == 'server.log':
                    continue
                (seen_in if rel.split(os.sep)[0].startswith('hr_af_') else seen_out).add(
                    os.sep.join(['hr_af_*'] + r.split(os.sep)[1:]) if rel.startswith('hr_af_') else r)
        time.sleep(0.05)


s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
log = TMP.parent / (TMP.name + '_server.log')
env = dict(os.environ, TEMP=str(TMP), TMP=str(TMP), TMPDIR=str(TMP), PYTHONUTF8='1')
threading.Thread(target=poll, daemon=True).start()
hea, dat = (S / '00691_hr.hea').read_bytes(), (S / '00691_hr.dat').read_bytes()
res = {}
with open(log, 'w', encoding='utf8') as fh:
    p = subprocess.Popen([sys.executable, '-B', str(B / 'run_server.py'), '--port', str(port)], cwd=B, env=env, stdout=fh, stderr=subprocess.STDOUT)
    try:
        c = httpx.Client(base_url=f'http://127.0.0.1:{port}', timeout=120)
        for _ in range(400):
            try:
                if c.get('/health').status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.25)

        def go(name, h, d):
            r = c.post('/ecg/af', files={'header_file': ('00691_hr.hea', h), 'signal_file': ('00691_hr.dat', d)}, data={'age_years': '61.5', 'sex': 'male'})
            res[name] = dict(http=r.status_code, status=(r.json().get('result') or {}).get('status'), temp_left=sorted(x.name for x in TMP.iterdir()))
            return r
        r = go('basarili', hea, dat)
        feats = r.json()['result']['pipeline']['features_ms']
        go('kesik_dat', hea, dat[:1000])
        go('bozuk_hea', hea.replace(b' 16 ', b' zz ', 12), dat)
        go('buyuk_dat_3MB', hea, b'\0' * (3 << 20))
        go('basarili_2', hea, dat)
    finally:
        p.terminate(); p.wait(timeout=30)
time.sleep(0.3); stop.set()
text = log.read_text(encoding='utf8', errors='replace')
marks = {'dosya_adi': '00691_hr', 'yas': '61.5', **{f'oznitelik_{k}': repr(v) for k, v in feats.items() if isinstance(v, float) and len(repr(v)) >= 5}}
after = {k: snap(p) for k, p in WATCH.items()}
out = dict(scenarios=res, files_seen_inside_hr_af=sorted(seen_in), files_seen_outside_hr_af=sorted(seen_out),
           temp_left_at_end=sorted(x.name for x in TMP.iterdir()),
           watched_dirs_changed={k: sorted(x for x in set(before[k]) | set(after[k]) if before[k].get(x) != after[k].get(x)) for k in WATCH},
           home_new_entries=sorted(set(os.listdir(Path.home())) - home_b),
           server_log_marker_hits=[k for k, v in marks.items() if v in text], server_log_lines=text.count('\n'))
(V2 / 'phase_li/outputs/c_temp_audit.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8', newline='\n')
print(json.dumps(out, ensure_ascii=False, indent=1)); print(text[:1500])
