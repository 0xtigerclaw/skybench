"""Release only new, accepted community results. Run as python -m cloud.release."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from cloud import skyindex
from cloud.community import FILE, batches
from cloud.shares import SITE, PAGES

REPO = '0xtigerclaw/skybench'
DOCS = Path('docs')
HISTORICAL = {spec['pr']: key for key, spec in PAGES.items()}


def api(path, payload=None, paginate=False):
    args = ['gh','api',f'repos/{REPO}/{path}']
    if paginate:
        args += ['--paginate','--slurp']
    if payload is not None:
        args += ['--method','POST','--input','-']
    raw = subprocess.check_output(args, text=True, input=json.dumps(payload) if payload is not None else None)
    result = json.loads(raw)
    return [item for page in result for item in page] if paginate else result


def identify(sha):
    candidates = api(f'commits/{sha}/pulls?per_page=100', paginate=True)
    matches = [p for p in candidates if p['merged_at'] and p['merge_commit_sha']==sha
               and p['base']['ref']=='main' and p['base']['repo']['full_name']==REPO]
    if not matches:
        return None
    pr, = matches
    return pr['number']


def added(number):
    pr = api(f'pulls/{number}')
    if not pr['merged_at'] or pr['base']['ref']!='main' or pr['base']['repo']['full_name']!=REPO:
        raise ValueError('Only merged main PRs are eligible')
    files = api(f'pulls/{number}/files?per_page=100', paginate=True)
    if len(files)!=pr['changed_files']:
        raise ValueError('Incomplete PR file list')
    selected = []
    for change in files:
        name = change['filename']
        if change['status']!='added' or not name.startswith('results/community/') or not name.endswith('.json'):
            continue
        if not FILE.fullmatch(name) or Path(name).is_symlink():
            raise ValueError('Invalid result path')
        blob = subprocess.check_output(['git','rev-parse',f'HEAD:{name}'],text=True).strip()
        if blob != change['sha']:
            raise ValueError('Merged result differs from the reviewed PR')
        selected.append(name)
    return sorted(selected)


def manifest(number):
    return Path(f'cloud/accepted/{number}.json')


def prepare(number, dry):
    if not number or (number in HISTORICAL and not dry):
        return
    if dry:
        wait_live([HISTORICAL[number]])
    files = added(number)
    if not files:
        return
    path = manifest(number)
    new = not path.exists()
    if not new and json.loads(path.read_text()) != files:
        raise ValueError('Submitted file list changed')
    path.parent.mkdir(exist_ok=True)
    if new:
        path.write_text(json.dumps(files, indent=2)+'\n')
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print(f'pr={number}', file=output)
        print(f'render={int(new)}', file=output)


def published(number):
    boards = json.loads((DOCS/'data.js').read_text().split(' = ',1)[1].rstrip(';\n'))
    rows = [g for g in boards['community'] if g['pr']==number]
    if not rows or sorted(a['file'] for g in rows for a in g['attempts']) != json.loads(manifest(number).read_text()):
        raise ValueError('Not all submitted records appear on the board')
    return rows


def assets(slugs):
    return [slug+suffix for slug in slugs for suffix in ('.html','.png','-badge.svg')]


def commit(number, rows):
    names = assets(g['share'] for g in rows)
    paths = [str(manifest(number))]+['docs/'+p for p in ['index.html','runs.html','data.js',*names]]
    subprocess.run(['git','add','--',*paths], check=True)
    if subprocess.run(['git','diff','--cached','--quiet'],check=False).returncode:
        subprocess.run(['git','-c','user.name=github-actions[bot]','-c',
                        'user.email=41898282+github-actions[bot]@users.noreply.github.com','commit',
                        '-m',f'Publish SkyBench results for PR #{number}', '--', *paths],check=True)
        # If main advanced while rendering, replay just the generated files on the new base.
        subprocess.run(['git','-c','credential.helper=!gh auth git-credential',
                        'fetch','origin','main'],check=True)
        subprocess.run(['git','-c','user.name=github-actions[bot]','-c',
                        'user.email=41898282+github-actions[bot]@users.noreply.github.com',
                        'rebase','FETCH_HEAD'],check=True)
        subprocess.run(['git','-c','credential.helper=!gh auth git-credential',
                        'push','origin','HEAD:refs/heads/main'],check=True)
    # Bot pushes do not trigger branch-based Pages deployments.
    api('pages/builds', {})


def live(name):
    try:
        with urllib.request.urlopen(SITE+name, timeout=12) as response:
            return response.status==200 and response.read()==(DOCS/name).read_bytes()
    except OSError:
        return False


def wait_live(slugs, attempts=30):
    names = ['index.html','runs.html','data.js','share.js','share.css',*assets(slugs)]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for n in range(attempts):
            failed = [name for name, ok in zip(names,pool.map(live,names)) if not ok]
            if not failed:
                print('Verified public files:', ', '.join(names))
                return
            if n+1 < attempts:
                time.sleep(15)
    raise RuntimeError('Public files missing or stale: '+', '.join(failed))


def marker(number):
    return f'<!-- skybench-community-pr-{number} -->'


def message(number, author, rows, repos=()):
    if not re.fullmatch(r'[a-zA-Z0-9-]+(?:\[bot\])?', author):
        raise ValueError('Invalid GitHub login')
    lines = [f'Hey @{author}, your results are live on SkyBench! Thanks for contributing.', '']
    personal = number == 13 and all(g['key']=='personal-agent-os' for g in rows)
    if personal:
        lines.extend(['Both setups read the DOM. The original M1 build typed dates. '
                      'The M2 retest used the same seeds and set dates and dropdowns directly where present. '
                      'Hardware and code changed together.', ''])
    for g in rows:
        setup = re.sub(r'[^A-Za-z0-9 .+·/-]', '', g['version']+' · '+g['model'])[:85]
        if personal:
            setup = g['context'].split(' · ')[0] + ' · ' + g['version']
        elif method := g.get('input_method') or g.get('controller'):
            setup += ' · ' + method
        lines.append(f"- [{g['agent']} {setup} · {g['task']}]({SITE}{g['share']}.html) "
                     f"got {g['full']}/{g['n']} drafts right, with {g['fields']}/{g['of']} fields correct "
                     f"and a median time of {g['median']:.2f}s.")
    if repos:
        lines.append('')
        for repo in dict.fromkeys(repos):
            lines.append(f'You can also find [{repo} on SkyIndex]({skyindex.link(repo)}).')
    else:
        lines.extend(['', f'Browse other computer-use agents on [SkyIndex]({skyindex.SITE}).'])
    lines.extend(['', 'Each page has a leaderboard graphic for X and a badge for your GitHub README. '
                  'Would love it if you shared the results on X and tagged @0xsuperagent so I can repost!',
                  '', marker(number)])
    return '\n'.join(lines)


def announce(number, rows, repos=()):
    endpoint = f'issues/{number}/comments'
    def existing():
        return next((c for c in api(endpoint+'?per_page=100',paginate=True)
                     if c['user']['login']=='github-actions[bot]' and marker(number) in c['body']),None)
    if existing():
        print('Already announced')
        return
    body = message(number, api(f'pulls/{number}')['user']['login'], rows, repos)
    sent = api(endpoint, {'body':body})
    if sent['body']!=body or not existing():
        raise RuntimeError('Comment not confirmed. Inspect the PR before rerunning.')
    print(sent['html_url'])


def notify(number, rows, attempts=45, repos=()):
    wait_live([g['share'] for g in rows], attempts)
    skyindex.wait_live(repos, attempts=min(attempts, 30))
    announce(number, rows, repos)


def verified_rows(number):
    path = manifest(number)
    if number <= 0 or number in HISTORICAL or not path.is_file():
        raise ValueError('Only published automatic submissions can be announced')
    if added(number) != json.loads(path.read_text()):
        raise ValueError('Published files differ from the merged PR')
    return published(number)


def verify_submission(number):
    notify(number, verified_rows(number), repos=json.loads(os.environ.get('SKYINDEX_REPOS') or '[]'))


def index_submission(number, directory, dry):
    if dry:
        # Replay a new project and an existing one without changing either repository.
        number = 6
        rows = list(batches(Path.cwd(), number, added(number), {'fasty':'Fasty'}, {}))
    else:
        rows = verified_rows(number)
    path = directory/'projects.js'
    repos = skyindex.sync(path, number, rows, skyindex.pr_body(number))
    if dry:
        print(message(number, 'example', rows, repos))
        before = path.read_bytes()
        atlas = skyindex.sync(path, 15, verified_rows(15), skyindex.pr_body(15))
        if before != path.read_bytes() or atlas != ['xyrod6/atlas']:
            raise ValueError('Atlas replay failed to reuse the existing listing')
        skyindex.wait_live(atlas)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print('repos='+json.dumps(repos), file=output)


if __name__ == '__main__':
    dry = os.environ['GITHUB_EVENT_NAME']=='workflow_dispatch'
    step = sys.argv[1]
    if step=='index':
        index_submission(int(os.environ['PR']), Path(sys.argv[2]), dry and not os.environ.get('RETRY_PR'))
    elif step=='notify':
        verify_submission(int(os.environ['PR']))
    elif step=='prepare':
        prepare(6 if dry else identify(os.environ['GITHUB_SHA']), dry)
    else:
        number = int(os.environ['PR'])
        rows = published(number)
        if dry:
            print('Dry run only. Preview of a comment with temporary URLs:')
            print(message(number, 'example', rows))
        elif step=='release':
            commit(number, rows)
