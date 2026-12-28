"""Static share pages for accepted community PRs. Keep each release tied to its original runs.

For the PNGs run python3 cloud/shares.py <scratch-folder> and capture the resulting
HTML files at 1200x630 in Chromium after #ready appears. Commit the PNGs in docs/.
"""
import hashlib
import html
import json
import re
import statistics
import sys
from pathlib import Path
from urllib.parse import urlencode

DOCS = Path(__file__).resolve().parents[1] / 'docs'
SITE = 'https://0xtigerclaw.github.io/skybench/'
REPO = 'https://github.com/0xtigerclaw/skybench'
PAGES = {
    'fasty': dict(
        name='Fasty', pr=6, chip='M3 Pro', project='PixelpathStudio/fasty',
        setups=[('1.0.4', 'GPT-6.1 Terra'), ('1.0.3', 'GPT-6.1 Terra')],
        badge='Fasty 1.0.4', detail='1.0.4 · GPT-6.1 Terra',
        post='Fasty got all 45 fields right on three fictional job applications in SkyBench. With GPT-6.1 Terra, median time fell from 28.84s in 1.0.3 to 13.82s in 1.0.4 on the same CVs.',
        conditions='The author ran both versions by text in a regular Safari profile. After changes to dropdowns, date fields and instructions, 1.0.4 repeated the same three CVs. Timing stops when the draft is saved. Model cost includes later checks.'),
    'moonwalk': dict(
        name='Moonwalk', pr=2, chip='M4 Pro', project='illegalcall/moonwalk',
        setups=[('0.1.0 build 799', 'GPT-6.2 Sol'), ('0.1.0 build 799', 'Claude Sonnet 5.6')],
        badge='Moonwalk · Sol', detail='Build 799 · GPT-6.2 Sol',
        post='Moonwalk got all 45 fields right on three fictional job applications in SkyBench with GPT-6.2 Sol. Median time was 23.89s. The same build with Claude Sonnet 5.6 completed 2 of 3 forms.',
        conditions='The author tested a private build with confirmations off. A watchdog stopped one Sonnet run before it saved a draft. That attempt counts as a failure and is included in the median time here. Both models ran on subscriptions with no per-run pricing.'),
    'openskydive': dict(
        name='openSkydive', pr=3, chip='M5 Max', project='ThinkFlowLab/openSkydive',
        setups=[('0.3.3+mac-parser.8f743f79', 'Qwen4 35B')],
        badge='openSkydive · Qwen4', detail='via Nullius · Qwen4 35B',
        post='openSkydive with Qwen4 35B got 45/45 fields right on three fictional job applications in SkyBench. Nullius ran the tests with confirmations on. Median time was 35.70s at $0.0052 in model cost per correct draft.',
        conditions='Nullius ran openSkydive 0.3.3 with a Mac parser patch in private Safari. Confirmations were on. Qwen4 35B ran in the cloud via OpenRouter. The runner did not count manual interventions.'),
}


def select(boards, key, spec):
    rows = []
    for version, model in spec['setups']:
        g, = [g for g in boards['communityMac'] if (g['key'], g['version'], g['model']) == (key, version, model)]
        anchor = '-'.join(['communitymac', key, model] + ([version] if g.get('versioned') else []))
        rows.append(dict(g, anchor=re.sub('[^a-z0-9]+', '-', anchor.lower()),
                         median=statistics.median(float(a['seconds']) for a in g['attempts'])))
    return rows


def badge(spec, g):
    label = f"{spec['badge']}  ·  {g['full']}/{g['n']} forms"
    width = 104 + 18 + 7 * len(label)
    icon = (DOCS/'mark.svg').read_text().split('>', 1)[1].split('</svg>')[0].replace('#142033', '#ffffff')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="SkyBench community result for {label}" width="{width}" height="26" viewBox="0 0 {width} 26">
