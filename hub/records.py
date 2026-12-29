"""Read standard community contributions, including agents absent from the site."""
import hashlib
import json
import re
from collections import defaultdict, Counter


def batches(source, boards, checker):
    # Use the site's display names when available, never its hand-picked list as a filter.
    labels = {a['file']: g for g in boards['communityMac'] for a in g['attempts']}
    groups = defaultdict(list)
    for cohort in ('community', 'reproduced'):
        for path in sorted((source / 'results' / cohort).glob('*.json')):
            if path.is_symlink() or not re.fullmatch(r'[\w.+-]+\.json', path.name):
                raise ValueError(f'Unexpected result path: {path}')
            record = json.loads(path.read_bytes())
            if record['challenge'] != 'job-application':
                continue
            if errors := checker.problems(record):
                raise ValueError(f'{path}: {errors}')
            m = record['machine']
            platform = m['os']
            if not isinstance(platform, str) or not platform.strip():
                raise ValueError(f'Missing operating system in {path}')
            key = (cohort, record['agent'], record['agent_version'], record['model'],
                   record['runs_where'], record['billing'], platform, m.get('os_version', ''),
                   m.get('chip') or m.get('arch'), m.get('ram_gb'))
            groups[key].append((path.relative_to(source).as_posix(), record))

    used = set()
    for key, items in groups.items():
        cohort, agent, version, model, _, _, platform, *_ = key
        counts = Counter(r['seed'] for _, r in items)
        if set(counts) != {2, 4, 5} or len(set(counts.values())) != 1:
            raise ValueError(f'{agent} needs complete sets of seeds 2, 4 and 5')
        items.sort(key=lambda pair: (pair[1]['seed'], pair[0]))
        label = next((labels[path] for path, _ in items if path in labels), None)
        # Preserve original IDs. New batches get stable IDs even on repeated hardware tests.
        if label and not label.get('versioned'):
            uid = re.sub('[^a-z0-9]+', '-', f"communitymac-{agent}-{label['model']}".lower())
        else:
            digest = hashlib.sha256(json.dumps(key).encode()).hexdigest()[:16]
            uid = f'{cohort}-{agent}-{digest}'
        if uid in used:
            raise ValueError(f'Duplicate setup ID: {uid}')
        used.add(uid)
        yield dict(setup_id=uid, agent=label['agent'] if label else agent,
                   agent_version=version, model=label['model'] if label else model,
                   platform=platform, cohort=cohort), items
