"""Downloads the public files (about 2,000 small files) into the folder given as argument. Nothing downloaded is redistributed here."""
import io, json, sys, time, urllib.parse, urllib.request
import pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
D = Path(sys.argv[1]); HF = 'https://huggingface.co'; GH = 'https://raw.githubusercontent.com/TIGER-AI-Lab/MMLU-Pro/main/eval_results/model_outputs_%s_5shots.zip'
MODELS = {'meta-llama__Llama-2-7b-hf': 'Llama-2-7b-hf', 'meta-llama__Llama-2-13b-hf': 'Llama-2-13b-hf', 'meta-llama__Llama-2-70b-hf': 'Llama-2-70b-hf', 'mistralai__Mistral-7B-v0.1': 'Mistral-7B-v0.1', 'mistralai__Mixtral-8x7B-v0.1': 'Mixtral-8x7B-v0.1', '01-ai__Yi-6B': 'Yi-6B', '01-ai__Yi-34B': 'Yi-34B', 'google__gemma-7b': 'gemma-7b', 'meta-llama__Meta-Llama-3-8B': 'Meta-Llama-3-8B', 'meta-llama__Meta-Llama-3-70B': 'Meta-Llama-3-70B', 'mistralai__Mistral-7B-Instruct-v0.1': 'Mistral-7B-Instruct-v0.1', 'mistralai__Mistral-7B-Instruct-v0.2': 'Mistral-7B-Instruct-v0.2', 'mistralai__Mixtral-8x7B-Instruct-v0.1': 'Mixtral-8x7B-Instruct-v0.1', 'meta-llama__Meta-Llama-3-8B-Instruct': 'Meta-Llama-3-8B-Instruct', 'meta-llama__Meta-Llama-3-70B-Instruct': 'Meta-Llama-3-70B-Instruct', 'microsoft__Phi-3-mini-4k-instruct': 'Phi-3-mini-4k-instruct', 'Qwen__Qwen1.5-7B-Chat': 'Qwen1.5-7B-Chat', 'Qwen__Qwen1.5-14B-Chat': 'Qwen1.5-14B-Chat', 'Qwen__Qwen1.5-72B-Chat': 'Qwen1.5-72B-Chat', 'Qwen__Qwen1.5-110B': 'Qwen1.5-110B'}
def get(url, path):
    path = D/path; path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size: return
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'python-urllib'}), timeout=60) as r: b = r.read()
            path.write_bytes(b); return
        except Exception as e: err = e; time.sleep(2*(k+1))
    print('FAILED', url, err)
def listing(repo): return [x['rfilename'] for x in json.load(urllib.request.urlopen(f'{HF}/api/datasets/{repo}', timeout=60))['siblings']]
jobs = [(f'{HF}/datasets/TIGER-Lab/MMLU-Pro/resolve/main/data/test-00000-of-00001.parquet', 'pro.parquet')]
jobs += [(f'{HF}/datasets/edinburgh-dawg/mmlu-redux-2.0/resolve/main/{f}', 'redux/'+f) for f in listing('edinburgh-dawg/mmlu-redux-2.0') if f.endswith('.arrow')]
runs = {}
for a, b in MODELS.items():
    jobs.append((GH % b, f'pro/{b}.zip')); L = [f for f in listing('open-llm-leaderboard-old/details_'+a) if 'hendrycksTest-' in f and '|5_' in f and f.endswith('.parquet')]
    by = {}
    for f in L: by.setdefault(f.split('/')[0], {})[f.split('hendrycksTest-')[1].split('|')[0]] = f
    full = sorted(k for k, v in by.items() if len(v) == 57)
    if not full: print('no complete run:', a); continue
    while full:      # a run is complete if it answered all 135 anatomy questions; the archive also holds trial runs with 10 questions per subject
        u = f'{HF}/datasets/open-llm-leaderboard-old/details_{a}/resolve/main/'+urllib.parse.quote(by[full[-1]]['anatomy'])
        if pq.read_table(io.BytesIO(urllib.request.urlopen(u, timeout=60).read()), columns=['example']).num_rows == 135: break
        print('incomplete run skipped:', a, full.pop())
    if not full: print('no complete run:', a); continue
    runs[b] = full[-1]; jobs += [(f'{HF}/datasets/open-llm-leaderboard-old/details_{a}/resolve/main/{urllib.parse.quote(f)}', f'mmlu/{b}/{s}.parquet') for s, f in by[full[-1]].items()]
D.mkdir(parents=True, exist_ok=True); (D/'runs.json').write_text(json.dumps(runs, indent=1)); print(len(jobs), 'files')
with ThreadPoolExecutor(12) as ex: list(ex.map(lambda j: get(*j), jobs))
