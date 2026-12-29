#!/usr/bin/env python3
"""SkyBench: run a computer-use agent on a local, fake-data challenge and grade it.

Standard library only. Works with any agent that can see and click a browser.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
import platform
import re
import secrets
import select
import shlex
import statistics
import subprocess
import sys
import shutil
import threading
import time
import urllib.request
import webbrowser
from collections import Counter
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHALLENGES = ROOT / 'challenges'
RESULTS = ROOT / 'results'
ESTIMATES = RESULTS / 'estimates.json'
ESTIMATED_USD = json.loads(ESTIMATES.read_text()) if ESTIMATES.is_file() else {}
AGENTS = ROOT / 'agents'
FORMAT = 1
NAME = re.compile(r'[a-z0-9][a-z0-9.-]{0,63}')
KINDS = ('click', 'key', 'scroll')
OUTCOMES = ('submitted', 'timeout', 'stopped', 'agent_ended')
BILLING = ('local', 'api', 'subscription', 'unknown')
WHERE = ('offline', 'hybrid', 'cloud', 'unknown')
MAX_BODY = 256_000
COUNTDOWN = 10  # seconds between pressing Start and "go"
MAX_EVENTS = 5000


# ---------- challenges ----------

def load(name):
    """Return (info, make, page, digest) for one challenge folder."""
    if not NAME.fullmatch(name) or not (CHALLENGES / name).is_dir():
        raise ValueError(f'Unknown challenge: {name}')
    folder = CHALLENGES / name
    parts = {p: (folder / p).read_bytes() for p in ('challenge.json', 'rules.py', 'page.html')}
    spec = importlib.util.spec_from_file_location('rules_' + name.replace('-', '_'), folder / 'rules.py')
    rules = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rules)
    digest = hashlib.sha256(b'\0'.join(parts.values())).hexdigest()
    return json.loads(parts['challenge.json']), rules.make, parts['page.html'].decode(), digest


def clean(value):
    return ' '.join(str(value).split()).casefold()


def grade(expected, answer, sentences=()):
    """One true/false check per expected field. Spacing and case do not matter.
    In the fields named in sentences, neither does a full stop at the end."""
    if not isinstance(answer, dict):
        return {k: False for k in expected}  # nothing was saved, so nothing is right
    given = {k: clean(answer.get(k, '')) for k in expected}
    return {k: (given[k].removesuffix('.') if k in sentences else given[k]) == clean(v) for k, v in expected.items()}


# ---------- scoring (see SCORING.md for where each rule comes from) ----------

def score(checks):
    """0 to 100. Half for the share of fields right, half for getting every one right."""
    return round(50 * sum(checks.values()) / len(checks) + 50 * all(checks.values()), 1)


def pass_k(passed, runs, k=3):
    """Chance that k runs in a row all pass, estimated from the runs we have."""
    return math.comb(passed, k) / math.comb(runs, k) if runs >= k else None


# ---------- the page server ----------

class Run:
    """State for one attempt. The clock starts when start() is called."""

    def __init__(self, data):
        self.data = data
        self.token = secrets.token_urlsafe(12)
        self.loaded = threading.Event()
        self.done = threading.Event()
        self.go = threading.Event()      # a person pressed Start
        self.cancel = threading.Event()  # a person pressed Cancel during the countdown
        self.label = None                # shown on the start screen when a person starts the agent
        self.count = None                # seconds left in the countdown
        self.lock = threading.Lock()
        self.wall = self.began = self.ended = None
        self.answer = None
        self.events = []

    def start(self):
        with self.lock:
            self.wall, self.began = time.time(), time.monotonic()

    def add_events(self, batch):
        for item in batch if isinstance(batch, list) else []:
            if len(self.events) >= MAX_EVENTS:
                return
            if not (isinstance(item, list) and len(item) == 3 and item[0] in KINDS
                    and isinstance(item[1], (int, float)) and isinstance(item[2], bool)):
                continue
            t = round(item[1] / 1000 - self.wall, 2)
            if t >= 0:
                self.events.append([t, item[0], item[2]])

    def submit(self, answer):
        if self.done.is_set() or not isinstance(answer, dict):
            return
        self.answer = {str(k)[:40]: str(v)[:300] for k, v in list(answer.items())[:20]}
        self.ended = time.monotonic()
        self.done.set()


def make_server(run, page):
    # "<" is escaped so data can never close the script tag it sits in.
    data = json.dumps(run.data).replace('<', '\\u003c')
    body = page.replace('/*DATA*/null', data).encode()
    script = (ROOT / 'bench.js').read_bytes()
    base = f'/{run.token}/'

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, content, kind='application/json', code=200):
            self.send_response(code)
            self.send_header('Content-Type', kind + '; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Security-Policy',
                             "default-src 'none'; script-src 'self' 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'")
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def allowed(self):
            ok = (self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'
                  and self.path.startswith(base))
            if not ok:
                self.send_error(404)
            return ok

        def do_GET(self):
            if not self.allowed():
                return
            name = self.path[len(base):]
            if name == '':
                self.reply(body, 'text/html')
            elif name == 'bench.js':
                self.reply(script, 'text/javascript')
            elif name == 'state':
                run.loaded.set()
                self.reply(json.dumps({'started': run.began is not None, 'done': run.done.is_set(),
                                       'label': run.label, 'count': run.count}).encode())
            else:
                self.send_error(404)

        def do_POST(self):
            if not self.allowed():
                return
            size = self.headers.get('Content-Length', '')
            if not size.isdigit() or int(size) > MAX_BODY:
                self.send_error(413)
                return
            try:
                message = json.loads(self.rfile.read(int(size)))
            except ValueError:
                message = None
            if not isinstance(message, dict):
                self.send_error(400)
                return
            if run.began is None and run.label:
                if message.get('go') is True:
                    run.go.set()
                if message.get('cancel') is True:
                    run.cancel.set()
            with run.lock:
                if run.began is not None and not run.done.is_set():
                    run.add_events(message.get('events'))
                    if 'answer' in message:
                        run.submit(message['answer'])
            self.reply(b'{}')

    return ThreadingHTTPServer(('127.0.0.1', 0), Handler)


# ---------- running ----------

def machine():
    """Hardware facts only. No user name, host name or paths."""
    info = {'os': platform.system(), 'os_version': platform.release(), 'arch': platform.machine()}
    if info['os'] == 'Darwin':
        info['os'], info['os_version'] = 'macOS', platform.mac_ver()[0]
        for key, name in (('chip', 'machdep.cpu.brand_string'), ('ram', 'hw.memsize')):
            out = subprocess.run(['sysctl', '-n', name], capture_output=True, text=True).stdout.strip()
            info[key] = out
        info['ram_gb'] = round(int(info.pop('ram') or 0) / 2**30) or None
    else:
        info['chip'] = platform.processor() or None
        try:
            info['ram_gb'] = round(os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2**30)
        except (AttributeError, ValueError, OSError):
            info['ram_gb'] = None
    return info


def ask_helped():
    if not sys.stdin.isatty():
        return None
    reply = input('How many times did a person have to help? (blank if unsure) ').strip()
    return int(reply) if reply.isdigit() else None


def load_setup(agent):
    path = AGENTS / f'{agent}.json'
    if not NAME.fullmatch(agent) or not path.is_file():
        raise ValueError(f'No setup file for {agent} in agents/')
    return json.loads(path.read_text())


def command_for(opts):
    """The agent's command (None when a person starts it), and whether it exits when the task ends."""
    if opts.cmd:
        return shlex.split(opts.cmd), False
    if not opts.setup:
        return None, False
    setup = load_setup(opts.agent)
    print(f'{setup["name"]}: {setup["notes"]}')
    if not setup['tested']:
        print('This setup was written from the docs and has not been tried yet.')
    return setup['command'], setup['command_ends_with_task']


