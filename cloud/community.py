"""Turn a merged PR's complete, regraded batches into stable share destinations."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import skybench

TASKS = {'job-application': 'Job application', 'jump-desk': 'Parachute booking',
         'planted-line': 'The Planted Line'}
FILE = re.compile(r'results/community/[a-zA-Z0-9.+_-]+\.json')


def batches(root, number, files, agents, models):
    if type(number) is not int or number <= 0 or not files or len(set(files)) != len(files):
        raise ValueError('Invalid submission manifest')
    groups = defaultdict(list)
    for path in sorted(files):
        if not FILE.fullmatch(path) or (root / path).resolve().parent != root / 'results/community' or (root / path).is_symlink():
            raise ValueError('Invalid community result path')
        r = json.loads((root / path).read_text())
        if r['challenge'] not in TASKS or skybench.problems(r):
            raise ValueError(f'Unsupported or invalid result in {path}')
        m = r['machine']
        os = m.get('os')
        if not isinstance(os, str) or not os.strip():
            raise ValueError('Missing operating system')
        key = (r['agent'], r['challenge'], r['agent_version'], r['model'], r['runs_where'],
               r['billing'], os, m.get('os_version'), m.get('chip') or m.get('arch'), m.get('ram_gb'))
        groups[key].append((path, r))
    for i, (key, pairs) in enumerate(groups.items(), 1):
        agent, challenge, version, model, where, billing, os, _, chip, _ = key
        counts = Counter(r['seed'] for _, r in pairs)
        if set(counts) != {2, 4, 5} or len(set(counts.values())) != 1:
            raise ValueError(f'PR #{number} needs complete sets of seeds 2, 4 and 5 for each setup')
        pairs.sort(key=lambda item: item[1]['seed'])
        records = [r for _, r in pairs]
        costs = [(r.get('cost') or {}).get('usd') for r in records]
        fields = [sum(bool(v) for v in r['checks'].values()) for r in records]
        median = statistics.median(r['seconds'] for r in records)
        slug = f'pr-{number}-{agent}-{i}'
        yield dict(key=agent, agent=agents.get(agent, agent), model=models.get(model, model),
                   version=version, versioned=True, platform=os, chip=str(chip or 'Hardware unreported'),
                   task=TASKS[challenge], challenge=challenge, pr=number, share=slug, anchor=slug,
                   where=where, billing=billing, n=len(pairs), full=sum(r['passed'] for r in records),
                   runs=fields, fields=sum(fields), of=sum(len(r['checks']) for r in records),
                   seconds=round(median), median=median, total=None if None in costs else sum(costs),
                   attempts=[dict(file=path, seed=r['seed'], outcome=r['outcome'], seconds=r['seconds'],
                                  cost_usd='' if cost is None else cost)
                             for (path, r), cost in zip(pairs, costs)])


def describe_personal_agent(row):
    """Describe the two author-reported setups without changing the submitted runs."""
    retest = row['version'] == '17b75fa'
    stage = 'M2 retest' if retest else 'M1 original'
    if row['challenge'] == 'jump-desk':
        entry = 'Direct dropdown selection'
    elif retest:
        entry = 'Direct date and dropdown entry'
    else:
        entry = 'Typed dates'
    row.update(
        agent='Personal Agent OS', model='Opus 5.5 + 5.6 · Jev 1.16',
        context=f'{stage} · DOM access · {entry}',
        billing_label='Plan + API',
        card_agent='Personal Agent OS', card_model='Opus 5.5 + 5.6 · Jev',
        card_note=f'{stage} · DOM access · {entry}. The retest changed both hardware and code.',
        conditions=(
            'The author used headless Chrome on a 16 GB Mac. The agent reads the DOM and screenshots. '
            'The M1 build typed dates. The M2 build sets dates and dropdowns directly where present. '
            'Timing includes startup. '
            'Claude Opus 5.5 planned and Opus 5.6 wrote the actions on a subscription. Jev 1.16 checked '
            'presses through an API. Total cost was unreported. '
            'After observing the original M1 runs, the author changed date entry and repeated the same '
            'seeds on an M2. Both the hardware and the code changed, so we cannot isolate the effect of the fix.'
        ),
    )


def accepted(agents, models):
    results = []
    for file in sorted((ROOT / 'cloud/accepted').glob('*.json')):
        for row in batches(ROOT, int(file.stem), json.loads(file.read_text()), agents, models):
            # These disclosures describe the submitted builds only.
            if row['pr'] == 13 and row['key'] == 'personal-agent-os':
                describe_personal_agent(row)
            if row['pr'] == 14 and row['key'] == 'abbas-hands':
                row.update(agent='Abba’s Hands', card_agent='Abba’s Hands')
            if row['pr'] == 4 and row['key'] == 'zerodive':
                row.update(agent='ZeroDive', model='DeepSeek V4.1 Flash 1214',
                           context='Retest on the same CVs' if '+' in row['version'] else 'Original attempt')
            if row['pr'] == 9 and row['key'] == 'syelo':
                row.update(agent='Syelo', model='DeepSeek V4.1 Flash Ultrafast + Haiku 5.5',
                           context='Private build · partial cost')
            if row['pr'] == 11 and row['key'] == 'deskmage':
                ram = '51 GB' if row['version'] == '0.3.3' else '13 GB'
                row.update(agent='Deskmage', model='Gemma 4 E2B + Deskmage',
                           chip=f'Colab · Tesla T4 · {ram} RAM', context=f'T4 preloaded · {ram} RAM')
            # Only the three submitted runs in PR 5 use this documented input method.
            if row['pr'] == 5 and row['key'] == 'fastdesk':
                row.update(agent='FastDesk', model='Kimi K3.2 Flash', input_method='Direct DOM form filling')
            # PR 8 documents controller and input mode separately from the raw run files.
            if row['pr'] == 8 and row['key'] == 'magic-cursor-apprentice':
                mode = {
                    ('2.3.2-dev.40d3dff', 'Claude Sonnet 5.6'): 'Hermes · Auto',
                    ('2.3.2-dev.40d3dff-toolsearch', 'Claude Sonnet 5.6'): 'Claude Code · Auto',
                    ('2.3.2-dev.40d3dff', 'Claude Haiku 5.5'): 'Claude Code · Take over',
                }[row['version'], row['model']]
                row.update(agent='Magic Cursor Apprentice', controller=mode)
                for attempt in row['attempts']:
                    if attempt['cost_usd'] == '':
                        attempt['estimated_cost_usd'] = skybench.estimated_cost(attempt['file'], None)
                row['estimated_cost_per_success_usd'] = skybench.estimate_per_success(row['attempts'], row['full'])
            results.append(row)
    return results
