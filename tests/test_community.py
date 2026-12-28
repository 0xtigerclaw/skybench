"""Exercise the contribution workflow using only temporary fictional records."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import skybench as sb
from hub.records import batches


class CommunityResults(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / 'community'
        self.folder.mkdir()
        results = patch.object(sb, 'RESULTS', self.folder.parent)
        results.start()
        self.addCleanup(results.stop)

    def record(self, seed, platform='Linux', fail=False):
        info, make, _, digest = sb.load('job-application')
        answer = None if fail else make(seed)[1]
        checks = sb.grade(make(seed)[1], answer)
        run = dict(format=sb.FORMAT, challenge='job-application', challenge_sha256=digest,
                   seed=seed, agent='example', agent_version='1', model='demo',
                   runs_where='cloud', billing='api', cost={'from': 'agent report', 'usd': 0.10},
                   machine={'os': platform, 'arch': 'arm64'}, limit_seconds=info['limit_seconds'],
                   max_steps=info['max_steps'], outcome='timeout' if fail else 'submitted',
                   seconds=info['limit_seconds'] if fail else 10, answer=answer, checks=checks,
                   score=sb.score(checks), passed=all(checks.values()), events=[], helped=0)
        path = self.folder / f'{platform}-{seed}.json'
        path.write_text(json.dumps(run))
        return path

    def test_failures_count_and_platforms_stay_separate(self):
        for platform in ('Linux', 'macOS'):
            for seed in (2, 4, 5):
                self.record(seed, platform, fail=seed == 5)
        table = sb.table()
        self.assertEqual(table.count('| 2/3 |'), 2)
        self.assertEqual(table.count('$0.1500'), 2)

    def test_hub_finds_new_agents_without_a_website_entry(self):
        for platform in ('Linux', 'macOS'):
            for seed in (2, 4, 5):
                self.record(seed, platform, fail=seed == 5)
        root = self.folder.parent
        (root / 'results').mkdir()
        self.folder.rename(root / 'results' / 'community')
        groups = list(batches(root, {'communityMac': []}, sb))
        self.assertEqual({g['platform'] for g, _ in groups}, {'Linux', 'macOS'})
        self.assertEqual(len({g['setup_id'] for g, _ in groups}), 2)
        for g, items in groups:
            self.assertEqual((g['agent'], g['cohort']), ('example', 'community'))
            self.assertEqual([r['passed'] for _, r in items], [True, True, False])

    def test_incomplete_or_practice_sets_fail(self):
        self.record(2)
        self.record(4)
        with self.assertRaisesRegex(ValueError, 'seeds 2, 4 and 5'):
            sb.table()
        self.record(1)
        with self.assertRaisesRegex(ValueError, 'seeds 2, 4 and 5'):
            sb.table()

    def test_duplicate_and_nested_files_do_not_count(self):
        path = self.record(2)
        (self.folder / 'copy.json').write_text(path.read_text())
        with self.assertRaisesRegex(ValueError, 'duplicates'):
            sb.table()
        nested = self.folder / 'nested'
        nested.mkdir()
        path.rename(nested / path.name)
        with self.assertRaisesRegex(ValueError, 'directly'):
            sb.table()
