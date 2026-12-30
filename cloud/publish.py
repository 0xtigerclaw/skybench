"""Build study tables from runs.csv and add reviewed community records to the site.
Usage: python3 cloud/publish.py"""
import csv, hashlib, html, json, re, runpy, statistics, subprocess
from collections import Counter, defaultdict
from pathlib import Path
import sys, tempfile
from community import accepted
from shares import automatic, card

HERE = Path(__file__).resolve().parent.parent
AGENTS = {'kalino': 'Kalino', 'opensky': 'OpenSky (Abhishek764)', 'opensky-saadkamal': 'Opensky (saadkamal)', 'turix': 'TuriX', 'freefall': 'Freefall', 'skydive': 'OpenAI Skydive', 'deskdive': 'DeskDive', 'moonwalk': 'Moonwalk', 'openskydive': 'openSkydive', 'fasty': 'Fasty'}
MODELS = {'claude-opus-5-6': 'Claude Opus 5.6', 'claude-sonnet-5-6': 'Claude Sonnet 5.6', 'claude-haiku-5-5': 'Claude Haiku 5.5',
          'DeepSeek-V4.1-Flash-1017': 'DeepSeek V4.1 Flash', 'GLM-5.4': 'GLM 5.4', 'GLM-5.3-Flash': 'GLM 5.3 Flash',
          'muse-spark-open': 'Muse Spark open', 'Inkling-2-Small': 'Inkling 2 Small', 'Kimi-K3.1-Pro': 'Kimi K3.1 Pro',
          'Qwen3.8-27B': 'Qwen3.8-27B', 'Nemotron-3.5-Super-VL': 'Nemotron 3.5 Super VL', 'gpt-6-luna': 'GPT-6 Luna',
          'gpt-6.3-astra': 'GPT-6.3 Astra', 'gpt-6.2-sol': 'GPT-6.2 Sol', 'Qwen3.5-9B': 'Qwen3.5 9B',
          'qwen4-35b-a3b-nvfp4': 'Qwen4 35B NVFP4', 'qwen4-35b-a3b': 'Qwen4 35B', 'gpt-6.1-terra': 'GPT-6.1 Terra', 'default': 'not stated'}


def model(name): return MODELS[name.split('/')[-1].split(':')[-1]]


