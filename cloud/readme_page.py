"""Turns README.md into docs/readme.html, a page to read it on. Handles only the Markdown that README uses.
Usage: python3 cloud/readme_page.py"""
import hashlib, html, re
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
slug = lambda h: re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-')


def link(m):
    text, to = m.groups()
    if not to.startswith(('http', '#')): to = 'https://github.com/0xtigerclaw/skybench/blob/main/' + to
    return f'<a href="{to}">{text}</a>'


def inline(s):
    kept = []
    def keep(m): kept.append(f'<code>{html.escape(m[1])}</code>'); return f'\0{len(kept) - 1}\0'
    s = html.escape(re.sub(r'`([^`]+)`', keep, s), quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', re.sub(r'\[([^\]]+)\]\(([^)]+)\)', link, s))
    return re.sub('\0(\\d+)\0', lambda m: kept[int(m[1])], s)


def cell(s, head):
    if '\1' in s: agent, name = s.split('\1'); return f'<td><b>{inline(agent)}</b><br>{inline(name)}</td>'
    m = re.fullmatch(r'(\d+) of (\d+)', s)
    if head != 'Forms fully right' or not m: return f'<td>{inline(s)}</td>'
    full, n = map(int, m.groups())
    return f'<td class="full"><b>{s}</b><span class="pips" aria-hidden="true">{"<i></i>" * full}{"<i class=x></i>" * (n - full)}</span></td>'


def table(rows):
    rows = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
    head, body = rows[0], rows[2:]
    if not body: return ''
    if head[:2] == ['Agent', 'Model']:   # one column, so the name can stay in view on a phone
        head, body = ['Agent and model'] + head[2:], [['\1'.join(r[:2])] + r[2:] for r in body]
    kind = 'data' if 'Forms fully right' in head else 'skills' if 'Forms saved' in head else 'text'
    return (f'<div class="frame scroll" tabindex="0"><table class="{kind}"><thead><tr>' + ''.join(f'<th scope="col">{inline(c)}</th>' for c in head) + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(cell(c, h) for c, h in zip(r, head)) + '</tr>' for r in body) + '</tbody></table></div>')


out, nav, lines, i = [], [], (HERE / 'README.md').read_text().splitlines(), 0
while i < len(lines):
    s = lines[i]
    # The README preview opens the website. Keep it out of the full report.
    if s == '<!-- github-preview -->':
        i = lines.index('<!-- /github-preview -->', i + 1) + 1
        continue
    if not s.strip() or s.startswith(('<!--', '**Contents:**')):
        i += 1
        continue
    if s.startswith('```'):
        end = lines.index('```', i + 1); out.append(f'<pre tabindex="0"><code>{html.escape(chr(10).join(lines[i + 1:end]))}</code></pre>'); i = end + 1; continue
    if m := re.match(r'(#+) (.*)', s):
        n, text = len(m[1]), m[2]
        if n == 1: i += 1; continue
        out.append(f'<h{n} id="{slug(text)}">{inline(text)}</h{n}>')
        if n == 2: nav.append(f'<a href="#{slug(text)}">{inline(text)}</a>')
        i += 1; continue
    if s.startswith('|'):
        end = i
        while end < len(lines) and lines[end].startswith('|'): end += 1
        out.append(table(lines[i:end])); i = end; continue
    if m := re.match(r'(- |(\d+)\. )', s):
        tag, items, start = ('ol' if m[2] else 'ul'), [], m[2]
        while i < len(lines) and (m := re.match(r'(- |\d+\. )(.*)', lines[i])): items.append(f'<li>{inline(m[2])}</li>'); i += 1
        out.append(f'<{tag}{f" start={start}" if start and start != "1" else ""}>{"".join(items)}</{tag}>'); continue
    out.append(f'<p>{inline(s)}</p>'); i += 1


# Share navigation and links with the interactive results page.
index = (HERE / 'docs/index.html').read_text()
stylesheet = re.search(r'<link rel="stylesheet" href="site\.css[^"]*">', index).group()
analytics = re.search(r'<link rel="stylesheet" href="analytics\.css[^"]*">\n<script defer src="analytics\.js[^"]*"></script>', index).group()
masthead = index.split('<!-- masthead -->')[1].split('<!-- /masthead -->')[0]
footer = index[index.index('<footer>'):]

# Keep the research article in the same site shell as the report and run log.
article = (HERE / 'cloud/referral-code.html').read_text()
article_version = hashlib.sha256((HERE / 'docs/article.css').read_bytes()).hexdigest()[:12]
(HERE / 'docs/referral-code.html').write_text(article.format(
    stylesheet=stylesheet, analytics=analytics, version=article_version,
    masthead=masthead.replace('href="referral-code.html"', 'href="referral-code.html" aria-current="page"'),
    footer=footer))

(HERE / 'docs/readme.html').write_text(f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>SkyBench · Full report and methodology</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="canonical" href="https://0xtigerclaw.github.io/skybench/readme.html">
<meta name="description" content="How SkyBench scores computer-use agents on fictional job applications. Compare results, inspect the runs and test your own agent.">
<link rel="icon" href="mark.svg">
{stylesheet}
{analytics}
<link rel="stylesheet" href="report.css">
</head><body>{masthead}
<main>
<div class="hero report" id="skybench"><div class="wrap">
<a href="index.html#leaderboard">← Back to leaderboard</a>
<h1>Benchmark report<span>.</span></h1>
<p>SkyBench · December 2026</p>
</div></div>
<div class="wrap paper">
<nav aria-label="Report contents" class="toc"><strong>On this page</strong>{"".join(nav)}</nav>
<details class="contents"><summary>On this page <svg><use href="#down"/></svg></summary>{"".join(nav)}</details>
<article>
{chr(10).join(out)}
</article></div></main>{footer}''')

if 'run_log' in globals():
    import runpy
    share = runpy.run_path(str(HERE / 'cloud/shares.py'))['publish']
    share(boards, masthead, stylesheet, analytics, footer)

    (HERE / 'docs/runs.html').write_text(f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>SkyBench · Individual runs</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="canonical" href="https://0xtigerclaw.github.io/skybench/runs.html">
<link rel="icon" href="mark.svg">
{stylesheet}
{analytics}
</head><body>{masthead}
<main class="wrap runlog">
<a class="textlink" href="index.html#leaderboard">← Back to leaderboard</a>
<h1>Individual runs<span>.</span></h1>
<p>Choose a seed to see the original run record on GitHub.</p>
{run_log}
</main>{footer}''')
