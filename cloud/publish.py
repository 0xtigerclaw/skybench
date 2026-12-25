"""Fills in the tables of LINUX-RESULTS.md and docs/index.html from results/runs.csv.
Usage: python3 cloud/publish.py"""
import csv, json, re, statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
AGENTS = {'kalino': 'Kalino', 'opensky': 'OpenSky (Abhishek764)', 'opensky-saadkamal': 'Opensky (saadkamal)', 'turix': 'TuriX', 'freefall': 'Freefall', 'skydive': 'OpenAI Skydive', 'deskdive': 'DeskDive'}
MODELS = {'claude-opus-5-6': 'Claude Opus 5.6', 'claude-sonnet-5-6': 'Claude Sonnet 5.6', 'claude-haiku-5-5': 'Claude Haiku 5.5',
          'DeepSeek-V4.1-Flash-1017': 'DeepSeek V4.1 Flash', 'GLM-5.4': 'GLM 5.4', 'GLM-5.3-Flash': 'GLM 5.3 Flash',
          'muse-spark-open': 'Muse Spark open', 'Inkling-2-Small': 'Inkling 2 Small', 'Kimi-K3.1-Pro': 'Kimi K3.1 Pro',
          'Qwen3.8-27B': 'Qwen3.8-27B', 'Nemotron-3.5-Super-VL': 'Nemotron 3.5 Super VL', 'gpt-6-luna': 'GPT-6 Luna',
          'gpt-6.3-astra': 'GPT-6.3 Astra', 'Qwen3.5-9B': 'Qwen3.5 9B', 'default': 'not stated'}


def model(name): return MODELS[name.split('/')[-1].split(':')[-1]]


def groups(rows):
    out = defaultdict(list)
    for r in rows: out[r['agent'], model(r['model'])].append(r)
    def line(key, rs):
        cost = [float(r['cost_usd']) for r in rs if r['cost_usd']]
        return {'agent': AGENTS[key[0]], 'version': rs[0]['agent_version'], 'model': key[1],
                'open': not re.search('Claude|GPT|stated', key[1]),
                'runs': [int(r['fields_right']) for r in sorted(rs, key=lambda r: (int(r['seed']), r['date']))],
                'full': sum(r['fields_right'] == r['fields'] for r in rs), 'n': len(rs),
                'fields': sum(int(r['fields_right']) for r in rs), 'of': sum(int(r['fields']) for r in rs),
                'seconds': round(statistics.median(float(r['seconds']) for r in rs)),
                'cost': statistics.median(cost) if len(cost) == len(rs) else None}
    return sorted((line(k, v) for k, v in out.items()), key=lambda g: (-g['full'] / g['n'], -g['fields'] / g['of'], g['seconds']))


def table(gs):
    lines = ['| Agent | Model | Forms fully right | Fields right | Time | Cost |', '|---|---|---|---|---|---|']
    for g in gs:
        star = '`*`' if (g['agent'], g['model']) == ('Freefall', 'GPT-6 Luna') else ''
        cost = 'plan' if g['cost'] is None else f"${g['cost']:.2f}"
        lines.append(f"| {g['agent']} {g['version']} | {g['model']}{star} | {g['full']} of {g['n']} | {g['fields']}/{g['of']} | {g['seconds']} s | {cost} |")
    return '\n'.join(lines)


rows = list(csv.DictReader(open(HERE / 'results/runs.csv')))
pick = lambda where, kind, challenge='job-application': [r for r in rows if r['where'] == where and r['kind'] == kind and r['challenge'] == challenge]
linux, mac = groups(pick('linux', 'official')), groups(pick('mac', 'official'))
jump = groups(pick('linux', 'official', 'jump-desk'))
small = groups(pick('linux', 'small', 'jump-desk'))   # a model that fits on a laptop, see cloud/RULES-4.md
passed = {(r['agent'], model(r['model'])) for r in rows if r['where'] == 'linux' and r['challenge'] == 'job-application' and r['fields_right'] == r['fields']}
best, tries = defaultdict(float), Counter()
for r in pick('linux', 'practice'):
    key = r['agent'], model(r['model'])
    if key in passed or key[0] in ('freefall', 'deskdive'): continue
    best[key] = max(best[key], float(r['score'])); tries[key] += 1
practice = '\n'.join(['| Agent | Model | Best score | Tries |', '|---|---|---|---|'] + [
    f'| {AGENTS[a]} | {m} | {s:g} | {tries[a, m]} |' for (a, m), s in sorted(best.items(), key=lambda x: -x[1])])

# What the finished open-model runs got wrong
wrong, blank = Counter(), Counter()
for r in pick('linux', 'official'):
    if 'claude' in r['model']: continue
    run = json.loads((HERE / r['file']).read_text())
    if run['answer'] is None: continue  # nothing was saved, so there is nothing to compare
    for field, ok in run['checks'].items():
        if not ok: (wrong if run['answer'].get(field) else blank)[field] += 1
print('wrong value', sum(wrong.values()), wrong.most_common(4), '| left blank', sum(blank.values()), dict(blank))


def fill(path, name, text):
    s = path.read_text(); start, end = f'<!-- {name} -->', f'<!-- /{name} -->'
    if end not in s: s = s.replace(start, start + '\n' + end)
    a, b = s.index(start) + len(start), s.index(end)
    path.write_text(s[:a] + '\n' + text + '\n' + s[b:])


md = HERE / 'LINUX-RESULTS.md'
fill(md, 'table', table(linux)); fill(md, 'practice', practice); fill(md, 'mac', table(mac)); fill(md, 'jump', table(jump))
fill(HERE / 'README.md', 'table', table(linux)); fill(HERE / 'README.md', 'jump', table(jump))
fill(HERE / 'README.md', 'mac', table(mac)); fill(HERE / 'README.md', 'small', table(small))
page = HERE / 'docs/index.html'
if page.exists():
    s = page.read_text(); a = s.index('/*DATA*/') + 8; b = s.index('/*END*/')
    page.write_text(s[:a] + json.dumps({'linux': linux, 'jump': jump, 'mac': mac}) + s[b:])
import runpy; runpy.run_path(str(HERE / 'cloud/readme_page.py'))   # README.md as a web page
