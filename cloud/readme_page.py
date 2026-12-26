"""Turns README.md into docs/readme.html, a page to read it on. Handles only the Markdown that README uses.
Usage: python3 cloud/readme_page.py"""
import html, re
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
    return (f'<div class="scroll" tabindex="0"><table class="{kind}"><thead><tr>' + ''.join(f'<th scope="col">{inline(c)}</th>' for c in head) + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(cell(c, h) for c, h in zip(r, head)) + '</tr>' for r in body) + '</tbody></table></div>')


out, nav, lines, i = [], ['<a href="index.html"><strong>Explore the results</strong></a>', '<a href="https://github.com/0xtigerclaw/skybench">SkyBench on GitHub</a>'], (HERE / 'README.md').read_text().splitlines(), 0
while i < len(lines):
    s = lines[i]
    if not s.strip() or s.startswith(('<!--', '**Contents:**', '[**Explore the results**]')): i += 1; continue
    if s.startswith('```'):
        end = lines.index('```', i + 1); out.append(f'<pre tabindex="0"><code>{html.escape(chr(10).join(lines[i + 1:end]))}</code></pre>'); i = end + 1; continue
    if m := re.match(r'(#+) (.*)', s):
        n, text = len(m[1]), m[2]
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

STYLE = '''
:root{color-scheme:light dark;--bg:light-dark(#ffe3dc,#1c1512);--ink:light-dark(#1a1817,#f6e9e4);--soft:light-dark(#5f4d48,#c5aea6);--teal:light-dark(#0d7680,#4fb9c3);--claret:light-dark(#990f3d,#ff7d9f);--paper:light-dark(#fff6f2,#2a201c);--line:light-dark(#d9b5ab,#4d3b35)}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:20px}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 "Libre Franklin",system-ui,sans-serif}
.page{max-width:1200px;margin:auto;padding:clamp(24px,4vw,56px) max(4vw,16px);display:grid;grid-template-columns:200px minmax(0,1fr);gap:56px}
nav{position:sticky;top:28px;align-self:start;display:grid;gap:9px;font-size:15px;line-height:1.35}
nav a{color:var(--soft);text-decoration:none}nav a:hover{color:var(--teal);text-decoration:underline}
h1{font-size:clamp(38px,6vw,60px);line-height:1;font-weight:800;margin:0 0 18px}h1+p{font-size:clamp(20px,2.4vw,25px);line-height:1.35}
h2{font-size:clamp(25px,3vw,33px);line-height:1.15;font-weight:800;margin:60px 0 14px;padding-top:18px;border-top:3px solid var(--ink)}
h3{font-size:21px;line-height:1.25;font-weight:800;margin:36px 0 8px}
p,ul,ol{max-width:68ch;margin:0 0 16px}ul,ol{padding-left:1.3em}li{margin-bottom:9px}
a{color:var(--teal);text-underline-offset:3px}:focus-visible{outline:2px solid var(--teal);outline-offset:3px}
code{font:.88em ui-monospace,Menlo,monospace;background:var(--paper);padding:.1em .3em;overflow-wrap:anywhere}
pre{background:var(--paper);border:1px solid var(--line);padding:14px 16px;overflow-x:auto;margin:0 0 20px}pre code{padding:0;background:none;overflow-wrap:normal}
.scroll{overflow-x:auto;margin:0 0 20px}table{border-collapse:collapse;width:100%;font-size:16px;line-height:1.4}
th{text-align:left;font-size:14px;font-weight:600;color:var(--soft);vertical-align:bottom}th,td{padding:10px 18px 10px 0;border-bottom:1px solid var(--line)}td{vertical-align:top}
.data{min-width:700px;font-variant-numeric:tabular-nums}.data td:nth-child(n+3),.data th:nth-child(n+3){text-align:right;white-space:nowrap}
.data td{vertical-align:middle}.full{white-space:nowrap}.full b{display:inline-block;width:4.8em}.pips{display:inline-flex;gap:3px}
.pips i{width:11px;height:11px;background:var(--teal)}.pips .x{background:none;box-shadow:inset 0 0 0 1.5px var(--claret)}
.text{min-width:560px}.text td:first-child{font-weight:600}.text td:first-child code{white-space:nowrap}
.skills{min-width:820px;font-size:15px;font-variant-numeric:tabular-nums}.skills th{font-size:13px;line-height:1.25}.skills th,.skills td{padding-right:12px}
details{display:none}.data td:first-child,.data th:first-child,.skills td:first-child,.skills th:first-child{position:sticky;left:0;background:var(--bg)}
@media(max-width:1080px){.page{grid-template-columns:minmax(0,1fr);gap:28px}nav{position:static;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));order:-1;border-bottom:1px solid var(--line);padding-bottom:18px}}
@media(max-width:640px){nav{display:none}details{display:block;order:-1;border-block:1px solid var(--line)}summary{padding:12px 0;font-weight:600;cursor:pointer}details a{display:block;padding:9px 0;color:var(--soft)}
table{font-size:15px}.data{min-width:440px}.data td:first-child,.data th:first-child,.skills td:first-child,.skills th:first-child{width:8.4em;min-width:8.4em;max-width:8.4em;overflow-wrap:anywhere}
.text{min-width:0}.text,.text tbody,.text tr,.text td{display:block}.text thead{display:none}.text tr{padding:12px 0;border-bottom:1px solid var(--line)}.text td{border:0;padding:2px 0}.text td:first-child code{white-space:normal}
.pips{display:none}.full b{width:auto}th,td{padding-right:12px}}
@media print{nav,details{display:none}.page{display:block}}'''
(HERE / 'docs/readme.html').write_text(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>SkyBench | Full report and methodology</title><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="canonical" href="https://0xtigerclaw.github.io/skybench/readme.html">
<meta name="description" content="How SkyBench scores computer-use agents on fictional job applications. Compare results, inspect the runs and test your own agent.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400;600;800&display=swap">
<style>{STYLE}</style></head><body><div class="page"><nav aria-label="Contents">{"".join(nav)}</nav><details><summary>Contents</summary>{"".join(nav)}</details><main>
{chr(10).join(out)}
</main></div></body></html>
''')
