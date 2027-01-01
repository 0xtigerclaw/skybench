"""Index public agent repositories from merged SkyBench results. Never run agent code."""
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from urllib.parse import quote

SITE = 'https://0xtigerclaw.github.io/skydive-alternatives/'
REPO = r'[a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,99}'
URL = re.compile(r'https://github\.com/(' + REPO + r')/?(?=[\s)>,#]|$)', re.I)
FIELD = re.compile(r'^[-* ]*Agent repository(?: \(([a-z0-9.-]+)\))?:\s*(.*)$', re.I)
PLATFORMS = ('macOS', 'Linux', 'Windows', 'iOS', 'Android')


def pr_body(number):
    # Read the body and its edit time together. A post-merge edit is not reviewed metadata.
    query = '''query($n:Int!){repository(owner:"0xtigerclaw",name:"skybench"){
        pullRequest(number:$n){body lastEditedAt mergedAt}}}'''
    raw = subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query='+query, '-F', f'n={number}'])
    pr = json.loads(raw)['data']['repository']['pullRequest']
    if not pr['mergedAt'] or (pr['lastEditedAt'] and pr['lastEditedAt'] > pr['mergedAt']):
        return ''
    return pr['body']


def compact(s):
    return re.sub('[^a-z0-9]', '', s.lower())


def candidate(body, agent, single):
    """Prefer explicit per-agent fields. Otherwise require one matching GitHub project."""
    body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
    fields = [m.groups() for line in body.splitlines() if (m := FIELD.fullmatch(line.strip()))]
    values = [value for key, value in fields if key and key.lower() == agent]
    if not values and single:
        values = [value for key, value in fields if not key]
    def clean(repo):
        return re.sub(r'\.git$', '', repo, flags=re.I).lower()
    if values:
        match = URL.fullmatch(values[0].strip()) if len(values) == 1 else None
        return clean(match[1]) if match else None
    # Older PRs use a Markdown link or a bare URL. Never infer a project from a name alone.
    hits = {clean(repo) for repo in URL.findall(body)
            if compact(clean(repo).split('/')[1]) == compact(agent)}
    return next(iter(hits)) if len(hits) == 1 else None


def public_repo(repo):
    # Public endpoint only. Do not use the workflow token to discover private repositories.
    try:
        with urllib.request.urlopen('https://api.github.com/repos/'+repo, timeout=15) as response:
            meta = json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    if (meta.get('private') is not False or meta.get('visibility') != 'public'
            or meta.get('disabled') or not re.fullmatch(REPO, meta['full_name'])):
        return None
    return meta


def parse(source):
    match = re.fullmatch(r'\s*const projects = (\[.*\]);\s*', source, re.S)
    if not match:
        raise ValueError('Unexpected SkyIndex project file format')
    return json.loads(match[1])


def project(meta, rows, number):
    repo = meta['full_name']
    name = repo.split('/')[1]
    # Use only bounded plain text inside the generated Markdown table.
    models = list(dict.fromkeys(r['model'] for r in rows
                  if re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9 ._+(),:/-]{0,99}', r['model'])))
    return dict(repo=repo, stars=meta['stargazers_count'], lang=meta['language'] or 'Unknown',
                name=name, platforms=[os for os in PLATFORMS if any(r['platform']==os for r in rows)],
                any='Unknown', local='Yes' if any(r['where']=='offline' for r in rows) else 'Unknown',
                models=', '.join(models[:5]) or 'Unknown',
                note=f'SkyBench community submission #{number}. Platforms and models reflect the submitted runs. '
                     'Other configurations have not been reviewed.', featured=False)


def sync(path, number, rows, body):
    source = path.read_text()
    projects = {p['repo'].lower(): p['repo'] for p in parse(source)}
    agents = sorted({r['key'] for r in rows})
    groups, links = {}, {}
    for agent in agents:
        repo = candidate(body, agent, len(agents)==1)
        if not repo or repo in ('0xtigerclaw/skybench', '0xtigerclaw/skydive-alternatives'):
            print(f'::warning::Check SkyIndex manually for PR #{number}. No unique reviewed agent repository.')
            continue
        groups.setdefault(repo, []).extend(r for r in rows if r['key']==agent)
    additions = []
    for repo, batch in groups.items():
        if repo not in projects:
            meta = public_repo(repo)
            if not meta:
                print(f'::warning::No public repository confirmed for PR #{number}. Check SkyIndex manually.')
                continue
            repo = meta['full_name'].lower()
            if repo not in projects:
                additions.append(project(meta, batch, number))
                projects[repo] = meta['full_name']
        links[repo] = projects[repo]
    if additions:
        prefix = source[:source.rindex(']')].rstrip()
        payload = ''.join(',\n  '+json.dumps(item, separators=(',', ':')) for item in additions)
        path.write_text(prefix+payload+'\n];\n')
    print(f'SkyIndex matched {len(links)} repositories, adding {len(additions)}.')
    return list(links.values())


def link(repo):
    if not re.fullmatch(REPO, repo):
        raise ValueError('Invalid SkyIndex repository')
    return SITE+'?query='+quote(repo, safe='')


def fetch(url):
    req = urllib.request.Request(url, headers={'Cache-Control':'no-cache'})
    with urllib.request.urlopen(req, timeout=15) as response:
        return response.read().decode()


def wait_live(repos, attempts=30):
    if not repos:
        return
    for attempt in range(attempts):
        try:
            # Use the actual asset version served to a visitor following each link.
            urls = set()
            for repo in repos:
                html = fetch(link(repo))
                script = re.search(r'src="(projects\.js\?v=[a-f0-9]+)"', html)
                if not script:
                    raise ValueError('Missing SkyIndex project script')
                urls.add(script[1])
            if all(set(repos) <= {p['repo'] for p in parse(fetch(SITE+url))} for url in urls):
                print('Verified live SkyIndex listings:', ', '.join(repos))
                return
        except (OSError, ValueError, KeyError) as exc:
            print('Waiting for SkyIndex:', exc)
        if attempt+1 < attempts:
            time.sleep(15)
    raise RuntimeError('SkyIndex listing not live. Retry after checking GitHub Pages.')
