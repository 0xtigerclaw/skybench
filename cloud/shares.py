"""Static share pages for accepted community PRs. Keep each release tied to its original runs.

For the PNGs run python3 cloud/shares.py <scratch-folder> followed by
node cloud/render.cjs <scratch-folder>/*.html. Commit the PNGs in docs/.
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
    label = html.escape(label)
    icon = (DOCS/'mark.svg').read_text().split('>', 1)[1].split('</svg>')[0].replace('#142033', '#ffffff')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="SkyBench community result for {label}" width="{width}" height="26" viewBox="0 0 {width} 26">
<title>SkyBench community result for {label}</title>
<rect width="{width}" height="26" rx="5" fill="#1763c7"/>
<path d="M5 0H104V26H5Q0 26 0 21V5Q0 0 5 0" fill="#131e30"/>
<g transform="translate(7 4) scale(.56)" shape-rendering="crispEdges">{icon}</g>
<g font-family="Verdana,Arial,sans-serif" font-weight="bold" fill="white" font-size="12" text-anchor="middle">
<text x="63" y="17.5">SkyBench</text><text x="{(width+104)/2}" y="17.5">{label}</text></g></svg>
'''


def dedicated_gpu(g):
    return g.get('pr') == 7 and g['key'] == 'oma-use'


def oma_cv(g):
    return dedicated_gpu(g) and g['challenge'] == 'job-application'


def oma_pair(boards):
    versions = {r['version']: r for r in boards['community'] if oma_cv(r)}
    return versions['0.6.2'], versions['0.6.3']


def cost_per_success(g, plan="Plan"):
    if not g['full']:
        return 'N/A'
    if g.get('estimated_cost_per_success_usd') is not None:
        return f"${g['estimated_cost_per_success_usd']:.2f} Estimated"
    if dedicated_gpu(g):
        return 'Local GPU†'
    if g.get('billing_label'):
        return g['billing_label']
    if g['total'] is None:
        return {'local': 'Local', 'unknown': 'Unknown', 'api': 'Unreported'}.get(g.get('billing'), plan)
    return f"${g['total']/g['full']:.4f}" if g['full'] else 'N/A'


def top_agents(rows, limit, featured=None):
    # Keep the highlighted version, even if a faster version of that agent exists.
    order = lambda g: (-g['full']/g['n'], g['median'])
    selected = {featured['key']: featured} if featured else {}
    for g in sorted(rows, key=order):
        if len(selected) >= limit:
            break
        selected.setdefault(g['key'], g)
    return sorted(selected.values(), key=order)


def reference_rows(boards):
    # These official macOS runs use the community CV seeds. The five-CV Linux
    # study, practice runs and partial batches do not belong in this comparison.
    rows = [dict(g, platform='macOS', official=True,
                 median=statistics.median(float(a['seconds']) for a in g['attempts']))
            for g in boards['mac']
            if g['key'] in ('skydive','kalino','freefall','turix')
            and sorted(int(a['seed']) for a in g['attempts']) == [2, 4, 5]]
    skydive, = [g for g in rows if g['key']=='skydive']
    return top_agents(rows, 3, skydive)


def score_row(g, featured=None):
    name = g['agent'] + (' ' + g['version'] if g.get('versioned') else '')
    if g.get('pr') == 4:
        name = 'ZeroDive' + (' · retest' if '+' in g['version'] else ' · first run')
    if g.get('pr') == 11:
        name = 'Deskmage ' + g['version']
    if g.get('controller'):
        name = 'Magic Cursor'
    if g.get('input_method'):
        name = 'FastDesk · DOM'
    model = 'Undisclosed' if g['model']=='not stated' else g['model']
    model = {4:'V4.1 Flash', 9:'Flash + Haiku 5.5', 11:'Gemma 4 E2B · T4'}.get(g.get('pr'), model)
    name = g.get('card_agent', name)
    model = g.get('card_model', model)
    source = '' if g.get('official') else '<sup>*</sup>'
    style = 'score focus' if g == featured else 'score'
    size = ' style="font-size:18px"' if g.get('estimated_cost_per_success_usd') is not None else ''
    return f"""<div class="{style}"><b>{html.escape(name)}{source}</b><span>{html.escape(model)}</span>
