"""Checks the official Linux runs and prints one row per agent and model.
Usage: python3 cloud/report.py [seeds, default 101,102,103,104,105] [challenge, default job-application]"""
import json, statistics, sys
from collections import defaultdict
from pathlib import Path
from summary import PRICES

HERE = Path(__file__).resolve().parent.parent
SEEDS = [int(s) for s in (sys.argv[1] if len(sys.argv) > 1 else '101,102,103,104,105').split(',')]
CHALLENGE = sys.argv[2] if len(sys.argv) > 2 else 'job-application'
rows, problems = defaultdict(list), []
for folder in sorted((HERE / 'results/local/cloud').iterdir()):
    files = list(folder.glob(f'*-{CHALLENGE}-*.json'))
    seed = folder.name.rsplit('-', 1)[-1]
    if not seed.isdigit() or int(seed) not in SEEDS or not (files or (folder / 'terminal.log').exists()): continue
    if not files: problems.append(f'{folder.name}: no result'); continue
    r = json.loads(files[0].read_text())
    calls = [json.loads(x) for x in (folder / 'calls.jsonl').read_text().splitlines()] if (folder / 'calls.jsonl').exists() else []
    p = PRICES[r['model']]
    tokens = sum(c.get(k) or 0 for c in calls for k in ('in', 'cache_read', 'cache_write')), sum(c.get('out') or 0 for c in calls)
    r['dollars'] = (tokens[0] * p[0] + tokens[1] * p[1]) / 1e6
    r['waited'] = sum(c.get('waited') or 0 for c in calls)
    r['folder'] = folder.name
    names = {c['answered_by'] for c in calls if c.get('answered_by')} - {r['model']}
    if names: problems.append(f'{folder.name}: answered by {names}')
    if not calls: problems.append(f'{folder.name}: never called its model')
    if any(c.get('status') == 403 for c in calls): problems.append(f'{folder.name}: asked for another model')
    if calls and calls[-1].get('status') != 200 and r['outcome'] != 'submitted':
        problems.append(f"{folder.name}: last call failed ({calls[-1].get('status')}) {(calls[-1].get('error') or '')[:120]}")
    if (folder / 'stuck.txt').exists(): problems.append(f'{folder.name}: machine had to be stopped')
    if r['waited'] > 30: problems.append(f"{folder.name}: waited {r['waited']:.0f}s for the model service")
    rows[r['agent'], r['model']].append(r)

print('| Agent | Model | Forms fully right | Right fields | Median time | Median cost |\n|---|---|---|---|---|---|')
for (agent, model), rs in sorted(rows.items(), key=lambda x: (-sum(r['passed'] for r in x[1]), statistics.median(r['seconds'] for r in x[1]))):
    rs.sort(key=lambda r: r['seed'])
    seeds = [r['seed'] for r in rs]
    if seeds != SEEDS: problems.append(f'{agent} {model}: has seeds {seeds}')
    print(f"| {agent} | {model.split('/')[-1]} | {sum(r['passed'] for r in rs)} of {len(rs)} | "
          f"{sum(sum(r['checks'].values()) for r in rs)}/{sum(len(r['checks']) for r in rs)} | {statistics.median(r['seconds'] for r in rs):.0f} s | "
          f"${statistics.median(r['dollars'] for r in rs):.2f} |")
print('\nEach run (seed: right fields, seconds, how it ended)')
for (agent, model), rs in sorted(rows.items()):
    print(f"  {agent} {model.split('/')[-1]}: " + '; '.join(f"{r['seed']}: {sum(r['checks'].values())}/{len(r['checks'])}, {r['seconds']:.0f}s, {r['outcome']}" for r in rs))
print(f"\nTotal ${sum(r['dollars'] for rs in rows.values() for r in rs):.2f}")
print('\nTo look at:' if problems else '\nNothing to look at', *problems, sep='\n  ')
