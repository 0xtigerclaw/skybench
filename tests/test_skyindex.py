"""Offline SkyIndex publication tests. No account, external request or live write."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cloud import release, skyindex as si


class SkyIndex(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'projects.js'
        self.initial = 'const projects = [\n  {"repo":"xyrod6/atlas","name":"Atlas","featured":true}\n];\n'
        self.path.write_text(self.initial)
        self.row = dict(key='sample', platform='Windows', where='hybrid', model='Qwen 4')
        self.meta = dict(full_name='Demo/Sample', stargazers_count=5, language='Swift')
        self.body = '- Agent repository: https://github.com/Demo/Sample'

    def test_match_repository_not_a_similar_name(self):
        with patch.object(si, 'public_repo') as lookup:
            links = si.sync(self.path, 15, [dict(self.row, key='atlas')],
                            '[Atlas](https://github.com/XYROD6/Atlas) [docs](https://github.com/xyrod6/atlas/tree/main)')
            self.assertEqual(links, ['xyrod6/atlas'])
            self.assertEqual(self.path.read_text(), self.initial)
            lookup.assert_not_called()

    def test_different_versions_one_entry_and_rerun_preserves_metadata(self):
        rows = [self.row, dict(self.row, platform='Linux', where='offline', model='Gemma 4')]
        with patch.object(si, 'public_repo', return_value=self.meta) as lookup:
            for _ in range(2):
                self.assertEqual(si.sync(self.path, 20, rows, self.body), ['Demo/Sample'])
            lookup.assert_called_once_with('demo/sample')
        previous, added = si.parse(self.path.read_text())
        self.assertTrue(previous['featured'])
        self.assertEqual(added['platforms'], ['Linux','Windows'])
        self.assertEqual(added['models'], 'Qwen 4, Gemma 4')
        self.assertEqual((added['any'],added['local'],added['featured']), ('Unknown','Yes',False))

    def test_explicit_aliases_and_multiple_agents(self):
        body = ('- Agent repository (sample): https://github.com/Demo/ActualName\n'
                '- Agent repository (atlas): https://github.com/xyrod6/atlas')
        with patch.object(si, 'public_repo', return_value=dict(self.meta,full_name='Demo/ActualName')):
            repos = si.sync(self.path, 25, [self.row,dict(self.row, key='atlas')], body)
        self.assertCountEqual(repos, ['xyrod6/atlas','Demo/ActualName'])
        self.assertEqual(si.parse(self.path.read_text())[-1]['local'], 'Unknown')

    def test_no_guessing(self):
        for body in ['private', 'https://github.com/other/model', 'https://github.com.evil.org/x/sample',
                     'https://github.com/x/sample/commit/foo', 'https://github.com/x/sample https://github.com/y/sample',
                     'Agent repository: private\nhttps://github.com/x/sample',
                     'Agent repository: https://github.com/../sample', '<!-- https://github.com/x/sample -->',
                     'Agent repository: https://github.com/x/sample?token=abc']:
            self.assertIsNone(si.candidate(body,'sample',True),body)
        with patch.object(si,'public_repo',return_value=None), patch('builtins.print'):
            self.assertEqual(si.sync(self.path, 22, [self.row], self.body), [])
        self.assertEqual(self.path.read_text(), self.initial)

    def test_pr_description_edited_after_merge_is_ignored(self):
        pr = dict(body=self.body,lastEditedAt='2027-01-03T08:20:00Z',mergedAt='2027-01-02T08:20:00Z')
        with patch.object(si.subprocess,'check_output',return_value=json.dumps(
                {'data':{'repository':{'pullRequest':pr}}})):
            self.assertEqual(si.pr_body(25), '')

    def test_no_untrusted_markup_in_readme(self):
        row = dict(self.row,model='bad | [link](example)',platform='<script>')
        data = si.project(self.meta, [row], 26)
        self.assertEqual(data['platforms'], [])
        self.assertEqual(data['models'], 'Unknown')
        with self.assertRaises(ValueError):
            si.link('xx/yy) [x](javascript:bad')

    def test_verified_link_once_per_agent(self):
        html = '<script defer src="projects.js?v=9abc"></script>'
        with patch.object(si, 'fetch', side_effect=[html, self.initial]) as fetch:
            si.wait_live(['xyrod6/atlas'], 1)
            self.assertEqual(fetch.call_args_list[0].args[0], si.SITE+'?query=xyrod6%2Fatlas')
            self.assertEqual(fetch.call_args_list[1].args[0], si.SITE+'projects.js?v=9abc')
        msg = release.message(15,'author',[],['xyrod6/atlas']*2)
        self.assertEqual(msg.count(si.link('xyrod6/atlas')),1)
        self.assertIn(release.marker(15),msg)
        self.assertIn('@0xsuperagent',msg)

    def test_stale_index_cannot_trigger_comment(self):
        with patch.object(release,'wait_live'), patch.object(release,'announce') as send, \
             patch.object(si,'fetch',side_effect=['src="projects.js?v=123"',self.initial]):
            with self.assertRaises(RuntimeError):
                release.notify(20,[],attempts=1,repos=['Demo/Sample'])
            send.assert_not_called()
