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
        groups = json.loads(data)['linux']
        scores = page.split('<table id="scores">')[1].split('</table>')[0]
        rows = scores.split('<tr class="entry">')[1:]
        self.assertTrue(rows)
        self.assertEqual(len(rows), len(groups))
        for row, group in zip(rows, groups):
            self.assertIn(f"<small>{group['full']}/{group['n']}</small>", row)
            links = re.findall(r'href="[^"]+/blob/main/([^"]+)"', row)
            self.assertEqual([unquote(link) for link in links],
                             [run['file'] for run in group['attempts']])

    def test_browser_assets_match_the_release(self):
        page = (DOCS / 'index.html').read_text()
        for name in ('board.js', 'data.js', 'site.css'):
            digest = hashlib.sha256((DOCS / name).read_bytes()).hexdigest()[:12]
            self.assertIn(f'"{name}?v={digest}"', page)
