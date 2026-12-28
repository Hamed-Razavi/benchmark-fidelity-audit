"""python build.py <download folder> <output folder>: writes items.csv and outcomes.csv for bfaudit, following PLAN.md."""
import collections as C, csv, json, re, sys, zipfile
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq
D, O = Path(sys.argv[1]), Path(sys.argv[2]); O.mkdir(parents=True, exist_ok=True)
CAT = {'biology': 'college_biology high_school_biology', 'business': 'business_ethics management marketing', 'chemistry': 'college_chemistry high_school_chemistry',
 'computer science': 'college_computer_science computer_security high_school_computer_science machine_learning', 'economics': 'econometrics high_school_macroeconomics high_school_microeconomics', 'engineering': 'electrical_engineering',
 'math': 'abstract_algebra college_mathematics elementary_mathematics high_school_mathematics high_school_statistics', 'physics': 'astronomy college_physics conceptual_physics high_school_physics', 'psychology': 'high_school_psychology professional_psychology'}
CELL = {s: c for c, v in CAT.items() for s in v.split()}      # the other categories have no reference question that does not come from MMLU
norm = lambda s: re.sub(r'\W+', '', s.lower())
def arrow(f):
    try: return pa.ipc.open_stream(f).read_all().to_pylist()
    except pa.ArrowInvalid: return pa.ipc.open_file(f).read_all().to_pylist()
runs = json.loads((D/'runs.json').read_text()); log = C.Counter(); items = {}
for s, c in CELL.items():
    seen = C.Counter()
    for f in sorted((D/'redux'/s).glob('*.arrow')):
        for x in arrow(str(f)):
            k = norm(x['question']+''.join(x['choices'])); seen[k] += 1; log['audited questions in the nine categories'] += 1
            if seen[k] > 1: log['repeated question dropped'] += 1; continue
            items[s, k] = (f'{s}-{len(seen)}', c, x['error_type'], norm(x['question']))
key = {'wrong_groundtruth', 'no_correct_answer', 'multiple_correct_answers'}; val = {}
for m in runs:
    for s in CELL:
        for x in pq.read_table(D/'mmlu'/m/f'{s}.parquet', columns=None).to_pylist():
            k = (s, norm(re.sub(r'\n([A-D])\. ', r'\n', x['example'].rsplit('\nAnswer:', 1)[0])))
            if k in items: val.setdefault(items[k][0], {})[m] = x['metrics']['acc'] if 'metrics' in x else x['acc']
ref = {}; text = {v[3] for v in items.values()}
for x in pq.read_table(D/'pro.parquet').to_pylist():
    if x['src'].startswith('ori_mmlu') or x['category'] not in CAT: continue
    if norm(x['question']) in text: log['reference question also in the audited set, dropped'] += 1; continue
    ref[x['question_id']] = (x['category'], x['answer'])
rv = {}
for m in runs:
    z = zipfile.ZipFile(D/'pro'/f'{m}.zip'); n = [a for a in z.namelist() if a.endswith('.json') and 'MACOSX' not in a]
    for x in json.loads(z.read(n[0])):
        if x['question_id'] in ref: rv.setdefault(x['question_id'], {})[m] = float(x['pred'] == ref[x['question_id']][1]); log['reference answers not parsed (counted as wrong)'] += x['pred'] is None
full = lambda v: v is not None and len(v) == len(runs)
with open(O/'items.csv', 'w', newline='') as f, open(O/'outcomes.csv', 'w', newline='') as g:
    a, b = csv.writer(f), csv.writer(g); a.writerow(['item_id', 'set', 'cell', 'config', 'accept_redux', 'accept_redux_key']); b.writerow(['item_id', 'condition', 'value'])
    for (s, _), (i, c, e, _) in items.items():
        if not full(val.get(i)): log['audited question without answers of all models, dropped'] += 1; continue
        a.writerow([i, 'generated', c, s, int(e == 'ok'), int(e not in key)]); [b.writerow([i, m, v]) for m, v in val[i].items()]; log['audited questions used'] += 1; log['error type '+e] += 1
    for i, (c, _) in ref.items():
        if not full(rv.get(i)): log['reference question without answers of all models, dropped'] += 1; continue
        a.writerow([f'pro-{i}', 'mmlu_pro_new', c, '', '', '']); [b.writerow([f'pro-{i}', m, v]) for m, v in rv[i].items()]; log['reference questions used'] += 1
print(len(runs), 'models'); [print(f'{v:7d}  {k}') for k, v in log.items()]
