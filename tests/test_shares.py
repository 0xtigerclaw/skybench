"""Check every share destination against the published community submissions."""
import hashlib
import html
import json
import re
import runpy
import statistics
import struct
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

DOCS = Path(__file__).resolve().parents[1] / 'docs'
BASE = 'https://0xtigerclaw.github.io/skybench/'


class CommunityShares(unittest.TestCase):
    def test_oma_comparison(self):
        tools = runpy.run_path(str(DOCS.parent/'cloud/shares.py'))
        data = json.loads((DOCS/'data.js').read_text().split(' = ',1)[1].rstrip(';\n'))
        pair = tools['oma_pair'](data)
        medians = []
        for g in pair:
            self.assertEqual(sorted(a['seed'] for a in g['attempts']), [2,4,5])
            self.assertEqual((g['full'],g['fields'],g['of']), (3,45,45))
            medians.append(statistics.median(a['seconds'] for a in g['attempts']))
        ratio = f'{medians[0]/medians[1]:.2f}×'
        for g in pair:
            page = (DOCS/(g['share']+'.html')).read_text()
            card = tools['card'](data,tools['automatic'](g),g)
            for row, median in zip(pair, medians):
                self.assertIn('runs.html#'+row['anchor'], page)
                self.assertIn(f'{median:.2f} s', page)
                self.assertIn('oma-use '+row['version'],card)
            for text in (page,card):
                self.assertIn(ratio, text)
                self.assertIn('extra GPU load', text)
        readme = (DOCS.parent/'README.md').read_text()
        self.assertIn(ratio,readme)
        self.assertIn('(docs/skybench-community.png)',readme)
        self.assertEqual(struct.unpack('>II',(DOCS/'skybench-community.png').read_bytes()[16:24]), (1200,1350))

    def test_graphic_leaderboard(self):
        tools = runpy.run_path(str(DOCS.parent/'cloud/shares.py'))
        data = json.loads((DOCS/'data.js').read_text().split(' = ',1)[1].rstrip(';\n'))
        # Freeze the comparison at PR 7 so future submissions cannot reorder the fixture.
        data['community'] = [g for g in data.get('community', []) if g['pr'] == 7]
        for key, spec in tools['PAGES'].items():
            featured = tools['select'](data, key, spec)[0]
            markup = tools['leaderboard'](data, featured)
            rows = re.findall(r'<div class="score( focus)?">(.*?)</div>', markup, re.S)
            self.assertEqual(len(rows), 7)
            for agent in ('OpenAI Skydive','Freefall','Kalino','oma-use','Moonwalk','openSkydive','Fasty'):
                self.assertEqual(sum(agent in row for _,row in rows),1)
            self.assertIn('Linux', rows[0][1])
            self.assertIn('Local GPU†', rows[0][1])
            card = tools['card'](data,spec,featured)
            self.assertIn('dedicated RTX PRO 6000', card)
            self.assertIn('oma-use on Omarchy Linux', card)
            self.assertIn('macOS', rows[3][1])
            highlighted, = [row for focus, row in rows if focus]
            self.assertIn(featured['agent'], highlighted)
            self.assertIn(featured['model'], highlighted)
            self.assertIn(f"{featured['median']:.2f} s", highlighted)
            self.assertEqual([re.search(r'([0-9.]+) s</span>', row)[1] for _, row in rows],
                             ['9.22', '13.82', '23.89', '24.14', '35.70', '67.85', '71.31'])

    def test_oma_disclosure_stays_with_the_submitted_setup(self):
        data = json.loads((DOCS/'data.js').read_text().split(' = ',1)[1].rstrip(';\n'))
        rows = [g for g in data['community'] if g['pr']==7]
        self.assertEqual(len(rows), 4)
        for g in rows:
            self.assertEqual(g['platform'], 'Linux')
            page = (DOCS/(g['share']+'.html')).read_text()
            self.assertIn('Both machines ran Omarchy', page)
            self.assertIn('dedicated RTX PRO 6000', page)
            self.assertIn('do not isolate the effect of Omarchy', page)
            intent = html.unescape(re.search('href="(https://twitter.com/intent/tweet[^"]+)"',page)[1])
            self.assertLessEqual(len(parse_qs(urlsplit(intent).query)['text'][0])+24,280)

    def test_pages_badges_and_share_intents(self):
        board = (DOCS/'index.html').read_text()
        log = (DOCS/'runs.html').read_text()
        data = json.loads((DOCS/'data.js').read_text().split(' = ',1)[1].rstrip(';\n'))
        for key, number in [('fasty',6), ('moonwalk',2), ('openskydive',3)]:
            with self.subTest(agent=key):
                file = key + '.html'
                page = (DOCS/file).read_text()
                self.assertIn(f'href="{file}"', board)
                self.assertIn(f'href="{file}"', log)
                self.assertIn(f'href="https://github.com/0xtigerclaw/skybench/pull/{number}"', page)
                version = hashlib.sha256((DOCS/f'{key}.png').read_bytes()).hexdigest()[:12]
                self.assertIn(f'src="{key}.png?v={version}"',page)
                self.assertIn(f'href="{key}.png?v={version}" download=',page)
                for meta in ('property="og:image"', 'name="twitter:image"'):
                    self.assertIn(f'{meta} content="{BASE}{key}.png?v={version}"',page)
                self.assertEqual(struct.unpack('>II',(DOCS/f'{key}.png').read_bytes()[16:24]), (1200,630))
                badge = ET.parse(DOCS/f'{key}-badge.svg').getroot()
                self.assertIn('3/3 forms',badge.attrib['aria-label'])
                self.assertIn(f']({BASE}{key}-badge.svg)]({BASE}{file}?utm_source=github',page)
                intent = html.unescape(re.search('href="(https://twitter.com/intent/tweet[^"]+)"',page)[1])
                params = parse_qs(urlsplit(intent).query)
                self.assertTrue(params['url'][0].startswith(BASE+file+'?utm_source=x'))
                self.assertLessEqual(len(params['text'][0])+24,280)
                rows = re.findall(r'<tr><th scope="row">(.*?)</tr>', page, re.S)
                groups = [g for g in data['communityMac'] if g['key']==key]
                self.assertEqual(len(rows),len(groups))
                for row in rows:
                    anchor = re.search('runs.html#([^"]+)',row)[1]
                    article = log.split(f'<article id="{anchor}">')[1].split('</article>')[0]
                    g, = [g for g in groups if g['attempts'][0]['file'] in article]
                    median = statistics.median(a['seconds'] for a in g['attempts'])
                    self.assertIn(f"{median:.2f} s",row)
                    self.assertIn(f"{g['full']}/{g['n']}",row)
                    self.assertIn(f"{g['fields']}/{g['of']}",row)
                    self.assertIn('Plan' if g['total'] is None else f"${g['total']/g['full']:.4f}",row)
