import argparse
import copy
import json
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

    def test_seed_one_never_drifts(self):
        # If this fails, old results can no longer be regraded.
        self.assertEqual(sb.load('jump-desk')[1](1)[1], SEED_ONE)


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
                    model='none', where='offline', cmd=cmd or f'"{sys.executable}" -c "import time; time.sleep(30)"',
                    video=None, out=out, no_open=True))
        finally:
            sb.make_server = real

    def test_pass_fail_timeout_and_crash(self):
        good = self.go(SEED_ONE)
        self.assertTrue(good['passed'])
        self.assertEqual(len(good['events']), 1)
        wrong = self.go({**SEED_ONE, 'phone': '555-0000'})
        self.assertFalse(wrong['passed'])
        self.assertEqual([k for k, ok in wrong['checks'].items() if not ok], ['phone'])
        self.assertEqual(self.go(limit=1)['outcome'], 'timeout')
        self.assertEqual(self.go(cmd=f'"{sys.executable}" -c "raise SystemExit(3)"')['outcome'], 'agent_error')

    def test_edited_results_are_caught(self):
        good = self.go(SEED_ONE)
        good['limit_seconds'] = 180
        self.assertEqual(sb.problems(good), [])
        for change in ({'seed': 2}, {'passed': False}, {'answer': None}, {'video': 'javascript:x'},
                       {'challenge_sha256': 'x'}, {'seconds': 999}, {'agent': '../x'}, {'machine': None},
                       {'limit_seconds': 900}, {'helped': -1}, {'events': [['x']]}):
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


SEED_ONE = {'jump': 'G388', 'name': 'Owen Blake', 'email': 'owen.blake@example.invalid',
            'phone': '555-0120', 'people': '3', 'note': 'First time jumper'}

if __name__ == '__main__':
    unittest.main()
