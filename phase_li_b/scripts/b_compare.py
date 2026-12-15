"""Phase LI-b / B — 0.40.21 koşusunu önceki koşularla kategori ve soru bazında karşılaştırır (yalnız okur).
Tabanlar: phase_xlviii/eval/results (Ollama 0.40.16 kilit sürümü, XLVIII kodu), phase_l2/eval_regression (bugünkü asistan kodu;
o koşunun Ollama sürümü kayıtlı değil), phase_xlviii/eval/v3_results (0.40.16, kırmızı bayrak kuralları öncesi kod)."""
import csv
import json
from pathlib import Path

V2 = Path(__file__).resolve().parents[2]
R = V2 / 'phase_li_b/results'


def load67(p):
    runs = json.loads((V2 / p / 'eval_answers.json').read_text(encoding='utf8'))
    return [{r['id']: r for r in run} for run in runs]


new = load67('phase_li_b/results/b_eval67')
base = {'XLVIII (0.40.16)': load67('phase_xlviii/eval/results')[0], 'L2 (sürüm kayıtsız, aynı kod)': load67('phase_l2/eval_regression')[0]}
ids = list(new[0])
groups = sorted({r['group'] for r in new[0].values()})
cat, rows = [], []
for g in groups + ['TOPLAM']:
    sel = [i for i in ids if g == 'TOPLAM' or new[0][i]['group'] == g]
    c = dict(grup=g, n=len(sel), **{k: sum(b[i]['pass'] for i in sel) for k, b in base.items()},
             **{f'0.40.21 tur{j + 1}': sum(n[i]['pass'] for i in sel) for j, n in enumerate(new)})
    cat.append(c)
for i in ids:
    n0 = new[0][i]
    rec = dict(id=i, grup=n0['group'], soru=n0['question'])
    for k, b in base.items():
        rec[k] = int(b[i]['pass']); rec[k + ' rota'] = b[i]['route']
    for j, n in enumerate(new):
        rec[f'0.40.21 tur{j + 1}'] = int(n[i]['pass']); rec[f'0.40.21 tur{j + 1} rota'] = n[i]['route']
    rec['L2 ile ayni metin (tur1)'] = int(base['L2 (sürüm kayıtsız, aynı kod)'][i]['final_answer'] == n0['final_answer'])
    rec['0.40.21 basarisizlik nedeni'] = '; '.join(n0['fail_reasons'])
    rows.append(rec)
diff = [r for r in rows if len({r[k] for k in r if k in base or k.startswith('0.40.21 tur') and not k.endswith('rota')}) > 1]
# v3
o = {r['id']: r for r in json.loads((V2 / 'phase_xlviii/eval/v3_results/answers.json').read_text(encoding='utf8'))}
v = {r['id']: r for r in json.loads((R / 'b_v3/answers.json').read_text(encoding='utf8'))}
v3cat = [dict(grup=g, n=sum(1 for x in o.values() if x['group'] == g), **{'XLVIII v3 (0.40.16)': sum(x['passed'] for x in o.values() if x['group'] == g),
              '0.40.21': sum(x['passed'] for x in v.values() if x['group'] == g)}) for g in ('P', 'G', 'R', 'S')]
v3diff = [dict(id=i, grup=o[i]['group'], soru=o[i]['question'], onceki=int(o[i]['passed']), onceki_rota=o[i]['route'], yeni=int(v[i]['passed']), yeni_rota=v[i]['route'])
          for i in o if o[i]['passed'] != v[i]['passed'] or o[i]['route'] != v[i]['route']]
summ = dict(kategori_67=cat, farkli_sorular_67=[{k: r[k] for k in r if k != 'soru'} for r in diff], v3_kategori=v3cat, v3_farkli=v3diff,
            tekrar_0_40_21=json.loads((R / 'b_eval67/eval_summary.json').read_text(encoding='utf8')).get('determinism'),
            l2_ile_ayni_metin_tur1=sum(r['L2 ile ayni metin (tur1)'] for r in rows), run_meta=json.loads((R / 'b_run_meta.json').read_text(encoding='utf8')))
(V2 / 'phase_li_b/outputs/b_compare.json').write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding='utf8', newline='\n')
with open(R / 'b_soru_karsilastirma_67.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(json.dumps({k: summ[k] for k in ('kategori_67', 'farkli_sorular_67', 'v3_kategori', 'v3_farkli', 'tekrar_0_40_21', 'l2_ile_ayni_metin_tur1')}, ensure_ascii=False, indent=0))
