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
REPOS = {'kalino': 'anycua/kalino', 'opensky': 'Abhishek764/opensky', 'opensky-saadkamal': 'saadkamal/opensky', 'turix': 'TurixAI/TuriX-CUA', 'freefall': 'walidboulanouar/freefall',
         'deskdive': 'lymvista/DeskDive', 'skyfall': 'PycKamil/skyfall', 'skydive': 'OpenAI'}
OFFICIAL = {('linux', 'job-application'): range(101, 106), ('mac', 'job-application'): (2, 4, 5),
            ('linux', 'jump-desk'): range(201, 206), ('linux', 'planted-line'): (301,)}
# Tried on the Jump Desk while its time limit was 180 seconds. It is 600 now, so these no longer pass the check.
OLD = {'skydive-jump-desk-1-20261222-232451', 'freefall-jump-desk-1-20261223-005053'}
# Mac runs that were stopped or spoiled by us. The reasons are in BATTLE-001.md.
L4 = {'kalino-jump-desk-202-20261225-221509', 'kalino-jump-desk-204-20261225-221615', 'kalino-jump-desk-203-20261225-221705'}
VOID = {'freefall-job-application-1-20261223-014402', 'freefall-job-application-2-20261224-215008',
        'freefall-job-application-2-20261224-220523', 'freefall-job-application-2-20261224-230452',
        'freefall-job-application-2-20261224-230941', 'freefall-job-application-4-20261224-230513',
        'freefall-job-application-1-20261224-230356', 'turix-job-application-1-20261224-233721',
        'turix-job-application-2-20261224-234215', 'turix-job-application-2-20261224-234500',
        'turix-job-application-4-20261225-000143', 'turix-job-application-4-20261225-002737',
        'turix-job-application-4-20261225-003204',
        # Two small-model tries on Linux where our setup did not use the graphics card.
        'kalino-jump-desk-1-20261225-213944', 'kalino-jump-desk-1-20261225-213948',
        # Skyfall with its log on, to see why it stopped. We also gave it a one-step request in the same run.
        'skyfall-jump-desk-1-20261225-135737'}


def runs():
    for path in sorted(LOCAL.glob('*.json')):
        yield 'mac', path, None
    for path in sorted((LOCAL / 'cloud').glob('*/*-*-[0-9]*.json')):
        yield 'linux', path, path.parent / 'calls.jsonl'


def main():
    for place in ('linux', 'mac'):
        shutil.rmtree(OUT / place, ignore_errors=True)
    rows = []
    for place, path, calls in runs():
        r = json.loads(path.read_text())
        if r['agent'] == 'hands': continue  # a script of ours that tests the machine, not an agent
        bad = skybench.problems(r)
        # The first Jump Desk practice ran before a full stop at the end of the note was forgiven. The page was the same.
        old = path.stem in OLD or (r['challenge'] == 'jump-desk' and r['seed'] == 1 and 'run on a different version of the challenge' in bad)
        if bad and not old: sys.exit(f'{path.name}: {bad}')
        kind = 'official' if r['seed'] in OFFICIAL.get((place, r['challenge']), ()) else 'practice'
        if r['model'] == 'Qwen/Qwen3.5-9B' and kind == 'official': kind = 'small'   # its own table, see cloud/RULES-4.md
        if path.stem in L4: kind = 'old'   # run again on an A10, see cloud/RULES-4.md
        if path.stem in VOID: kind = 'void'
        if old: kind = 'old'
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
