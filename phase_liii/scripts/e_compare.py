"""Phase LIII-e — 0.40.22 koşusunu 0.40.16 (XLVIII) ve 0.40.21 (LI-b) ile kategori ve soru bazında karşılaştırır (yalnız okur).
Not: 0.40.16 tabanı XLVIII kodu + v2 KB; 0.40.21 tabanı bugünkü asistan kodu + v2 KB; 0.40.22 = bugünkü kod + v3 KB (yalnız ad değişikliği)."""
import csv, json
from pathlib import Path

V2 = Path(__file__).resolve().parents[2]
R = V2 / 'phase_liii/results'
load67 = lambda p: [{r['id']: r for r in run} for run in json.loads((V2 / p / 'eval_answers.json').read_text(encoding='utf8'))]  # noqa: E731
vers = {'0.40.16 (XLVIII)': load67('phase_xlviii/eval/results'), '0.40.21 (LI-b)': load67('phase_li_b/results/b_eval67'),
        '0.40.22 (LIII)': load67('phase_liii/results/e_eval67')}
cols = [(k, j) for k, runs in vers.items() for j in range(len(runs))]
name = lambda k, j: f'{k} tur{j + 1}'  # noqa: E731
new = vers['0.40.22 (LIII)']
ids = list(new[0])
groups = sorted({r['group'] for r in new[0].values()})
cat = []
for g in groups + ['TOPLAM']:
    sel = [i for i in ids if g == 'TOPLAM' or new[0][i]['group'] == g]
    cat.append(dict(grup=g, n=len(sel), **{name(k, j): sum(vers[k][j][i]['pass'] for i in sel) for k, j in cols}))
rows = []
for i in ids:
    rec = dict(id=i, grup=new[0][i]['group'], soru=new[0][i]['question'])
    for k, j in cols:
        rec[name(k, j)] = int(vers[k][j][i]['pass']); rec[name(k, j) + ' rota'] = vers[k][j][i]['route']
    rec['0.40.21 tur1 ile ayni metin'] = int(vers['0.40.21 (LI-b)'][0][i]['final_answer'] == new[0][i]['final_answer'])
    rec['0.40.22 basarisizlik nedeni (tur1)'] = '; '.join(new[0][i]['fail_reasons'])
    rows.append(rec)
diff = [r for r in rows if len({r[name(k, j)] for k, j in cols}) > 1]
v3 = {'0.40.16 (XLVIII)': 'phase_xlviii/eval/v3_results/answers.json', '0.40.21 (LI-b)': 'phase_li_b/results/b_v3/answers.json',
      '0.40.22 (LIII)': 'phase_liii/results/e_v3/answers.json'}
v3 = {k: {r['id']: r for r in json.loads((V2 / p).read_text(encoding='utf8'))} for k, p in v3.items()}
n3 = v3['0.40.22 (LIII)']
v3cat = [dict(grup=g, n=sum(1 for x in n3.values() if x['group'] == g), **{k: sum(x['passed'] for x in d.values() if x['group'] == g) for k, d in v3.items()})
         for g in ('P', 'G', 'R', 'S')]
v3cat.append(dict(grup='TOPLAM', n=len(n3), **{k: sum(x['passed'] for x in d.values()) for k, d in v3.items()}))
v3diff = [dict(id=i, grup=n3[i]['group'], **{k: f"{int(d[i]['passed'])}/{d[i]['route']}" for k, d in v3.items()})
          for i in n3 if len({(d[i]['passed'], d[i]['route']) for d in v3.values()}) > 1]
summ = dict(kategori_67=cat, farkli_sorular_67=[{k: r[k] for k in r if k != 'soru'} for r in diff], v3_kategori=v3cat, v3_farkli=v3diff,
            tekrar_0_40_22=json.loads((R / 'e_eval67/eval_summary.json').read_text(encoding='utf8')).get('determinism'),
            ayni_metin_0_40_21_tur1=sum(r['0.40.21 tur1 ile ayni metin'] for r in rows),
            run_meta=json.loads((R / 'e_run_meta.json').read_text(encoding='utf8')))
(R / 'e_compare.json').write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding='utf8', newline='\n')
with open(R / 'e_soru_karsilastirma_67.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(json.dumps({k: v for k, v in summ.items() if k != 'run_meta'}, ensure_ascii=False, indent=0))
