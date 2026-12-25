"""Copies every finished run into the public results folders and lists them all in results/runs.csv.
Conversations, pictures and logs stay in results/local, which is never published.
Usage: python3 cloud/export.py"""
import csv, json, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import skybench
from summary import PRICES

LOCAL, OUT = HERE / 'results/local', HERE / 'results'
REPOS = {'kalino': 'anycua/kalino', 'opensky': 'Abhishek764/opensky', 'turix': 'TurixAI/TuriX-CUA', 'freefall': 'walidboulanouar/freefall',
         'deskdive': 'lymvista/DeskDive', 'skydive': 'OpenAI'}
OFFICIAL = {'linux': range(101, 106), 'mac': (2, 4, 5)}
# Mac runs that were stopped or spoiled by us. The reasons are in BATTLE-001.md.
VOID = {'freefall-job-application-1-20261223-014402', 'freefall-job-application-2-20261224-215008',
        'freefall-job-application-2-20261224-220523', 'freefall-job-application-2-20261224-230452',
        'freefall-job-application-2-20261224-230941', 'freefall-job-application-4-20261224-230513',
        'freefall-job-application-1-20261224-230356', 'turix-job-application-1-20261224-233721',
        'turix-job-application-2-20261224-234215', 'turix-job-application-2-20261224-234500',
        'turix-job-application-4-20261225-000143', 'turix-job-application-4-20261225-002737',
        'turix-job-application-4-20261225-003204', 'freefall-jump-desk-1-20261223-005053'}
UNFINISHED = {('kalino', 'meta-models/muse-spark-open'), ('turix', 'thinkingmachines/Inkling-2-Small')}


def runs():
    for path in sorted(LOCAL.glob('*.json')):
        yield 'mac', path, None
    for path in sorted((LOCAL / 'cloud').glob('*/*-*-[0-9]*.json')):
        yield 'linux', path, path.parent / 'calls.jsonl'


def main():
    for place in OFFICIAL:
        shutil.rmtree(OUT / place, ignore_errors=True)
    rows = []
    for place, path, calls in runs():
        r = json.loads(path.read_text())
        if r['agent'] == 'hands': continue  # a script of ours that tests the machine, not an agent
        bad = skybench.problems(r)
        if bad: sys.exit(f'{path.name}: {bad}')
        kind = 'official' if r['seed'] in OFFICIAL[place] and r['challenge'] == 'job-application' else 'practice'
        if path.stem in VOID: kind = 'void'
        elif kind == 'official' and place == 'linux' and (r['agent'], r['model']) in UNFINISHED: kind = 'unfinished pair'
        log = [json.loads(x) for x in calls.read_text().splitlines()] if calls and calls.exists() else []
        cost = (r.get('cost') or {}).get('usd')
        if log:
            p = PRICES[r['model']]
            cost = sum(sum(c.get(k) or 0 for k in ('in', 'cache_read', 'cache_write')) * p[0]
                       + (c.get('out') or 0) * p[1] for c in log) / 1e6
        folder = OUT / place / kind.split()[0]
        folder.mkdir(parents=True, exist_ok=True)
        # Two runs can end in the same second, so the model is part of the name.
        name = f"{r['agent']}-{r['model'].split('/')[-1].split(':')[-1]}-{r['seed']}-{r['date'].replace(':', '').replace('-', '')}.json"
        if (folder / name).exists(): sys.exit(f'{name} is there twice')
        (folder / name).write_text(json.dumps(r) + '\n')
        rows.append([place, kind, r['challenge'], r['agent'], r['agent_version'], r['model'], r['seed'], r['outcome'],
                     sum(r['checks'].values()), len(r['checks']), r['score'], r['seconds'],
                     '' if cost is None else round(cost, 4), len(log) or '', round(sum(c.get('waited') or 0 for c in log), 1) if log else '',
                     r['date'], REPOS[r['agent']], f'results/{place}/{kind.split()[0]}/{name}'])
    head = ['where', 'kind', 'challenge', 'agent', 'agent_version', 'model', 'seed', 'outcome', 'fields_right', 'fields',
            'score', 'seconds', 'cost_usd', 'model_calls', 'seconds_waiting_for_service', 'date', 'project', 'file']
    with open(OUT / 'runs.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(head); w.writerows(sorted(rows, key=lambda x: (x[0], x[1], x[3], x[5], x[6], x[15])))
    print(len(rows), 'runs')


main()
