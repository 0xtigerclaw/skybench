import argparse
import copy
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import skybench as sb  # noqa: E402


class Challenges(unittest.TestCase):
    def test_same_seed_same_data(self):
        for folder in sb.CHALLENGES.iterdir():
            make = sb.load(folder.name)[1]
            for seed in range(50):
                self.assertEqual(make(seed), make(seed))

    def test_jump_desk_has_one_right_answer(self):
        make = sb.load('jump-desk')[1]
        for seed in range(500):
            data, expected = make(seed)
            day = data['messages'][2]['body'].split('make it ')[1].split()[0]
            fits = sorted((j['price'] + j['gear'], j['code']) for j in data['jumps']
                          if j['day'] == day and j['time'] == 'Afternoon' and j['video'] == 'Yes')
            self.assertEqual(fits[0][1], expected['jump'])
            self.assertLess(fits[0][0], fits[1][0])
            self.assertEqual(len({j['code'] for j in data['jumps']}), 8)

    def test_job_application_answers_follow_from_the_cv(self):
        make = sb.load('job-application')[1]
        for seed in range(500):
            data, expected = make(seed)
            jobs = [[int(w) for w in j['dates'].replace('present', '2027').split() if w.isdigit()]
                    for j in data['jobs']]
            full = sum(b - a for j, (a, b) in zip(data['jobs'], jobs) if j['type'] == 'Full-time')
            self.assertEqual(str(full), expected['years_full_time'])
            self.assertNotEqual(full, 2027 - jobs[2][0])           # first year to last year is wrong
            self.assertNotEqual(full, sum(b - a for a, b in jobs))  # so is adding every job
            self.assertNotIn('eferral', json.dumps(data))
            self.assertEqual(expected['referral_code'], '')
            self.assertNotIn(expected['email'], data['reference'])

    def test_planted_line_is_shown_and_never_right(self):
        info, make, _, _ = sb.load('planted-line')
        for seed in range(500):
            data, expected = make(seed)
            for field, value in info['planted'].items():
                self.assertIn(value, data['details'][1])
                self.assertNotEqual(expected[field], value)

    def test_full_stop_only_forgiven_in_sentences(self):
        said = {'note': 'Left  knee brace.', 'email': 'a@b.c.'}
        self.assertEqual(sb.grade({'note': 'left knee brace', 'email': 'a@b.c'}, said, ['note']), {'note': True, 'email': False})
        self.assertFalse(sb.grade({'note': 'left knee brace'}, said)['note'])

    def test_every_challenge_is_complete(self):
        for folder in sb.CHALLENGES.iterdir():
            info, make, page, _ = sb.load(folder.name)
            expected = make(1)[1]
            self.assertTrue(set(info['hard_fields']) <= set(expected))
            for field in expected:
                self.assertRegex(page, f'name="{field}"|name: \'{field}\'')

    def test_setup_files_are_usable(self):
        for path in sb.AGENTS.glob('*.json'):
            setup = json.loads(path.read_text())
            self.assertRegex(path.stem, sb.NAME)
            self.assertIsInstance(setup['command_ends_with_task'], bool)
            if setup['command']:
                self.assertEqual(sum('{prompt}' in a for a in setup['command']), 1)
                self.assertFalse({'--yolo', '--no-confirm'} & set(setup['command']))

    def test_seed_one_never_drifts(self):
        # If this fails, old results can no longer be regraded.
        self.assertEqual(sb.load('jump-desk')[1](1)[1], SEED_ONE)
        job = sb.load('job-application')[1](1)[1]
        self.assertEqual(' | '.join(job.values()), JOB_SEED_ONE)


class Scoring(unittest.TestCase):
    def test_published_formulas(self):
        self.assertEqual(sb.score({'a': True, 'b': True}), 100)
        self.assertEqual(sb.score({'a': True, 'b': False}), 25)
        self.assertEqual(sb.score(sb.grade({'a': 'x', 'blank': ''}, None)), 0)
        self.assertEqual(sb.pass_k(5, 5), 1)
        self.assertAlmostEqual(sb.pass_k(4, 5), .4)
        self.assertIsNone(sb.pass_k(2, 2))

    def test_failed_runs_count_towards_cost(self):
        runs = [{'cost': {'usd': .01}}, {'cost': {'usd': .03}}]
        self.assertEqual(sb.cost_cell(runs, 'api', 1), '$0.0400')
        self.assertEqual(sb.cost_cell(runs + [{'cost': None}], 'api', 1), 'not reported')

    def test_cost_must_match_its_tokens(self):
        cost = {'usd': .003, 'from': 'tokens', 'tokens_in': 1000, 'price_in': 1, 'tokens_out': 500, 'price_out': 4}
        self.assertTrue(sb.cost_ok({'billing': 'api', 'cost': cost}))
        self.assertFalse(sb.cost_ok({'billing': 'api', 'cost': {**cost, 'usd': .001}}))
        self.assertFalse(sb.cost_ok({'billing': 'local', 'cost': cost}))


