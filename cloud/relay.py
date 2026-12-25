"""A relay between an agent and its model, inside the test machine. Agents get its address and a dummy key.
  - it adds the real key, so no agent ever holds one
  - it refuses any model except the one being tested, so an agent cannot quietly use another
  - it writes every call to calls.jsonl: the tokens, the time, and the model name the service answered with
It changes one thing in a request: it asks a streamed OpenAI-style reply to report its token count.
Usage: relay.py MODEL OUTFILE    (keys come from NEBIUS_API_KEY and ANTHROPIC_API_KEY)"""
import http.client, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL, OUT, PORT, LOCK = sys.argv[1], sys.argv[2], 8099, threading.Lock()
CLAUDE = MODEL.startswith('claude-')
HOST = 'api.anthropic.com' if CLAUDE else 'api.tokenfactory.nebius.com'
KEY = os.environ['ANTHROPIC_API_KEY' if CLAUDE else 'NEBIUS_API_KEY']


def note(**row):
    with LOCK, open(OUT, 'a') as f: f.write(json.dumps(row) + '\n')


def read_usage(row, data):
    """Takes token counts from a reply, or from one piece of a streamed reply. Handles both API styles."""
    inner = data.get('message') if isinstance(data.get('message'), dict) else data
    if inner.get('model'): row['answered_by'] = inner['model']
    u = inner.get('usage') or data.get('usage') or {}
    for ours, names in (('in', ('input_tokens', 'prompt_tokens')), ('out', ('output_tokens', 'completion_tokens')),
                        ('cache_read', ('cache_read_input_tokens',)), ('cache_write', ('cache_creation_input_tokens',))):
        for n in names:
            if u.get(n) is not None: row[ours] = u[n]


class Relay(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def refuse(self, code, why):
        body = json.dumps({'error': {'message': why, 'type': 'invalid_request_error'}}).encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if not self.path.rstrip('/').endswith('/models'): return self.refuse(404, 'Not here')
        body = json.dumps({'object': 'list', 'data': [{'id': MODEL, 'object': 'model', 'type': 'model', 'display_name': MODEL}]}).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        row = {'at': round(time.time(), 2), 'path': self.path}
        try: body = json.loads(raw)
        except ValueError: return self.refuse(400, 'Not JSON')
        row['asked_for'] = body.get('model')
        if body.get('model') != MODEL:
            note(**row, status=403); return self.refuse(403, f'Only {MODEL} is available')
        if body.get('stream') and self.path.endswith('/chat/completions'):
            body['stream_options'] = {**(body.get('stream_options') or {}), 'include_usage': True}
        row['settings'] = {k: v for k, v in body.items() if k not in ('messages', 'system', 'tools', 'model', 'input') and len(json.dumps(v)) < 400}
        data = json.dumps(body).encode()
        headers = {'Content-Type': 'application/json', 'User-Agent': 'skybench'}
        for h in ('anthropic-version', 'anthropic-beta', 'accept'):
            if self.headers.get(h): headers[h] = self.headers[h]
        if self.path.endswith('/messages'): headers['x-api-key'] = KEY
        else: headers['Authorization'] = 'Bearer ' + KEY
        began = time.time()
        try:
            c = http.client.HTTPSConnection(HOST, timeout=180)
            c.request('POST', self.path, data, headers); r = c.getresponse()
        except OSError as e:
            note(**row, status=0, error=str(e)[:200]); return self.refuse(502, 'The model service did not answer')
        kind = r.getheader('Content-Type') or 'application/json'
        self.send_response(r.status); self.send_header('Content-Type', kind)
        if r.getheader('retry-after'): self.send_header('retry-after', r.getheader('retry-after'))
        self.send_header('Connection', 'close'); self.end_headers(); self.close_connection = True
        try:
            if 'event-stream' in kind:
                for line in r:
                    if 'first' not in row: row['first'] = round(time.time() - began, 2)
                    self.wfile.write(line); self.wfile.flush()
                    if line.startswith(b'data: {'):
                        try: read_usage(row, json.loads(line[6:]))
                        except ValueError: pass
            else:
                reply = r.read(); self.wfile.write(reply)
                if r.status == 200: read_usage(row, json.loads(reply))
                else: row['error'] = reply[:300].decode(errors='replace')
        except (BrokenPipeError, ConnectionResetError): row['cut_off'] = True
        except (OSError, ValueError, http.client.HTTPException) as e: row['error'] = str(e)[:200]
        note(**row, status=r.status, seconds=round(time.time() - began, 2)); c.close()


ThreadingHTTPServer(('127.0.0.1', PORT), Relay).serve_forever()
