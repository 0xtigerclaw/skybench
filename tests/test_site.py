"""Check the leaderboard as delivered, before any browser scripts run."""
import hashlib
import json
import re
import unittest
from pathlib import Path
from urllib.parse import unquote

DOCS = Path(__file__).resolve().parents[1] / 'docs'


class PublishedBoard(unittest.TestCase):
    def test_default_results_and_run_links_are_in_html(self):
        page = (DOCS / 'index.html').read_text()
        data = (DOCS / 'data.js').read_text().split(' = ', 1)[1].rstrip(';\n')
        boards = json.loads(data)
        log = (DOCS / 'runs.html').read_text()
        report_only = {'Kimi K3.1 Pro', 'GLM 5.4', 'GPT-6 Luna', 'DeepSeek V4.1 Flash'}
        omitted = [g for g in boards['mac'] if g['key'] == 'freefall' and g['model'] in report_only]
        self.assertEqual(len(omitted), 4)
        for group in omitted:
            for run in group['attempts']:
                self.assertIn(run['file'], log)
        boards['mac'] = [g for g in boards['mac'] if g not in omitted]
        groups = boards['mac'] + boards['linux']
        self.assertIn(f"{len(groups)} setups  ·  {sum(g['n'] for g in groups)} runs", page)
        scores = page.split('<table id="scores">')[1].split('</table>')[0]
        rows = scores.split('<tr class="entry">')[1:]
        self.assertIn('Freefall', scores)
        self.assertIn('OpenAI Skydive', scores)
        sections = re.findall(r'<tbody data-os="(.*?)">(.*?)</tbody>', scores, re.S)
        self.assertEqual([key for key, _ in sections], ['mac', 'linux'])
        for key, section in sections:
            setups = boards[key]
            runs = sum(group['n'] for group in setups)
            heading = section.split('</th>', 1)[0]
            self.assertIn('scope="rowgroup"', heading)
            self.assertIn('macOS' if key == 'mac' else 'Linux', heading)
            self.assertIn(f'{len(setups)} setups · {runs} runs', heading)
            self.assertEqual(section.count('class="entry"'), len(setups))
        self.assertNotIn('class="attempt"', scores)
        self.assertEqual(len(rows), len(groups))
        for row, group in zip(rows, groups):
            self.assertIn(f"<small>{group['full']}/{group['n']}</small>", row)
            anchor = re.search(r'href="runs.html#([^"]+)"', row)[1]
            article = log.split(f'<article id="{anchor}">')[1].split('</article>')[0]
            links = re.findall(r'href="[^"]+/blob/main/([^"]+)"', article)
            self.assertEqual([unquote(link) for link in links],
                             [run['file'] for run in group['attempts']])

    def test_browser_assets_match_the_release(self):
        page = (DOCS / 'index.html').read_text()
        for name in ('board.js', 'data.js', 'site.css'):
            digest = hashlib.sha256((DOCS / name).read_bytes()).hexdigest()[:12]
            self.assertIn(f'"{name}?v={digest}"', page)