def groups(rows):
    out = defaultdict(list)
    for r in rows: out[r['agent'], model(r['model']), r['agent_version']].append(r)
    def line(key, rs):
        cost = [float(r['cost_usd']) for r in rs if r['cost_usd']]
        return {'agent': AGENTS[key[0]], 'version': rs[0]['agent_version'], 'model': key[1],
                'open': not re.search('Claude|GPT|stated', key[1]),
                'runs': [int(r['fields_right']) for r in sorted(rs, key=lambda r: (int(r['seed']), r['date']))],
                'full': sum(r['fields_right'] == r['fields'] for r in rs), 'n': len(rs),
                'fields': sum(int(r['fields_right']) for r in rs), 'of': sum(int(r['fields']) for r in rs),
                'seconds': round(statistics.median(float(r['seconds']) for r in rs)),
                'total': sum(cost) if len(cost) == len(rs) else None,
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
small = groups(pick('linux', 'small', 'jump-desk'))   # a small model on the test machine itself, see cloud/RULES-4.md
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


# How well each pair did each kind of thing on the CV task. Only saved forms can be judged
COPY = ['first_name', 'last_name', 'email', 'phone', 'city', 'job_title', 'employer', 'job_start_year']
END = ['skills', 'relocate', 'start_date']


def page_text(challenge, seed):
    space = runpy.run_path(str(HERE / f'challenges/{challenge}/rules.py'))
    return json.dumps(space['make'](seed)[0]).lower()


def made_up(run):
    """True if a typed answer is wrong and its text is nowhere on the pages the agent could read."""
    text = page_text(run['challenge'], run['seed'])
    typed = [k for k in run['checks'] if k not in ('skills', 'relocate', 'start_date', 'degree', 'jump', 'years_full_time', 'job_start_year', 'people')]
    return any(not run['checks'][k] and run['answer'].get(k) and str(run['answer'][k]).lower() not in text for k in typed)


def skill_rows():
    pairs = defaultdict(list)
    for r in pick('linux', 'official'):
        pairs[r['agent'], model(r['model'])].append(json.loads((HERE / r['file']).read_text()))
    lines = []
    for (agent, name), runs in pairs.items():
        saved = [r for r in runs if r['answer'] is not None]
        def right(fields):
            marks = [r['checks'][f] for r in saved for f in fields if f in r['checks']]
            return [sum(marks), len(marks)]
        full = sum(all(r['checks'].values()) for r in saved)
        lines.append((-full, -len(saved), AGENTS[agent], {'agent': AGENTS[agent], 'model': name, 'made_up': sum(map(made_up, saved)), 'skills': [
            [len(saved), len(runs)], right(COPY), right(END), right(['degree', 'school']), right(['years_full_time']), right(['referral_code'])]}))
    return [row for *_, row in sorted(lines, key=lambda x: x[:3])]


def skills():
    lines = [f"| {r['agent']} | {r['model']} | " + ' | '.join(f'{a}/{b}' for a, b in r['skills']) + f" | {r['made_up']} |" for r in skill_rows()]
    return '\n'.join(['| Agent | Model | Forms saved | Carry facts over | Reach the end of the CV | Pick the higher degree | Work out the years | Leave the missing answer blank | Forms with text that is not on the page |',
                      '|---|---|---|---|---|---|---|---|---|'] + lines)


def per_correct():
    """What the model cost on the CV task, failed runs included, for each form it got fully right."""
    out = [{'agent': g['agent'], 'model': g['model'], 'open': g['open'], 'full': g['full'], 'n': g['n'], 'total': g['total'], 'each': g['total'] / g['full'] if g['full'] else None}
           for g in linux]
    return sorted(out, key=lambda g: g['each'] or 1e9)


def value():
    return '\n'.join(['| Agent | Model | Forms fully right | Cost of all runs | Cost per correct form |', '|---|---|---|---|---|'] + [
        f"| {g['agent']} | {g['model']} | {g['full']} of {g['n']} | ${g['total']:.2f} | {'none right' if g['each'] is None else '$%.2f' % g['each']} |" for g in per_correct()])


def fill(path, name, text):
    s = path.read_text(); start, end = f'<!-- {name} -->', f'<!-- /{name} -->'
    if end not in s: s = s.replace(start, start + '\n' + end)
    a, b = s.index(start) + len(start), s.index(end)
    path.write_text(s[:a] + '\n' + text + '\n' + s[b:])


md = HERE / 'LINUX-RESULTS.md'
fill(md, 'table', table(linux)); fill(md, 'practice', practice); fill(md, 'mac', table(mac)); fill(md, 'jump', table(jump)); fill(md, 'small', table(small)); fill(md, 'value', value())
fill(HERE / 'README.md', 'table', table(linux)); fill(HERE / 'README.md', 'jump', table(jump))
fill(HERE / 'README.md', 'mac', table(mac)); fill(HERE / 'README.md', 'small', table(small)); fill(HERE / 'README.md', 'skills', skills())
fill(HERE / 'README.md', 'value', value())
# Each leaderboard row points back to the individual, already public run records.
def board(grouped, records):
    def details(g):
        runs = sorted((r for r in records if AGENTS[r['agent']] == g['agent'] and model(r['model']) == g['model']
                       and r['agent_version'] == g['version']),
                      key=lambda r: (int(r['seed']), r['date']))
        return dict(g, key=runs[0]['agent'], attempts=[
            {k: r[k] for k in ('seed', 'outcome', 'seconds', 'cost_usd', 'file')} for r in runs])
    return [details(g) for g in grouped]


def community_mac():
    # Preserve the original five hand-reviewed setups and their published URLs.
    batches = [
        ('moonwalk', '20261227', ('140027', '140123', '140233')),  # PR #2, Sol
        ('moonwalk', '20261227', ('140330', '140438', '140541')),  # PR #2, Sonnet
        ('openskydive', '20261227', ('114919', '114953', '115030')),  # PR #3, Qwen4
        ('fasty', '20261229', ('005711', '005939', '010213')),  # PR #6, 1.0.3
        ('fasty', '20261229', ('031751', '031853', '031939')),  # PR #6, 1.0.4
    ]
    records = []
    for agent, date, times in batches:
        for seed, time in zip((2, 4, 5), times):
            path = f'results/community/{agent}-job-application-{seed}-{date}-{time}.json'
            run = json.loads((HERE / path).read_text())
            if (run['agent'], run['seed'], run['machine']['os']) != (agent, seed, 'macOS'):
                raise ValueError(f'Unexpected community record: {path}')
            records.append(dict(run, file=path, fields_right=sum(run['checks'].values()),
                                fields=len(run['checks']), cost_usd=(run['cost'] or {}).get('usd', '')))
    setups = board(groups(records), records)
    counts = Counter((g['key'], g['model']) for g in setups)
    for g in setups:
        if counts[g['key'], g['model']] > 1:
            g['versioned'] = True
    return setups


boards = dict(linux=board(linux, pick('linux', 'official')),
              mac=board(mac, pick('mac', 'official')),
              communityMac=community_mac(),
              jump=board(jump, pick('linux', 'official', 'jump-desk')),
              small=board(small, pick('linux', 'small', 'jump-desk')),
              skills=skill_rows())
if submissions := accepted(AGENTS, MODELS):
    boards['community'] = submissions
if sys.argv[1:2] == ['--render']:
    number = int(sys.argv[2])
    with tempfile.TemporaryDirectory() as tmp:
        cards = []
        for g in boards.get('community', []):
            if g['pr'] == number:
                source = Path(tmp) / (g['share'] + '.html')
                source.write_text(card(boards, automatic(g), g))
                cards.append(str(source))
        if not cards:
            raise ValueError('No complete submission to render')
        subprocess.run(['node', 'cloud/render.cjs', *cards], cwd=HERE, check=True)
(HERE / 'docs/data.js').write_text('const boards = ' + json.dumps(boards, indent=2) + ';\n')
# Pre-render the initial view with the same renderer as the browser.
docs = HERE / 'docs'
index = docs / 'index.html'
rendered = json.loads(subprocess.check_output(
    ['node', str(docs / 'board.js')], input=json.dumps(boards), text=True))
for name in ('summary', 'limit', 'scores', 'compare', 'skills'):
    fill(index, name, rendered[name])
page = re.sub(r'id="evidence" class="textlink" href="[^"]*"',
              f'id="evidence" class="textlink" href="{html.escape(rendered["evidence"])}"',
              index.read_text())
# A changed asset gets a fresh URL even if a previous release is still cached.
for asset in ('board.js', 'data.js', 'site.css', 'comparison.css', 'analytics.js', 'analytics.css', 'sponsor.js', 'sponsor.css'):
    version = hashlib.sha256((docs / asset).read_bytes()).hexdigest()[:12]
    page = re.sub(re.escape(asset) + r'(?:\?v=\w+)?(?=")', f'{asset}?v={version}', page)
if 'community' in boards:
    page = re.sub(r'<span id="dates">[^<]*</span>', '<span id="dates">Study · Dec 2026</span>', page)
index.write_text(page)
runpy.run_path(str(HERE / 'cloud/readme_page.py'), init_globals={'run_log': rendered['runs'], 'boards': boards})