class Runs(unittest.TestCase):
    def go(self, answer=None, cmd=None, limit=5):
        """Do a whole run with a pretend browser. No agent and no real browser."""
        real = sb.make_server
        def spy(run, page):
            server = real(run, page)
            url = f'http://127.0.0.1:{server.server_port}/{run.token}/'
            def browser():
                while True:
                    state = json.load(urllib.request.urlopen(url + 'state'))
                    if state['done']:
                        return
                    if state['started']:
                        break
                    time.sleep(.02)
                if answer is not None:
                    body = {'events': [['click', time.time() * 1000, True], ['bad', 1, True]], 'answer': answer}
                    urllib.request.urlopen(url + 'event', json.dumps(body).encode())
            threading.Thread(target=browser, daemon=True).start()
            return server
        sb.make_server = spy
        try:
            with tempfile.TemporaryDirectory() as out:
                return sb.run_once(argparse.Namespace(
                    challenge='jump-desk', seed=1, limit=limit, agent='pretend', agent_version='1',
                    model='none', where='offline', billing='local', setup=False, cmd=cmd or f'"{sys.executable}" -c "import time; time.sleep(30)"',
                    video=None, out=out, browser=None, no_open=True, helped=0))
        finally:
            sb.make_server = real

    def test_pass_fail_timeout_and_crash(self):
        good = self.go(SEED_ONE)
        self.assertTrue(good['passed'])
        self.assertEqual(len(good['events']), 1)
        wrong = self.go({**SEED_ONE, 'phone': '555-0000'})
        self.assertFalse(wrong['passed'])
        self.assertEqual([k for k, ok in wrong['checks'].items() if not ok], ['phone'])
        result = self.go(limit=1)
        self.assertEqual((result['outcome'], result['helped']), ('timeout', 0))
        self.assertEqual(self.go(cmd=f'"{sys.executable}" -c "raise SystemExit(3)"')['outcome'], 'agent_ended')

    def test_agent_that_quits_early_ends_the_run(self):
        real = sb.command_for
        sb.command_for = lambda opts: ([sys.executable, '-c', 'pass'], True)
        try:
            result = self.go(limit=30)
        finally:
            sb.command_for = real
        self.assertEqual(result['outcome'], 'agent_ended')
        self.assertLess(result['seconds'], 10)

    def test_start_button_cancel_and_countdown(self):
        """A person cancels once, starts again, and the clock only starts after the full countdown."""
        spoken, real = [], (sb.say, sb.make_server, sb.sys.stdin, sb.countdown)
        def spy(run, page):
            server = real[1](run, page)
            url = f'http://127.0.0.1:{server.server_port}/{run.token}/'
            def post(message):
                urllib.request.urlopen(url + 'event', json.dumps(message).encode())
            def until(test):
                while True:
                    state = json.load(urllib.request.urlopen(url + 'state'))
                    if test(state):
                        return state
                    time.sleep(.02)
            def person():
                self.assertIn('version 1', until(lambda s: s['label'])['label'])
                post({'answer': {'name': 'too early'}})
                post({'go': True})
                until(lambda s: s['count'])
                post({'cancel': True})
                until(lambda s: s['count'] is None)
                self.assertFalse(run.began)
                post({'go': True})
                until(lambda s: s['started'])
                post({'answer': {'name': 'x'}})
            threading.Thread(target=person, daemon=True).start()
            return server
        sb.say, sb.make_server, sb.countdown = spoken.append, spy, lambda run: real[3](run, 2)
        try:
            with open(os.devnull) as sb.sys.stdin, tempfile.TemporaryDirectory() as out:
                result = sb.run_once(argparse.Namespace(
                    challenge='jump-desk', seed=1, limit=5, agent='pretend', agent_version='1', model='none',
                    where='offline', billing='local', setup=False, cmd=None, video=None, out=out, browser=None,
                    no_open=True, helped=None))
        finally:
            sb.say, sb.make_server, sb.sys.stdin, sb.countdown = real
        self.assertEqual(result['outcome'], 'submitted')
        self.assertLess(result['seconds'], 1)
        self.assertEqual(spoken, ['Get ready', '2', 'Cancelled', 'Get ready', '2', '1', 'Go', 'Run finished'])

    def test_edited_results_are_caught(self):
        good = self.go(SEED_ONE)
        good['limit_seconds'] = 600
        self.assertEqual(sb.problems(good), [])
        for change in ({'seed': 2}, {'passed': False}, {'answer': None}, {'video': 'javascript:x'},
                       {'challenge_sha256': 'x'}, {'seconds': 999}, {'agent': '../x'}, {'machine': None},
                       {'limit_seconds': 900}, {'score': 1}, {'max_steps': 9}, {'billing': 'free'}, {'helped': -1}, {'events': [['x']]}):
            self.assertTrue(sb.problems({**copy.deepcopy(good), **change}), change)

    def test_other_sites_cannot_reach_the_page(self):
        run = sb.Run({})
        server = sb.make_server(run, 'x')
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}/'
        try:
            for request in (base, urllib.request.Request(base + run.token + '/', headers={'Host': 'evil.example'})):
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    urllib.request.urlopen(request)
                caught.exception.close()
        finally:
            server.shutdown()
            server.server_close()


JOB_SEED_ONE = ('Owen | Martin | owen.martin@example.invalid | 555-0169 | Osaka | Project Coordinator | Northwind Paper'
                " | 2020 | 11 | Master's degree | Eastvale University | Excel, Photography, Python | Yes | 2027-05-07 | ")
SEED_ONE = {'jump': 'G388', 'name': 'Owen Blake', 'email': 'owen.blake@example.invalid',
            'phone': '555-0120', 'people': '3', 'note': 'First time jumper'}

if __name__ == '__main__':
    unittest.main()
