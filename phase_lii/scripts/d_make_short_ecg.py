"""Phase LII-D2 — kısa EKG test dosyası: 00691_hr kaydının ilk 2.500 örneği (5 sn, 12 kanal, 500 Hz, format 16).
Kapı: kaynak başlıktaki ilk değer ve checksum'lar tam kayıttan (5.000 örnek) yeniden hesaplanıp birebir doğrulanır;
aynı yöntemle 2.500 örnek için yeniden hesaplanır. Çıktı yalnız phase_lii/demo/ (app/ içine EKLENMEZ)."""
import hashlib, json
from pathlib import Path
import numpy as np

V2 = Path(__file__).resolve().parents[2]
SRC = V2 / 'app/frontend/public/samples'
OUT = V2 / 'phase_lii/demo'
REC, NEW, N = '00691_hr', 'kisa_ekg_5sn', 2500


def parse(hea):
    lines = [l for l in hea.read_text().splitlines() if l.strip() and not l.startswith('#')]
    name, nsig, fs, nsamp = lines[0].split()[:4]
    sigs = [l.split() for l in lines[1:1 + int(nsig)]]
    return lines[0].split(), sigs


rec, sigs = parse(SRC / f'{REC}.hea')
nsig, nsamp = int(rec[1]), int(rec[3])
assert all(s[1] == '16' for s in sigs)
x = np.fromfile(SRC / f'{REC}.dat', dtype='<i2')
assert x.size == nsig * nsamp, (x.size, nsig, nsamp)
x = x.reshape(nsamp, nsig)


def first_and_checksum(a):
    return [int(a[0, i]) for i in range(a.shape[1])], [int(a[:, i].astype(np.int64).sum() % 65536) for i in range(a.shape[1])]


f0, c0 = first_and_checksum(x)
gate = dict(first_ok=f0 == [int(s[5]) for s in sigs], checksum_ok=c0 == [int(s[6]) for s in sigs])
assert gate['first_ok'] and gate['checksum_ok'], gate
y = np.ascontiguousarray(x[:N])
f1, c1 = first_and_checksum(y)
OUT.mkdir(parents=True, exist_ok=True)
y.astype('<i2').tofile(OUT / f'{NEW}.dat')
head = [f'{NEW} {nsig} {rec[2]} {N}'] + [' '.join([f'{NEW}.dat'] + s[1:5] + [str(f1[i]), str(c1[i])] + s[7:])
                                         for i, s in enumerate(sigs)]
(OUT / f'{NEW}.hea').write_text('\n'.join(head) + '\n', encoding='ascii', newline='\n')
meta = dict(source=f'app/frontend/public/samples/{REC} (PTB-XL, açık PhysioNet kaydı)', samples=N, seconds=N / int(rec[2]),
            channels=nsig, fs=int(rec[2]), gate_source_header=gate,
            sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT / f'{NEW}.hea', OUT / f'{NEW}.dat')})
(OUT / f'{NEW}.json').write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding='utf8')
print(json.dumps(meta, indent=1, ensure_ascii=False))
print((OUT / f'{NEW}.hea').read_text())