<title>SkyBench community result for {label}</title>
<rect width="{width}" height="26" rx="5" fill="#1763c7"/>
<path d="M5 0H104V26H5Q0 26 0 21V5Q0 0 5 0" fill="#131e30"/>
<g transform="translate(7 4) scale(.56)" shape-rendering="crispEdges">{icon}</g>
<g font-family="Verdana,Arial,sans-serif" font-weight="bold" fill="white" font-size="12" text-anchor="middle">
<text x="63" y="17.5">SkyBench</text><text x="{(width+104)/2}" y="17.5">{label}</text></g></svg>
'''


def cost_per_success(g, plan="Plan"):
    if g['total'] is None:
        return plan
    return f"${g['total']/g['full']:.4f}" if g['full'] else 'N/A'


def leaderboard(boards, featured):
    rows = [g for key, spec in PAGES.items() for g in select(boards, key, spec)]
    rows.sort(key=lambda g: (-g['full']/g['n'], g['median']))
    lines = []
    for g in rows:
        label = g['agent'] + (' ' + g['version'] if g['key'] == 'fasty' else '')
        style = 'score focus' if g == featured else 'score'
        lines.append(f"""<div class="{style}"><b>{html.escape(label)}</b><span>{html.escape(g['model'])}</span>
<span>{g['full']}/{g['n']}</span><span>{g['fields']}/{g['of']}</span>
<span>{g['median']:.2f} s</span><span>{cost_per_success(g, "Subscription")}</span></div>""")
    return '\n'.join(lines)


def table_row(key, g):
    label = g['model'] if key == 'moonwalk' else ('Fasty '+g['version'] if key == 'fasty' else 'Qwen4 35B')
    cost = cost_per_success(g)
    return f'''<tr><th scope="row"><a href="runs.html#{g['anchor']}" data-analytics="result_runs_click">{label}&#160;↗</a></th>
<td>{g['full']}/{g['n']}</td><td>{g['fields']}/{g['of']}</td><td>{g['median']:.2f} s</td><td>{cost}</td></tr>'''


def publish(boards, masthead, stylesheet, analytics, footer):
    template = (DOCS.parent/'cloud/share.html').read_text()
    for key, spec in PAGES.items():
        rows = select(boards, key, spec)
        g = rows[0]
        name = spec['name']
        canonical = SITE + key + '.html'
        track = '?utm_source={}&utm_medium={}&utm_campaign=community_' + key
        tweet = 'https://twitter.com/intent/tweet?' + urlencode(dict(
            text=spec['post'], url=canonical+track.format('x','social')))
        md = f"[![SkyBench community result for {spec['badge']}, {g['full']}/{g['n']} forms]({SITE}{key}-badge.svg)]({canonical}{track.format('github','referral')})"
        def asset(file):
            return file + '?v=' + hashlib.sha256((DOCS/file).read_bytes()).hexdigest()[:12]
        (DOCS/f'{key}-badge.svg').write_text(badge(spec, g))
        (DOCS/f'{key}.html').write_text(template.format(
            **spec, key=key, url=canonical, site=SITE, repo=REPO, masthead=masthead,
            stylesheet=stylesheet, analytics=analytics, footer=footer.rstrip(), css=asset('share.css'), graphic=asset(key+'.png'),
            js=asset('share.js'), tweet=html.escape(tweet), md=html.escape(md),
            nullius=' · <a href="https://github.com/ThinkFlowLab/nullius">Nullius ↗</a>' if key=='openskydive' else '',
            column='Version' if key=='fasty' else 'Model',
            table='\n'.join(table_row(key, row) for row in rows),
            other=''.join(f'<a href="{k}.html">{s["name"]} →</a>' for k,s in PAGES.items() if k!=key)))


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True, parents=True)
    data = json.loads((DOCS/'data.js').read_text().split(' = ',1)[1].rstrip(';\n'))
    template = (DOCS.parent/'cloud/share-card.html').read_text()
    for key, spec in PAGES.items():
        g = select(data, key, spec)[0]
        (out/f'{key}.html').write_text(template.format(**spec, docs=DOCS.as_uri(), scores=leaderboard(data, g)))
