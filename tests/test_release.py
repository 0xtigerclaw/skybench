"""Exercise the merge gate, leaderboard snapshot and one-time announcement offline."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from cloud import release, community, shares

ROOT = Path(__file__).resolve().parents[1]


class CommunityRelease(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT/'docs/data.js').read_text().split(' = ',1)[1].rstrip(';\n'))
        self.files = sorted(str(p.relative_to(ROOT)) for p in (ROOT/'results/community').glob('fasty-*.json')
                            if json.loads(p.read_text())['agent_version'] in ('1.0.3', '1.0.4'))  # PR #6
        self.rows = list(community.batches(ROOT, 6, self.files, {'fasty':'Fasty'}, {}))

    def test_merged_main_only(self):
        pr = dict(number=8, merged_at='2026-12-29', merge_commit_sha='abc',
                  base=dict(ref='main', repo=dict(full_name=release.REPO)))
        with patch.object(release, 'api', return_value=[pr]):
            self.assertEqual(release.identify('abc'),8)
            self.assertIsNone(release.identify('different'))
            pr['merged_at'] = None
            self.assertIsNone(release.identify('abc'))
        with patch.object(release,'added') as added:
            release.prepare(6, False)
            release.prepare(None, False)
            added.assert_not_called()

    def test_multiple_setups_and_incomplete_batches(self):
        self.assertEqual([g['median'] for g in self.rows],[28.84,13.82])
        self.assertEqual(len({g['share'] for g in self.rows}),2)
        with self.assertRaises(ValueError):
            list(community.batches(ROOT, 9, self.files[:-1], {}, {}))
        with self.assertRaises(ValueError):
            list(community.batches(ROOT, 9, ['results/community/../runs.csv'], {}, {}))

    def test_new_platform_unknown_model_and_failed_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root/'results/community').mkdir(parents=True)
            files=[]
            for p in (ROOT/'results/community').glob('moonwalk-*.json'):
                record=json.loads(p.read_text())
                if 'sonnet' not in record['model']:
                    continue
                record.update(agent='new-agent',agent_version='1<&',model='<example>',billing='unknown')
                record['machine']['os']='Windows'
                target=root/'results/community'/p.name
                target.write_text(json.dumps(record))
                files.append(str(target.relative_to(root)))
            row, = community.batches(root, 8, files, {}, {})
            self.assertEqual(row['full'],2)
            self.assertEqual(shares.cost_per_success(row),'Unknown')
            self.data['community']=[row]
            markup=shares.card(self.data,shares.automatic(row),row)
            self.assertIn('&lt;example&gt;',markup)
            self.assertIn('OpenAI Skydive',markup)
            self.assertNotIn('<example>',markup)
            ET.fromstring(shares.badge(shares.automatic(row),row))

    def test_each_challenge_has_a_distinct_result(self):
        challenges = {p.parent.name for p in (ROOT/'challenges').glob('*/challenge.json')}
        self.assertEqual(set(community.TASKS), challenges)
        rows = [dict(self.rows[0], challenge=key, task=title, share=f'pr-8-example-{i}', pr=8)
                for i, (key, title) in enumerate(community.TASKS.items(), 1)]
        self.data['community'] = rows
        comment = release.message(8, 'example', rows)
        for g in rows:
            self.assertIn(g['task'], comment)
            self.assertIn(g['task'], shares.automatic(g)['badge'])
            if g['challenge'] != 'job-application':
                task, reference = shares.leaderboard(self.data, g).split('<div class="reference">')
                self.assertEqual(task.count('<div class="score'), 1)
                self.assertNotIn('OpenAI Skydive', task)
                self.assertIn('OpenAI Skydive', reference)
                self.assertNotIn('focus', reference)

    def test_featured_result_survives_faster_version(self):
        row = dict(self.rows[0],pr=20,full=0)
        self.data['community']=[row]
        card = shares.leaderboard(self.data, row)
        self.assertLessEqual(card.count('<div class="score'),7)
        self.assertEqual(card.count('Fasty'),1)
        self.assertIn('OpenAI Skydive', card)
        self.assertEqual(card.count('class="score focus"'),1)
        self.assertIn('0/3',card)
        self.assertIn('N/A',card)

    def test_personal_agent_disclosures(self):
        rows = []
        for version, stage in [('f0701cd', 'M1 original'), ('17b75fa', 'M2 retest')]:
            g = dict(self.rows[0], pr=13, key='personal-agent-os', version=version,
                     total=None, billing='subscription')
            community.describe_personal_agent(g)
            rows.append(g)
            spec = shares.automatic(g)
            self.assertIn('headless Chrome', spec['conditions'])
            self.assertIn('seeds on an M2', spec['conditions'])
            self.assertIn('sets dates and dropdowns directly', spec['conditions'])
            card = shares.card(self.data, spec, g)
            self.assertIn(stage, card)
            self.assertIn('Typed dates' if version=='f0701cd' else 'Direct date and dropdown entry', card)
            self.assertIn('Plan + API', card)
            self.assertIn('Opus 5.5 + 5.6 · Jev 1.16', card)
            self.assertNotIn('FastDesk wrote fields', card)
        message = release.message(13, 'example', rows)
        self.assertIn('Hardware and code changed together', message)
        self.assertIn('M2 retest', message)
        self.assertIn('M1 original', message)

    def test_stale_public_file_blocks_outreach(self):
        with patch.object(release,'live',side_effect=lambda name: not name.endswith('.png')), \
             patch.object(release,'announce') as announce:
            with self.assertRaisesRegex(RuntimeError,'png'):
                release.notify(6, self.rows, attempts=1)
            announce.assert_not_called()

    def test_announcement_requires_published_pr_and_exact_file_list(self):
        with patch.object(release, 'notify') as notify, patch.object(release, 'added') as added:
            for n in (0, 2, 3, 6):
                with self.assertRaises(ValueError):
                    release.verify_submission(n)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/'77.json'
                path.write_text(json.dumps(self.files))
                with patch.object(release, 'manifest', return_value=path), patch.object(release, 'published', return_value=self.rows):
                    added.return_value = self.files[:-1]
                    with self.assertRaises(ValueError):
                        release.verify_submission(77)
                    notify.assert_not_called()
                    added.return_value = self.files
                    release.verify_submission(77)
                    notify.assert_called_once_with(77, self.rows, repos=[])

    def test_retries_post_just_once(self):
        comments=[]
        def api(path, payload=None, paginate=False):
            if path.startswith('pulls/'):
                return {'user':{'login':'example'}}
            if payload:
                comments.append(dict(**payload, user={'login':'github-actions[bot]'},html_url='https://github.com/'))
                return comments[-1]
            return comments
        with patch.object(release,'api',side_effect=api), patch.object(release,'live',return_value=True):
            release.notify(6,self.rows)
            release.notify(6,self.rows)
        self.assertEqual(len(comments),1)
        for g in self.rows:
            self.assertIn(g['share']+'.html',comments[0]['body'])

    def test_magic_cursor_estimates(self):
        expected = {
            'Hermes · Auto': ([0.23, 0.25, 0.21], '$0.23'),
            'Claude Code · Take over': ([0.37, 0.33, 0.37], '$0.36'),
            'Claude Code · Auto': ([0.56, 0.56, 0.58], '$0.57'),
        }
        groups = [g for g in self.data['community'] if g['pr'] == 8]
        self.assertCountEqual([g['controller'] for g in groups], expected.keys())
        for g in groups:
            costs, price = expected[g['controller']]
            attempts = g['attempts']
            self.assertEqual([r['seed'] for r in attempts], [2, 4, 5])
            self.assertEqual([r['estimated_cost_usd'] for r in attempts], costs)
            self.assertTrue(all(r['cost_usd'] == '' for r in attempts))
            self.assertIsNone(g['total'])
            self.assertAlmostEqual(g['estimated_cost_per_success_usd'], sum(costs)/3)
            self.assertIsNone(community.skybench.estimated_cost(attempts[0]['file'], 0))
            self.assertIsNone(community.skybench.estimate_per_success(attempts + [{}], 3))
            self.assertIsNone(community.skybench.estimate_per_success(attempts, 0))
            slug = g['share']
            self.assertIn(price+' Estimated', shares.card(self.data, shares.automatic(g), g))
            self.assertIn(price+' Estimated', (ROOT/'docs'/f'{slug}.html').read_text())
            self.assertIn('Estimated '+price, (ROOT/'docs'/f'{slug}-badge.svg').read_text())
            self.assertIn(price+'<small>Estimated</small>', (ROOT/'docs/index.html').read_text())
            self.assertIn(price+' [Estimated]', (ROOT/'RESULTS.md').read_text())

    def test_published_automatic_pages(self):
        for g in self.data.get('community', []):
            slug=g['share']
            page=(ROOT/'docs'/f'{slug}.html').read_text()
            if g['pr']==5 and g['key']=='fastdesk':
                disclosure='Direct DOM form filling'
                for target in (page, (ROOT/'docs/index.html').read_text(), (ROOT/'docs/runs.html').read_text(),
                               shares.card(self.data,shares.automatic(g),g),release.message(5,'example',[g])):
                    self.assertIn(disclosure,target)
                self.assertIn('two clicks and no keystrokes',page)
                self.assertIn('DeepSeek on a practice CV',page)
                self.assertEqual(g['model'],'Kimi K3.2 Flash')
            if g['pr']==8 and g['key']=='magic-cursor-apprentice':
                mode='Take over' if 'Haiku' in g['model'] else 'Auto'
                self.assertIn(mode,g['controller'])
                for file in (f'{slug}.html', 'index.html', 'runs.html'):
                    self.assertIn('href="https://magiccursor.in/apprentice"', (ROOT/'docs'/file).read_text())
                self.assertIn(g['controller'],page)
                self.assertIn(g['controller'],(ROOT/'docs/index.html').read_text())
                self.assertIn(g['controller'],release.message(8,'example',[g]))
            self.assertIn(f'runs.html#{slug}',page)
            self.assertIn(f'pull/{g["pr"]}"',page)
            self.assertIn(f"{g['median']:.2f} s",page)
            self.assertIn(f"{g['full']}/{g['n']}",page)
            self.assertIn(f'{slug}-badge.svg',page)
            png=(ROOT/'docs'/f'{slug}.png').read_bytes()
            self.assertEqual(struct.unpack('>II',png[16:24]),(1200,630))
            badge=ET.parse(ROOT/'docs'/f'{slug}-badge.svg').getroot()
            self.assertIn(f"{g['full']}/{g['n']} forms",badge.attrib['aria-label'])
            self.assertIn(f'href="{slug}.html"',(ROOT/'docs/runs.html').read_text())
            if g['challenge']=='job-application':
                self.assertIn(f'href="{slug}.html"',(ROOT/'docs/index.html').read_text())
