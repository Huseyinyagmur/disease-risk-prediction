"""Phase LIII-g — başlangıç/bitiş SHA256 envanteri karşılaştırması. Önceki fazlar (phase_liii ve app/ dışı her şey) için
değişen/silinen/yeni = 0 beklenir. app/ için değişenler, git HEAD (fe65cc9) karşılığıyla birlikte listelenir; başlangıç taraması
ilk app düzenlemeleriyle eşzamanlı koştuğu için app/ dosyalarının asıl tabanı git HEAD'dir."""
import json, subprocess, hashlib
from pathlib import Path
V2 = Path(__file__).resolve().parents[2]
R = V2 / 'phase_liii/results'
s = json.loads((R / 'sha_start.json').read_text(encoding='utf8'))
e = json.loads((R / 'sha_end.json').read_text(encoding='utf8'))
s = s.get('files', s); e = e.get('files', e)
ours = lambda p: p.startswith('phase_liii/')  # noqa: E731
chg = sorted(p for p in s.keys() & e.keys() if s[p] != e[p] and not ours(p))
dele = sorted(p for p in s.keys() - e.keys() if not ours(p))
new = sorted(p for p in e.keys() - s.keys() if not ours(p))
prev = lambda L: [p for p in L if not p.startswith('app/') and p != 'README.md']  # noqa: E731
# app/ + README: git HEAD'e göre değişenler (çalışma ağacı)
git = subprocess.run(['git', 'status', '--porcelain', '--', 'app', 'README.md'], cwd=V2, capture_output=True, text=True, encoding='utf8').stdout.splitlines()
out = dict(n_start=len(s), n_end=len(e),
           onceki_fazlar=dict(degisen=prev(chg), silinen=prev(dele), yeni=prev(new)),
           app_readme_tarama_farki=dict(degisen=[p for p in chg if p not in prev(chg)], silinen=[p for p in dele if p not in prev(dele)],
                                        yeni=[p for p in new if p not in prev(new)]),
           app_readme_git_head_fe65cc9=git)
(R / 'sha_compare.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8', newline='\n')
print(json.dumps(out, ensure_ascii=False, indent=1))
