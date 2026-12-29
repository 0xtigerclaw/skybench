"""Read the public Hub after a sync. No credential or authenticated session required."""
import concurrent.futures
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent / 'dist'
REPO = '0xtigerclaw/skybench'
HOST = 'https://0xtigerclaw-skybench.static.hf.space'
HUB = 'https://huggingface.co'
VIEWER = 'https://datasets-server.huggingface.co/size?dataset=' + REPO


def get(url):
    req = Request(url, headers={'User-Agent': 'SkyBench-release-check/1.0', 'Cache-Control': 'no-cache'})
    with urlopen(req, timeout=20) as response:
        return response.read(), response.headers.get('x-revision')


def verify_files(kind):
    meta = json.loads(get(f'{HUB}/api/{kind}s/{REPO}')[0])
    assert not meta['private'] and not meta.get('gated')
    sha = meta['sha']
    local = ROOT / kind
    paths = [p for p in local.rglob('*') if p.is_file()]

    def compare(p):
        name = p.relative_to(local).as_posix()
        raw = get(f'{HUB}/{kind}s/{REPO}/resolve/{sha}/{name}')[0]
        assert raw == p.read_bytes(), f'Public {kind}/{name} differs from the build'

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(compare, paths))
    print(kind, sha, len(paths), 'public files verified', flush=True)
    return sha


def verify_app():
    app = ROOT / 'space'
    for path in ('app.js', 'grading.js', 'data.json'):
        raw = get(f'{HOST}/{path}')[0]
        assert raw == (app/path).read_bytes(), f'Waiting for {path} to deploy'
    page = get(HOST + '/index.html')[0]
    assert b'SkyBench' in page and b'app.js' in page


def verify_viewer(sha, expected):
    body, revision = get(VIEWER)
    sizes = json.loads(body)
    assert not sizes.get('failed') and not sizes.get('pending'), 'Waiting for dataset viewer'
    actual = {(s['config'], s['split']): s['num_rows'] for s in sizes['size']['splits']}
    assert actual == expected and revision in (None, sha), f'Viewer still at {revision}: {actual}'


def retry(check):
    for delay in (5, 10, 15, 25, 35, 45, 60, None):
        try:
            return check()
        except (OSError, ValueError, KeyError, AssertionError) as error:
            if delay is None:
                raise
            print('Retrying:', error, flush=True)
            time.sleep(delay)


if __name__ == '__main__':
    snapshot = json.loads((ROOT/'space/data.json').read_bytes())
    expected = {(cfg, split): n for cfg, split, n, _ in snapshot['sets']}
    dataset = retry(lambda: verify_files('dataset'))
    retry(lambda: verify_files('space'))
    retry(verify_app)
    retry(lambda: verify_viewer(dataset, expected))
    print('Public dataset and Space match GitHub', snapshot['revision'], expected)
