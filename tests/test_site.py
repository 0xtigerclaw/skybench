"""Check the leaderboard as delivered, before any browser scripts run."""
import hashlib
import json
import re
import subprocess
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
        sections_expected = [('mac','mac',boards['mac']), ('mac','communityMac',boards['communityMac'][:]),
                             ('linux','linux',boards['linux'])]
        additions = {}
        for g in boards.get('community', []):
            if g['challenge'] == 'job-application':
                additions.setdefault(g['platform'], []).append(g)
        sections_expected[1][2].extend(additions.pop('macOS', []))
        for os, setups in additions.items():
            sections_expected.append(({'Linux':'linux','Windows':'windows'}.get(os,'other'), 'community', setups))
        groups = [g for _, _, setups in sections_expected
                  for g in sorted(setups, key=lambda g: -g['full']/g['n'])]
        self.assertIn(f"{len(groups)} setups  ·  {sum(g['n'] for g in groups)} runs", page)
        scores = page.split('<table id="scores">')[1].split('</table>')[0]
        rows = re.split(r'<tr class="entry"[^>]*>', scores)[1:]
        self.assertIn('Freefall', scores)
        self.assertIn('OpenAI Skydive', scores)
        sections = re.findall(r'<tbody data-os="(\w+)"[^>]*>(.*?)</tbody>', scores, re.S)
        self.assertEqual([key for key, _ in sections], [os for os, _, _ in sections_expected])
        for (_, cohort, setups), (key, section) in zip(sections_expected, sections):
            if cohort == 'communityMac':
                self.assertIn('macOS · Community', section)
                self.assertEqual(section.count('class="num"></td>'), len(setups))
                self.assertIn('Moonwalk', section)
                self.assertIn('openSkydive', section)
            elif cohort != 'community':
                self.assertNotIn('Moonwalk', section)
                self.assertNotIn('openSkydive', section)
            runs = sum(group['n'] for group in setups)
            heading = section.split('</th>', 1)[0]
            self.assertIn('scope="rowgroup"', heading)
            if key != 'other':
                self.assertIn({'mac':'macOS','linux':'Linux','windows':'Windows'}[key], heading)
                self.assertIn(f'href="#{key}-icon"', heading)
                self.assertIn(f'id="{key}-icon"', page)
                self.assertRegex(page, f'<button id="{key}"[^>]*><svg[^>]*><use href="#{key}-icon"')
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

    def test_openskydive_links_and_subcent_cost(self):
        page = (DOCS / 'index.html').read_text()
        log = (DOCS / 'runs.html').read_text()
        results = (DOCS.parent / 'RESULTS.md').read_text()
        anchor = 'communitymac-openskydive-qwen4-35b'
        row, = [r.split('</tr>')[0] for r in page.split('<tr class="entry">') if 'runs.html#' + anchor in r]
        article = log.split(f'<article id="{anchor}">')[1].split('</article>')[0]
        for repo in ('openSkydive', 'nullius'):
            url = 'https://github.com/ThinkFlowLab/' + repo
            self.assertIn(f'href="{url}"', row)
            self.assertIn(f'href="{url}"', article)
            self.assertIn(f']({url})', results)
        for value in ('Qwen4 35B', '3/3', '45/45', '36 s', '$0.0052'):
            self.assertIn(value, row)
        for value in ('$0.0073', '$0.0043', '$0.0040', '$0.0157 total model cost'):
            self.assertIn(value, article)
        self.assertEqual(article.count('results/community/openskydive-'), 3)
        self.assertNotIn('Moonwalk', article)

    def test_fasty_versions_have_distinct_runs_and_hub_ids(self):
        import skybench
        from hub.records import batches
        data = json.loads((DOCS / 'data.js').read_text().split(' = ', 1)[1].rstrip(';\n'))
        setups = [g for g in data['communityMac'] if g['key'] == 'fasty']
        self.assertEqual(len(setups), 2)
        site = (DOCS / 'index.html').read_text().split('id="community-mac">')[1].split('</tbody>')[0]
        log = (DOCS / 'runs.html').read_text()
        hub = {base['agent_version']: (base['setup_id'], [path for path, _ in runs])
               for base, runs in batches(DOCS.parent, data, skybench) if base['agent'] == 'Fasty'}
        self.assertEqual(len({uid for uid, _ in hub.values()}), 2)
        for version, seconds, price in [('1.0.3', 29, '$0.1152'), ('1.0.4', 14, '$0.0695')]:
            group, = [g for g in setups if g['version'] == version]
            self.assertEqual([r['file'] for r in group['attempts']], hub[version][1])
            anchor = 'communitymac-fasty-gpt-6-1-terra-' + version.replace('.', '-')
            row = site.split('runs.html#' + anchor + '"')[1].split('</tr>')[0]
            for value in (version, 'GPT-6.1 Terra', '3/3', '45/45', f'{seconds} s', price):
                self.assertIn(value, row)
            article = log.split(f'<article id="{anchor}">')[1].split('</article>')[0]
            self.assertIn('regular Safari profile', article)
            self.assertEqual(article.count('results/community/fasty-'), 3)

    def test_research_links_and_evidence(self):
        for name in ('index.html', 'readme.html', 'runs.html'):
            page = (DOCS / name).read_text()
            self.assertIn('href="referral-code.html"', page)
        article = (DOCS / 'referral-code.html').read_text()
        for anchor in re.findall(r'href="#([^"]+)"', article):
            self.assertIn(f'id="{anchor}"', article)
        digest = hashlib.sha256((DOCS / 'article.css').read_bytes()).hexdigest()[:12]
        self.assertIn(f'"article.css?v={digest}"', article)
        run, = re.findall(r'/blob/[0-9a-f]{40}/(results/[^"]+\.json)', article)
        saved = json.loads((DOCS.parent / run).read_text())['answer']
        self.assertIn(f"<dd>{saved['years_full_time']} years</dd>", article)
        self.assertIn(f"<dd>{saved['referral_code']}</dd>", article)

    def test_interactive_comparison(self):
        subprocess.run(['node', str(Path(__file__).with_name('comparison.cjs'))], check=True)

    def test_deskmage_holdout_is_separate_from_the_public_batch(self):
        home = (DOCS / 'index.html').read_text()
        holdout = home.split('id="deskmage-holdout"', 1)[1].split('</section>', 1)[0]
        self.assertIn('href="deskmage-50.html"', holdout)
        report = (DOCS / 'deskmage-50.html').read_text()
        for value in ('47/50', '747/750', '4.44 s', 'Independently graded by SkyBench'):
            self.assertIn(value, report)
            self.assertIn(value, holdout)
        self.assertEqual(re.findall(r'<b>(\d+)/10</b>', report), ['10','10','7','10','10'])
        self.assertIn('href="deskmage-50.png" download', report)
        image = (DOCS / 'deskmage-50.png').read_bytes()
        self.assertEqual(image[16:24], (1200).to_bytes(4,'big') + (630).to_bytes(4,'big'))
        boards = json.loads((DOCS / 'data.js').read_text().split(' = ', 1)[1].rstrip(';\n'))
        public, = [r for r in boards['community'] if r['share'] == 'pr-11-deskmage-2']
        self.assertEqual((public['full'], public['n'], public['median']), (3, 3, 4.43))

    def test_browser_assets_match_the_release(self):
        page = (DOCS / 'index.html').read_text()
        for name in ('board.js', 'data.js', 'site.css', 'comparison.css'):
            digest = hashlib.sha256((DOCS / name).read_bytes()).hexdigest()[:12]
            self.assertIn(f'"{name}?v={digest}"', page)
