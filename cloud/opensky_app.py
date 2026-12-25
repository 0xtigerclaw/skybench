"""Runs one task in saadkamal's Opensky, the desktop app exactly as released. Usage: opensky_app.py MODEL TASK
Its command line asks a person for a typed code before every click, so this uses the app, which has a setting
for that (Settings > Ask before > Never). The task is typed into the app's bar, as a person would.
The app's own debugging port is used only to read the bar, to know when the app has stopped."""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path
from websockets.sync.client import connect

MODEL, TASK = sys.argv[1], ' '.join(sys.argv[2].split())   # the bar has one line, so no line breaks
PORT, LOG = 9333, Path('/out/log')
LOG.mkdir(parents=True, exist_ok=True)
profile = Path('/tmp/opensky-profile'); profile.mkdir()
(profile / 'preferences.json').write_text(json.dumps({
    'onboarded': True, 'provider': 'custom', 'customBaseUrl': os.environ['MODEL_URL'], 'models': {'custom': MODEL},
    'reviewMode': 'never', 'asksLess': True, 'voice': False, 'autoListen': False, 'automaticUpdates': False, 'language': 'en'}))
env = {**os.environ, 'OPENSKY_CUSTOM_BASE_URL': os.environ['MODEL_URL'], 'OPENSKY_CUSTOM_API_KEY': 'none'}
app = subprocess.Popen(['/agents/opensky-saadkamal/opensky', '--no-sandbox', f'--user-data-dir={profile}',
                        f'--remote-debugging-port={PORT}'], env=env, stdout=open(LOG / 'app.log', 'w'), stderr=subprocess.STDOUT)


def x(*a): return subprocess.run(['xdotool', *a], capture_output=True, text=True).stdout.strip()


def bar():
    for _ in range(200):
        try:
            for page in json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json', timeout=2)):
                if page['url'].endswith('/bar.html'): return connect(page['webSocketDebuggerUrl'], max_size=None, legacy=True)
        except OSError: pass
        time.sleep(0.1)
    sys.exit('Opensky did not start')


def read(expression):
    ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': expression, 'returnByValue': True}}))
    while (reply := json.loads(ws.recv(timeout=10))).get('id') != 1: pass
    return reply['result']['result'].get('value')


ws = bar()
for _ in range(100):
    window = x('search', '--onlyvisible', '--name', '^Opensky$').split()
    if window and read('document.readyState') == 'complete': break
    time.sleep(0.1)
else: sys.exit('Opensky showed no window')
time.sleep(0.5)
x('windowfocus', '--sync', window[0]); read('document.getElementById("prompt").focus()')
subprocess.run(['xdotool', 'type', '--delay', '2', '--file', '-'], input=TASK, text=True)
time.sleep(0.2)
if read('document.getElementById("prompt").value') != TASK: sys.exit('The task was not typed in full')
x('key', 'Return')
last, quiet = None, 0
with open(LOG / 'bar.jsonl', 'w') as f:
    while app.poll() is None and quiet < 12:   # 3 seconds without work means it has stopped
        text, busy = read('[document.body.innerText, !document.getElementById("stop").hidden]')
        if (text, busy) != last:
            f.write(json.dumps({'at': round(time.time(), 2), 'busy': busy, 'text': text}) + '\n'); f.flush()
            last = (text, busy)
        quiet = 0 if busy else quiet + 1
        time.sleep(0.25)
print('Opensky stopped. Its last words:', (last or [''])[0])
app.terminate()
sys.exit(1)   # tells SkyBench the app is finished. A saved form has already ended the run by now