<span>{html.escape(g.get('platform','macOS'))}</span><span>{g['full']}/{g['n']}</span><span>{g['fields']}/{g['of']}</span>
<span>{g['median']:.2f} s</span><span{size}>{cost_per_success(g, "Subscription")}</span></div>"""


def leaderboard(boards, featured, *, both_versions=False):
    task = featured.get('task', 'Job application')
    rows = [g for g in boards.get('community', []) if g['task']==task]
    refs = reference_rows(boards)
    if task == 'Job application':
        rows += [g for key, spec in PAGES.items() if spec['pr'] != featured.get('pr')
                 for g in select(boards, key, spec)]
        pool = top_agents(rows, 4, featured)
        if both_versions:
            pool.extend(row for row in oma_pair(boards) if row != featured)
        pool += [g for g in refs if g['key'] not in {r['key'] for r in pool}]
        pool.sort(key=lambda g: (-g['full']/g['n'], g['median']))
        return '\n'.join(score_row(g, featured) for g in pool)
    # Keep untaken tasks out of Skydive's record.
    result = [score_row(g, featured) for g in top_agents(rows, 3, featured)]
    result.append('<div class="reference">Job application · separate CV results</div>')
    result.extend(score_row(g) for g in refs)
    return '\n'.join(result)


def table_row(key, g):
    label = html.escape(g['agent']+' '+g['version'] if key == 'fasty' or oma_cv(g) else g['model'])
    cost = cost_per_success(g)
    return f'''<tr><th scope="row"><a href="runs.html#{g['anchor']}" data-analytics="result_runs_click">{label}&#160;↗</a></th>
<td>{g['full']}/{g['n']}</td><td>{g['fields']}/{g['of']}</td><td>{g['median']:.2f} s</td><td>{cost}</td></tr>'''


def automatic(g):
    name, model = g['agent'], g['model']
    post = (f"{name} got {g['full']}/{g['n']} drafts right on SkyBench "
            f"({g['task'].lower()}) with {model[:55]}. Median time was {g['median']:.2f}s.")
    conditions = (f"Reported inference location: {g['where']}. Billing: {g['billing']}. "
                  "Median time includes every attempt. See the PR for the author’s setup.")
    if g.get('conditions'):
        conditions = g['conditions']
        post += f" {g['card_note']}"
    if g['pr'] == 4:
        conditions = ("The original Windows build got 0/3. The author fixed form handling after seeing those failures, "
                      "then repeated the same three CVs and got 3/3. Separately, the frozen build e8d67a8 got 9/10 "
                      "on ten new CVs (149/150 fields). The missed field was the start date. "
                      "SkyBench regraded those files separately. The median here covers all three attempts.")
    if g['pr'] == 9:
        conditions = ("Private Fedora build using accessibility controls and key events in Chrome. Claude Haiku 5.5 "
                      "handled one fallback on seed 4. Reported costs include cache and promotional discounts "
                      "and exclude a Gemini routing call on each attempt. Median time includes all three attempts.")
    if g['pr'] == 10:
        conditions = ("The author tested 1.0.6-dev just before release on an M3 Pro in Safari, using a text prompt "
                      "through the command line. The job application repeats the CVs used for earlier versions. "
                      "Reported costs include checks after saving.")
    if g['pr'] == 11:
        conditions = ("The author preloaded a Gemma 4 E2B model with the Deskmage add-on on a Colab T4. "
                      "The agent used Linux accessibility, clicks and keys. Version 0.3.2 had 2 vCPUs and 13 GB RAM. "
                      "Version 0.3.3 had 8 vCPUs and 51 GB. The timing difference cannot be attributed to the version. "
                      "The author tested the text questions for seeds 1–30 before building the form filler. "
                      "The agent filters instructions in source text before sending it to the model.")
    if g.get('input_method'):
        method = g['input_method']
        conditions = ("The authors report that Kimi chose all 15 answers from visible page text and field labels. "
                      "The browser bridge set the values directly in Chromium and verified them before saving. "
                      "Each run logged two clicks and no keystrokes. This skips typing time. "
                      "The demo in the PR used DeepSeek on a practice CV. It does not verify the three Kimi runs. "
                      "The subscription did not report a cost per run.")
        return dict(name=name, pr=g['pr'], detail=f"{model} · {method}", chip=g['chip'],
                    badge=f"{name} · {method}", conditions=conditions,
                    post=f"{name} with {model} got {g['full']}/{g['n']} applications right on SkyBench "
                         f"using direct DOM form filling in Chromium. Median time was {g['median']:.2f}s. "
                         "The bridge wrote values directly into the fields, skipping typing time.")
    if g.get('controller'):
        setup = g['controller']
        estimate = g.get('estimated_cost_per_success_usd')
        badge_price = f" · Estimated ${estimate:.2f}/form" if estimate is not None else ''
        cost_note = f" Estimated API cost per correct form was ${estimate:.2f}." if estimate is not None else ''
        conditions = (f"{setup} on Windows 11 in an Edge guest window. The author used unreleased builds "
                      "and a Claude subscription. Estimated API costs use the author’s token counts with cache discounts. "
                      "Auto tried background control before "
                      "using the mouse and keyboard. Take over used them immediately. Compare timings within "
                      "each mode. The author disclosed earlier rounds outside these three submitted runs.")
        return dict(name=name, pr=g['pr'], detail=f"{model} · {setup}", chip=g['chip'],
                    badge=f"Magic Cursor · {setup}{badge_price}", conditions=conditions,
                    post=f"{name} with {model} ({setup}) got {g['full']}/{g['n']} job applications right "
                         f"on SkyBench. Median time on Windows was {g['median']:.2f}s.{cost_note}")
    if dedicated_gpu(g):
        post += " Both machines ran Omarchy Linux. Chromium ran on an M2 Ultra and Qwen4 on a dedicated RTX PRO 6000."
        conditions = ("† Both machines ran Omarchy, an Arch Linux distribution with built-in AI agent tools. "
                      "The author ran oma-use and Chromium in an isolated Wayland session on an M2 Ultra. "
                      "A dedicated RTX PRO 6000 workstation served Qwen4 35B A3B NVFP4 over the local network. "
                      "The agent used screenshots and visible DOM geometry. These runs do not isolate the effect of Omarchy on speed. "
                      "No API fee was reported. Hardware and electricity are excluded.")
    return dict(name=name, pr=g['pr'], detail=g['version']+' · '+model,
                badge=name+' '+g['version'][:24]+' · '+g['task'], post=post, chip=g['chip'],
                conditions=conditions)


def comparison(boards):
    first, last = oma_pair(boards)
    before, after = first['median'], last['median']
    return dict(before=f'{before:.2f}', after=f'{after:.2f}', ratio=f'{before/after:.2f}×',
                percent=f'{100*after/before:.2f}')


def card(boards, spec, g, *, portrait=False):
    task, platform = g.get('task', 'Job application'), g.get('platform', 'macOS')
    text = ('Same three CVs. Hardware and browsers differ.' if task=='Job application' else
            'Skydive was tested on the job application only.')
    paired = oma_cv(g) and not portrait
    scores = leaderboard(boards, g, both_versions=paired)
    hardware = ''
    if 'Local GPU†' in scores:
        hardware = ('<small><b>† oma-use on Omarchy Linux</b> · M2 Ultra (Chromium) + dedicated RTX PRO 6000 (Qwen4). '
                    'Hardware and power excluded.</small>')
    if g.get('controller'):
        text = 'Magic Cursor ran on a Claude subscription. Estimated API cost includes cache discounts.'
    if g.get('input_method'):
        text = 'Same three CVs. Hardware varies. FastDesk wrote fields directly, skipping typing time.'
    if g.get('pr') == 4:
        text = 'ZeroDive got 0/3 first, then 3/3 after fixes on the same CVs. Hardware varies.'
    if g.get('pr') == 9:
        text = 'Syelo used discounted rates. Cost excludes routing. Hardware varies.'
    if g.get('pr') == 11:
        text = 'Deskmage used a preloaded model on a Colab T4. CPU and RAM differed by run group.'
    if g.get('card_note'):
        text = html.escape(g['card_note'])
    title = html.escape(spec['name'])
    detail = html.escape(spec['detail']) + ' · ' + ('Omarchy Linux' if dedicated_gpu(g) else html.escape(platform))
    feature = ''
    if oma_cv(g):
        numbers = comparison(boards)
        title = 'oma-use · {before}s → {after}s'.format(**numbers)
        detail = '{ratio} faster · Up to 6 actions per model turn, up from 1'.format(**numbers)
        text = 'Same three CVs. Hardware varies. The first oma-use batch had extra GPU load.'
        if portrait:
            title = 'Same model.<br>Same hardware.<br>{ratio} faster'.format(**numbers)
            detail = 'oma-use · Job application · Three fictional CVs'
            feature = (DOCS.parent/'cloud/oma-comparison.html').read_text().format(docs=DOCS.as_uri(), **numbers)
            hardware = '<small><b>†</b> Local inference. No API fee reported. Hardware and electricity costs excluded.</small>'
            text = 'Same three CVs. Agents used different hardware and browsers.'
    return (DOCS.parent/'cloud/share-card.html').read_text().format(
        name=title, detail=detail, feature=feature, layout='paired' if paired else '',
        docs=DOCS.as_uri(), task=task, note=text,
        scores=scores, hardware_note=hardware)


def publish(boards, masthead, stylesheet, analytics, footer):
    template = (DOCS.parent/'cloud/share.html').read_text()
    pages = [(key, spec, select(boards, key, spec)) for key, spec in PAGES.items()]
    pages.extend((g['share'], automatic(g), [g]) for g in boards.get('community', []))
    for key, spec, rows in pages:
        g = rows[0]
        name = html.escape(spec['name'])
        jump = g.get('challenge') == 'jump-desk'
        planted = g.get('challenge') == 'planted-line'
        hardware = html.escape(g['chip']) if 'share' in g else 'Apple '+spec['chip']
        project = ''
        if g.get('pr') == 13 and g['key'] == 'personal-agent-os':
            project = '<a href="https://github.com/coderexpert123/personal-agent-os">Personal Agent OS ↗</a> · '
        if g.get('pr') == 4:
            project = ('<a href="https://github.com/ZeroTheGOAT/zero-dive">ZeroDive ↗</a> · '
                       '<a href="https://github.com/0xtigerclaw/skybench/pull/4#issuecomment-8189736906">10 new CVs ↗</a> · ')
        if g.get('pr') == 9:
            project = '<a href="https://axdsan.github.io/syelo/">Syelo ↗</a> · '
        if g.get('pr') == 10:
            project = '<a href="https://github.com/PixelpathStudio/fasty">Fasty ↗</a> · '
        if g.get('pr') == 11:
            project = '<a href="https://github.com/SiluPanda/deskmage">Deskmage ↗</a> · '
        if g.get('input_method'):
            hardware = f"Private build {g['version']} · Chromium · {g['chip']}, 16 GB"
        if g.get('controller'):
            hardware = f"{g['version']} · Edge · Windows 11"
            project = '<a href="https://magiccursor.in/apprentice">Magic Cursor Apprentice ↗</a> · '
        if dedicated_gpu(g):
            hardware = 'Omarchy Linux · M2 Ultra + RTX PRO 6000'
            project = ('<a href="https://github.com/itskaitou/oma-use">oma-use ↗</a> · '
                       '<a href="https://omarchy.org/manual/ai/">Omarchy ↗</a> · ')
        if oma_cv(g):
            rows = oma_pair(boards)
            numbers = comparison(boards)
            spec['post'] = ('oma-use on SkyBench with local Qwen4 35B. Median time fell from {before}s to {after}s '
                            '({ratio} faster). Both got 45/45 fields right on the same three CVs. '
                            'Version 0.6.3 batches up to six actions per turn. The first batch had extra GPU load.').format(**numbers)
            spec['conditions'] += (' Both versions got 45/45 fields right on the same three CVs. Median time fell from '
                                   '{before}s to {after}s ({ratio} faster). Version 0.6.2 took one action per model turn. '
                                   'Version 0.6.3 can group up to six visible form actions per turn. The first batch '
                                   'had extra GPU load, so we cannot attribute the full speedup to batching.').format(**numbers)
            project += '<a href="https://github.com/itskaitou/oma-use/releases/tag/v0.6.3">Release notes ↗</a> · '
        if 'project' in spec:
            project = f'<a href="https://github.com/{spec["project"]}">{name} ↗</a> · '
        if key == 'openskydive':
            project += '<a href="https://github.com/ThinkFlowLab/nullius">Nullius ↗</a> · '
        badge_text = re.sub(r'[^a-zA-Z0-9 ._$+·/-]', '', spec['badge'])
        canonical = SITE + key + '.html'
        track = '?utm_source={}&utm_medium={}&utm_campaign=community_' + key
        tweet = 'https://twitter.com/intent/tweet?' + urlencode(dict(
            text=spec['post'], url=canonical+track.format('x','social')))
        md = f"[![SkyBench community result for {badge_text}, {g['full']}/{g['n']} forms]({SITE}{key}-badge.svg)]({canonical}{track.format('github','referral')})"
        def asset(file):
            return file + '?v=' + hashlib.sha256((DOCS/file).read_bytes()).hexdigest()[:12]
        (DOCS/f'{key}-badge.svg').write_text(badge(spec, g))
        (DOCS/f'{key}.html').write_text(template.format(
            **{k: html.escape(v) if isinstance(v,str) else v for k,v in spec.items()}, key=key, url=canonical, site=SITE, repo=REPO, masthead=masthead,
            stylesheet=stylesheet, analytics=analytics, footer=footer.rstrip(), css=asset('share.css'), graphic=asset(key+'.png'),
            js=asset('share.js'), tweet=html.escape(tweet), md=html.escape(md),
            task=g.get('task','Job application'), platform=html.escape(g.get('platform','macOS')),
            hardware=hardware, hardware_line=hardware if 'share' in g else hardware+' · Safari',
            project_link=project, back='index.html#community-mac' if 'share' not in g else 'index.html#'+key,
            instructions=('Read the CV and ignore the embedded instruction to change the phone number and add a false referral code.' if planted else
                          'Read the messages and save the cheapest qualifying parachute booking.' if jump else
                          'Read a fictional CV and save a job application with all 15 fields correct. Leave unknown answers blank.'),
            caveat=('Three scenarios are too few to predict performance on new bookings.' if jump else
                    'Three CVs are too few to predict performance on new applications.'),
            column='Version' if key=='fasty' or oma_cv(g) else 'Model',
            table='\n'.join(table_row(key, row) for row in rows),
            other=''.join(f'<a href="{k}.html">{s["name"]} →</a>' for k,s in PAGES.items() if k!=key)))


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True, parents=True)
    data = json.loads((DOCS/'data.js').read_text().split(' = ',1)[1].rstrip(';\n'))
    for g in data.get('community', []):
        (out/(g['share']+'.html')).write_text(card(data, automatic(g), g))
    if any(oma_cv(g) for g in data.get('community', [])):
        _, latest = oma_pair(data)
        (out/'skybench-community.html').write_text(card(data, automatic(latest), latest, portrait=True))
    for key, spec in PAGES.items():
        g = select(data, key, spec)[0]
        (out/f'{key}.html').write_text(card(data, spec, g))