def say(words):
    """Speak without waiting for the voice to finish. Silent where there is no built-in voice."""
    if platform.system() == 'Darwin' and shutil.which('say'):
        subprocess.Popen(['say', words], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def countdown(run, seconds=COUNTDOWN):
    """Count down on the start screen and aloud. Returns False if the person cancelled it."""
    run.cancel.clear()
    say('Get ready')
    for left in range(seconds, 0, -1):
        run.count = left
        print(f'  {left}', flush=True)
        if left <= 3:
            say(str(left))
        if run.cancel.wait(1):
            run.count = None
            run.go.clear()
            say('Cancelled')
            print('Cancelled. The task is still covered. Start again when ready.', flush=True)
            return False
    return True


def wait_for_go(run):
    """Wait for the Start button on the page, or Enter in the terminal."""
    watch = [sys.stdin]
    while not run.go.wait(0.1):
        try:
            if watch and select.select(watch, [], [], 0)[0]:
                if sys.stdin.readline():
                    return
                watch = []  # no terminal attached, so only the button works
        except (OSError, ValueError):
            watch = []


def run_once(opts):
    info, make, page, digest = load(opts.challenge)
    command, ends_with_task = command_for(opts)
    seed = secrets.randbelow(1_000_000) if opts.seed is None else opts.seed
    limit = opts.limit or info['limit_seconds']
    data, expected = make(seed)
    run = Run(data)
    if not command:
        run.label = f'{opts.agent} {opts.agent_version} · {info["title"]} · version {seed}'
    server = make_server(run, page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/{run.token}/'
    prompt = info['prompt']
    print(f'\n{info["title"]} · seed {seed} · {limit}s limit\nPage: {url}\n', flush=True)
    outcome, child = None, None
    try:
        if opts.browser:
            subprocess.run(['open', '-a', opts.browser, url], check=True)
        elif not opts.no_open:
            webbrowser.open(url)
        if not run.loaded.wait(60):
            raise ValueError('The page never opened. Open the URL above in a browser and try again.')
        if command:
            fill = {'{prompt}': prompt, '{url}': url, '{model}': opts.model, '{steps}': str(info['max_steps'])}
            argv = [re.sub(r'\{(?:prompt|url|model|steps)\}', lambda m: fill[m[0]], a) for a in command]
            run.start()
            # Keep the terminal attached so a person can answer the agent's safety questions.
            child = subprocess.Popen(argv, stdin=None if sys.stdin.isatty() else subprocess.DEVNULL)
        else:
            print(f'Type this exact instruction into your agent, but do not send it yet:\n\n  {prompt}\n')
            print('Then press Start on the page (or Enter here) and follow the countdown.', flush=True)
            while True:
                wait_for_go(run)
                if countdown(run):
                    break
            run.start()
            say('Go')
        print('Clock running. Ctrl-C to stop.', flush=True)
        while not run.done.wait(0.1):
            if time.monotonic() - run.began >= limit:
                outcome = 'timeout'
                break
            code = child.poll() if child else None
            if code is not None and (code or ends_with_task):
                # The agent quit. Allow a moment for a save that is still on its way.
                if not run.done.wait(2):
                    outcome = 'agent_ended'
                    print(f'The agent stopped without saving (exit code {code}). If it never got going, '
                          'fix the setup and do not count this run.')
                break
    except KeyboardInterrupt:
        if run.began is None:
            raise
        outcome = 'stopped'
    finally:
        # Only ever stops the command this script started.
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(5)
            except subprocess.TimeoutExpired:
                child.kill()
    with run.lock:
        if run.answer is not None:
            outcome = 'submitted'
        ended = run.ended or time.monotonic()
        run.done.set()
        events = sorted(run.events)
    if not command:
        say('Run finished')
    time.sleep(0.6)  # let the page show that the run is over
    server.shutdown()
    server.server_close()

    checks = grade(expected, run.answer, info.get('sentence_fields', ()))
    result = {
        'format': FORMAT,
        'challenge': opts.challenge, 'challenge_sha256': digest, 'seed': seed,
        'agent': opts.agent, 'agent_version': opts.agent_version, 'model': opts.model,
        'runs_where': opts.where,
        'mode': 'command' if command else 'manual',
        'max_steps': info['max_steps'],
        'step_limit_sent': any('{steps}' in a for a in command or []),
        'billing': opts.billing, 'cost': None,
        'date': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'machine': machine(),
        'limit_seconds': limit, 'outcome': outcome,
        'seconds': round(ended - run.began, 2),
        'answer': run.answer, 'checks': checks, 'passed': all(checks.values()),
        'score': score(checks),
        'helped': ask_helped() if opts.helped is None else opts.helped,
        'video': opts.video, 'events': events,
    }
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    path = Path(opts.out) / f'{opts.agent}-{opts.challenge}-{seed}-{stamp}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=1) + '\n')
    print(f'\n{"PASS" if result["passed"] else "FAIL"} · {outcome} · score {result["score"]}/100 · '
          f'{result["seconds"]}s')
    for key, ok in checks.items():
        print(f'  {"ok   " if ok else "wrong"} {key}{" (hard)" if key in info["hard_fields"] else ""}')
    print(f'Saved {path}')
    if opts.billing == 'api':
        print('Now add what it cost: python3 skybench.py cost FILE --help')
    return result


def add_cost(opts):
    """Add the cost to a saved result, from the agent's own report or from its token counts."""
    path = Path(opts.file)
    result = json.loads(path.read_text())
    tokens = (opts.tokens_in, opts.tokens_out, opts.price_in, opts.price_out)
    if opts.usd is not None and tokens == (None,) * 4:
        cost = {'usd': opts.usd, 'from': 'agent report'}
    elif opts.usd is None and None not in tokens:
        cost = {'usd': round((opts.tokens_in * opts.price_in + opts.tokens_out * opts.price_out) / 1e6, 6),
                'from': 'tokens', 'tokens_in': opts.tokens_in, 'tokens_out': opts.tokens_out,
                'price_in': opts.price_in, 'price_out': opts.price_out}
    else:
        raise ValueError('Give either --usd, or all four of --tokens-in --tokens-out --price-in --price-out')
    result.update(billing='api', cost=cost)
    if not cost_ok(result):
        raise ValueError('The cost must be a positive number')
    path.write_text(json.dumps(result, indent=1) + '\n')
    print(f'${cost["usd"]} saved in {path}')


def number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def cost_ok(r):
    cost = r.get('cost')
    if r.get('billing') not in BILLING:
        return False
    if cost is None:
        return True
    if r['billing'] != 'api' or not isinstance(cost, dict) or not number(cost.get('usd')):
        return False
    if cost.get('from') == 'agent report':
        return True
    parts = [cost.get(k) for k in ('tokens_in', 'price_in', 'tokens_out', 'price_out')]
    return (cost.get('from') == 'tokens' and all(map(number, parts))
            and abs(cost['usd'] - (parts[0] * parts[1] + parts[2] * parts[3]) / 1e6) < 1e-5)


def ready(opts):
    """Look for problems that would spoil a run. Starts nothing and changes nothing."""
    setup = load_setup(opts.agent)
    checks = []
    if setup['command']:
        checks.append((shutil.which(setup['command'][0]) is not None, f'{setup["name"]} is installed',
                       f'"{setup["command"][0]}" was not found. Follow its install guide'))
    if opts.model.startswith('ollama:'):
        model = opts.model.split(':', 1)[1]
        try:
            with urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=3) as reply:
                names = [m['name'] for m in json.load(reply)['models']]
        except (OSError, ValueError, KeyError):
            names = None
        checks.append((names is not None, 'Ollama is running', 'start Ollama'))
        if names is not None:
            checks.append((model in names, f'{model} is downloaded', f'run: ollama pull {model}'))
    free = shutil.disk_usage(ROOT).free / 1e9
    checks.append((free > 10, f'{free:.0f} GB of disk is free', 'free up at least 10 GB'))
    if platform.system() == 'Darwin':
        power = subprocess.run(['pmset', '-g', 'batt'], capture_output=True, text=True).stdout
        checks.append(('AC Power' in power, 'plugged in', 'plug in the charger. Battery can slow the computer'))
        swap = subprocess.run(['sysctl', '-n', 'vm.swapusage'], capture_output=True, text=True).stdout
        used = re.search(r'used = ([\d.,]+)M', swap)
        used = float(used[1].replace(',', '.')) / 1024 if used else 0
        checks.append((used < 2, 'memory is not overloaded',
                       f'{used:.0f} GB has spilled onto the disk. Log out of other accounts, or restart'))
    for ok, good, fix in checks:
        print(f'  ok    {good}' if ok else f'  FIX   {fix}')
    print('Screen permissions cannot be checked from here. Do a practice run first.')
    return all(ok for ok, _, _ in checks)


# ---------- checking and the table ----------

def problems(r):
    """Regrade a result from its seed. Returns a list of what is wrong with it."""
    if not isinstance(r, dict) or r.get('format') != FORMAT:
        return ['not a SkyBench result']
    bad = []
    if not isinstance(r.get('agent'), str) or not NAME.fullmatch(r['agent']):
        bad.append('agent must be a short lowercase name')
    for key in ('agent_version', 'model'):
        if not isinstance(r.get(key), str) or not r[key].strip() or len(r[key]) > 100:
            bad.append(f'{key} is missing')
    if r.get('runs_where') not in WHERE:
        bad.append('runs_where is not valid')
    if r.get('outcome') not in OUTCOMES:
        bad.append('outcome is not valid')
    if r.get('video') is not None and not re.fullmatch(r'https://[^\s<>()|]{1,300}', str(r['video'])):
        bad.append('video must be an https link')
    if not cost_ok(r):
        bad.append('billing or cost is not valid')
    helped = r.get('helped')
    if helped is not None and (type(helped) is not int or helped < 0):
        bad.append('helped must be a count or null')
    if not isinstance(r.get('machine'), dict):
        bad.append('machine is missing')
    seconds, limit = r.get('seconds'), r.get('limit_seconds')
    if type(seconds) not in (int, float) or type(limit) is not int or not 0 <= seconds <= limit + 2:
        bad.append('seconds does not fit the limit')
    events = r.get('events')
    if not isinstance(events, list) or not all(
            isinstance(e, list) and len(e) == 3 and type(e[0]) in (int, float)
            and e[1] in KINDS and type(e[2]) is bool for e in events):
        bad.append('events are not valid')
    if type(r.get('seed')) is not int or not isinstance(r.get('challenge'), str):
        return bad + ['challenge or seed is missing']
    try:
        info, make, _, digest = load(r['challenge'])
    except ValueError as exc:
        return bad + [str(exc)]
    if r.get('challenge_sha256') != digest:
        bad.append('run on a different version of the challenge')
    if limit != info['limit_seconds']:
        bad.append(f'standard limit is {info["limit_seconds"]}s')
    if r.get('max_steps') != info['max_steps']:
        bad.append(f'standard step limit is {info["max_steps"]}')
    if (r.get('answer') is not None) != (r.get('outcome') == 'submitted'):
        bad.append('answer and outcome disagree')
    checks = grade(make(r['seed'])[1], r.get('answer'), info.get('sentence_fields', ()))
    if r.get('checks') != checks or r.get('passed') is not all(checks.values()) or r.get('score') != score(checks):
        bad.append('score does not match the recorded answer')
    return bad


def check_files(paths):
    failed = False
    for path in paths:
        try:
            found = problems(json.loads(Path(path).read_text()))
        except (OSError, ValueError) as exc:
            found = [str(exc)]
        failed |= bool(found)
        print(f'{"BAD" if found else "ok "} {path}' + ''.join(f'\n    {p}' for p in found))
    return not failed


def cell(text):
    return re.sub(r'([\\|`*_\[\]<>])', r'\\\1', ' '.join(str(text).split()))


def estimated_cost(path, cost):
    """Keep contributor estimates separate from the original run records."""
    return ESTIMATED_USD.get(path) if cost is None else None


def estimate_per_success(runs, won):
    costs = [r.get('estimated_cost_usd') for r in runs]
    if won and costs and None not in costs:
        return math.fsum(costs) / won


def cost_cell(runs, billing, won):
    """What one completed task really costs: failed runs are paid for too."""
    estimate = estimate_per_success(runs, won)
    if estimate is not None:
        return f'${estimate:.2f} [Estimated](SCORING.md#estimated-costs)'
    if billing != 'api':
        return {'local': 'no API cost', 'subscription': 'subscription'}.get(billing, 'unknown')
    if any(r['cost'] is None for r in runs):
        return 'not reported'
    total = sum(r['cost']['usd'] for r in runs)
    return f'${total / won:.4f}' if won else f'none completed (${total:.4f} spent)'


def table():
    groups = {}
    seen = set()
    for status in ('reproduced', 'community'):
        for path in sorted((RESULTS / status).rglob('*.json')):
            if path.parent != RESULTS / status:
                raise ValueError(f'Put {path.name} directly in results/{status}/')
            r = json.loads(path.read_text())
            if problems(r):
                raise ValueError(f'{path.name} does not pass the check')
            record = hashlib.sha256(json.dumps(r, sort_keys=True).encode()).digest()
            if record in seen:
                raise ValueError(f'{path.name} duplicates another run')
            seen.add(record)
            r['estimated_cost_usd'] = estimated_cost(f'results/{status}/{path.name}', r['cost'])
            m = r['machine']
            platform_name = f'{m.get("os", "?")} {m.get("os_version", "")}'.strip()
            key = (r['challenge'], r['agent'], r['agent_version'], r['model'], r['runs_where'], r['billing'],
                   f'{platform_name}, '
                   f'{m.get("chip") or m.get("arch")}, {m.get("ram_gb") or "?"} GB', status)
            groups.setdefault(key, []).append(r)
    lines = ['# Community results', '',
             '[Official benchmark](https://0xtigerclaw.github.io/skybench/) · [Test a new variant](CONTRIBUTING.md)', '',
             'These are community reports and independent reproductions. Each set uses seeds 2, 4 and 5.',
             'The official Linux study uses five different CVs. Keep those results separate.', '',
             'Made by `python3 skybench.py table`. Listed by name. Median time covers successful runs only.', '',
             'Speed depends on the computer, so only compare times from the same hardware.',
             '[SCORING.md](SCORING.md) explains each column.', '']
    if not groups:
        return '\n'.join(lines + ['No community results yet. [Contribute the first set of runs](CONTRIBUTING.md#add-a-result).', ''])
    head = ['Challenge', 'Agent', 'Model', 'Runs where', 'Computer', 'Completed', 'Score', 'Hard fields',
            '3 in a row', 'Median time', 'Cost per completion', 'Needed help', 'Status']
    lines += ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for key, runs in sorted(groups.items()):
        challenge, agent, version, model, where, billing, computer, status = key
        # Multiple contributors can independently report the same setup.
        counts = Counter(r['seed'] for r in runs)
        if set(counts) != {2, 4, 5} or len(set(counts.values())) != 1:
            raise ValueError(f'{agent} {version} / {model} on {computer}: expected a complete set '
                             f'of seeds 2, 4 and 5 including failures. Found {dict(counts)}')
        won = [r for r in runs if r['passed']]
        hard = [r['checks'][f] for r in runs for f in load(challenge)[0]['hard_fields']]
        streak = pass_k(len(won), len(runs))
        known = [r['helped'] for r in runs if r['helped'] is not None]
        setup = cell(f'{agent} {version}')
        if agent == 'openskydive' and version == '0.3.3+mac-parser.8f743f79' and model == 'qwen/qwen4-35b-a3b':
            setup = (f'[openSkydive](https://github.com/ThinkFlowLab/openSkydive) {cell(version)} '
                     'via [Nullius](https://github.com/ThinkFlowLab/nullius)')
        lines.append('| ' + ' | '.join([
            cell(challenge), setup, cell(model), where, cell(computer),
            f'{len(won)}/{len(runs)}', f'{statistics.mean(r["score"] for r in runs):.0f}',
            f'{sum(hard)}/{len(hard)}', 'n/a' if streak is None else f'{streak:.0%}',
            f'{statistics.median(r["seconds"] for r in won):.0f}s' if won else 'n/a',
            cost_cell(runs, billing, len(won)),
            f'{sum(h > 0 for h in known)}/{len(known)}' if known else 'unknown', status]) + ' |')
    return '\n'.join(lines + [''])


def main(argv=None):
    cli = argparse.ArgumentParser(description='Run and check SkyBench challenges.')
    sub = cli.add_subparsers(dest='action', required=True)
    sub.add_parser('list', help='show the challenges')
    p = sub.add_parser('run', help='run one attempt')
    p.add_argument('--challenge', default='job-application')
    p.add_argument('--agent', required=True, help='short lowercase name, such as freefall')
    p.add_argument('--agent-version', required=True)
    p.add_argument('--model', required=True, help='exact model, or "default" if the agent hides it')
    p.add_argument('--where', choices=WHERE, default='unknown', help='where the AI runs')
    p.add_argument('--seed', type=int, help='same seed, same data. Random if left out')
    p.add_argument('--limit', type=int, help='seconds, for practice only')
    p.add_argument('--cmd', help='start the agent with this command. {prompt}, {model}, {steps} and {url} are filled in')
    p.add_argument('--setup', action='store_true', help='start the agent with its file in agents/')
    p.add_argument('--billing', choices=BILLING, default='unknown', help='how the AI is paid for')
    p.add_argument('--helped', type=int, help='how many times a person helped. Asked after the run if left out')
    p.add_argument('--video', help='https link to your recording')
    p.add_argument('--out', default=str(RESULTS / 'local'))
    p.add_argument('--browser', help='Mac only: open the page in this app, such as Safari')
    p.add_argument('--no-open', action='store_true', help='do not open the browser for me')
    p = sub.add_parser('ready', help='look for problems before a run')
    p.add_argument('--agent', required=True)
    p.add_argument('--model', required=True)
    p = sub.add_parser('cost', help='add the cost to a saved result')
    p.add_argument('file')
    p.add_argument('--usd', type=float, help='total the agent reported for this run')
    p.add_argument('--tokens-in', type=int)
    p.add_argument('--tokens-out', type=int)
    p.add_argument('--price-in', type=float, help='US dollars per million input tokens')
    p.add_argument('--price-out', type=float, help='US dollars per million output tokens')
    p = sub.add_parser('check', help='regrade result files')
    p.add_argument('files', nargs='+')
    sub.add_parser('table', help='rebuild RESULTS.md')
    opts = cli.parse_args(argv)
    if opts.action == 'list':
        for folder in sorted(p for p in CHALLENGES.iterdir() if p.is_dir()):
            info = load(folder.name)[0]
            print(f'{folder.name}: {info["title"]} ({info["limit_seconds"]}s)')
    elif opts.action == 'run':
        if not NAME.fullmatch(opts.agent):
            raise ValueError('--agent must be a short lowercase name')
        if opts.limit is not None and opts.limit < 1:
            raise ValueError('--limit must be at least 1')
        if opts.helped is not None and opts.helped < 0:
            raise ValueError('--helped cannot be negative')
        run_once(opts)
    elif opts.action == 'ready':
        return 0 if ready(opts) else 1
    elif opts.action == 'cost':
        add_cost(opts)
    elif opts.action == 'check':
        return 0 if check_files(opts.files) else 1
    else:
        (ROOT / 'RESULTS.md').write_text(table())
        print('Wrote RESULTS.md')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f'Error: {exc}')
    except (KeyboardInterrupt, EOFError):
        sys.exit('\nStopped before the clock started. Nothing saved.')
