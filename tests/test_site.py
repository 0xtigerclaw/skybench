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
        groups = boards['mac'] + boards['communityMac'] + boards['linux']
        self.assertIn(f"{len(groups)} setups  ·  {sum(g['n'] for g in groups)} runs", page)
        scores = page.split('<table id="scores">')[1].split('</table>')[0]
        rows = scores.split('<tr class="entry">')[1:]
        self.assertIn('Freefall', scores)
        self.assertIn('OpenAI Skydive', scores)
        sections = re.findall(r'<tbody data-os="(\w+)"[^>]*>(.*?)</tbody>', scores, re.S)
        self.assertEqual([key for key, _ in sections], ['mac', 'mac', 'linux'])
        for cohort, (key, section) in zip(('mac', 'communityMac', 'linux'), sections):
            setups = boards[cohort]
            if cohort == 'communityMac':
                self.assertIn('macOS · Community', section)
                self.assertEqual(section.count('class="num"></td>'), len(setups))
                self.assertIn('Moonwalk', section)
            else:
                self.assertNotIn('Moonwalk', section)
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

    def test_moonwalk_community_runs(self):
        data = json.loads((DOCS / 'data.js').read_text().split(' = ', 1)[1].rstrip(';\n'))
        groups = {g['model']: g for g in data['communityMac'] if g['key'] == 'moonwalk'}
        for model, full, fields, seconds in [('GPT-6.2 Sol', 3, 45, 24), ('Claude Sonnet 5.6', 2, 30, 23)]:
            g = groups[model]
            self.assertEqual((g['full'], g['fields'], g['of'], g['seconds']), (full, fields, 45, seconds))
            self.assertIsNone(g['total'])
            self.assertEqual([r['seed'] for r in g['attempts']], [2, 4, 5])
            for run in g['attempts']:
                self.assertTrue(run['file'].startswith('results/community/'))
                self.assertTrue((DOCS.parent / run['file']).is_file())
        self.assertEqual(groups['Claude Sonnet 5.6']['attempts'][0]['outcome'], 'stopped')

    def test_browser_assets_match_the_release(self):
        page = (DOCS / 'index.html').read_text()
        for name in ('board.js', 'data.js', 'site.css'):
            digest = hashlib.sha256((DOCS / name).read_bytes()).hexdigest()[:12]
            self.assertIn(f'"{name}?v={digest}"', page)
