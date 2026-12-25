"""A relay between an agent and its model, inside the test machine. Agents get its address and a dummy key.
  - it adds the real key, so no agent ever holds one
  - it refuses any model except the one being tested, so an agent cannot quietly use another
  - it writes every call to calls.jsonl: the tokens, the time, and the model name the service answered with
  - it saves what the agent sent, without the pictures, to conversation.jsonl
  - it saves the model's whole answers to replies.jsonl, unless they are streamed
  - when the service says it is too busy, it waits and asks again for up to 90 seconds, the same for every agent.
    The run's clock keeps going, and the wait is recorded
It changes two things in a request: it asks a streamed OpenAI-style reply to report its token count, and for
Qwen it drops the oldest pictures past the 16 that Nebius allows.
A model listed in LOCAL runs on the test machine itself (llama-server, started by run.sh), so nothing is sent out.
Usage: relay.py MODEL OUTFILE    (keys come from NEBIUS_API_KEY and ANTHROPIC_API_KEY)"""
import http.client, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL, OUT, PORT, LOCK = sys.argv[1], sys.argv[2], 8099, threading.Lock()
CLAUDE = MODEL.startswith('claude-')
HOST = 'api.anthropic.com' if CLAUDE else 'api.tokenfactory.nebius.com'
LOCAL = os.environ.get('LOCAL_MODEL')   # the address of llama-server, when the model runs here
BUSY, PATIENCE = (429, 503, 529), 90   # answers that mean the service is too busy, and how long to keep trying
KEY = 'none' if LOCAL else os.environ['ANTHROPIC_API_KEY' if CLAUDE else 'NEBIUS_API_KEY']


def note(**row):
    with LOCK, open(OUT, 'a') as f: f.write(json.dumps(row) + '\n')


def keep_newest(messages, most):
    """Nebius takes at most 16 pictures a request for Qwen, and Kalino sends more. Older ones become the
    same words Kalino itself puts in place of an old picture."""
    spots = [(m['content'], i) for m in messages if isinstance(m.get('content'), list)
             for i, part in enumerate(m['content']) if part.get('type') == 'image_url']
    extra = spots[:max(0, len(spots) - most)]
    for content, i in extra: content[i] = {'type': 'text', 'text': 'This screenshot has been collapsed.'}
    return len(extra)


def no_pictures(x):
    if isinstance(x, dict): return {k: no_pictures(v) for k, v in x.items()}
    if isinstance(x, list): return [no_pictures(v) for v in x]
    return f'({len(x)} characters)' if isinstance(x, str) and len(x) > 20000 else x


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
        if MODEL.startswith('Qwen/') and not LOCAL: row['pictures_dropped'] = keep_newest(body.get('messages') or [], 16)
        row['settings'] = {k: v for k, v in body.items() if k not in ('messages', 'system', 'tools', 'model', 'input') and len(json.dumps(v)) < 400}
        data = json.dumps(body).encode()
        with LOCK, open(os.path.join(os.path.dirname(OUT), 'conversation.jsonl'), 'a') as f:
            f.write(json.dumps(no_pictures({k: body[k] for k in ('system', 'messages', 'tools', 'input') if k in body})) + '\n')
        headers = {'Content-Type': 'application/json', 'User-Agent': 'skybench'}
        for h in ('anthropic-version', 'anthropic-beta', 'accept'):
            if self.headers.get(h): headers[h] = self.headers[h]
        if self.path.endswith('/messages'): headers['x-api-key'] = KEY
        else: headers['Authorization'] = 'Bearer ' + KEY
        began = time.time()
        try:
            while True:
                c = http.client.HTTPConnection(LOCAL, timeout=180) if LOCAL else http.client.HTTPSConnection(HOST, timeout=180)
                c.request('POST', self.path, data, headers); r = c.getresponse()
                if r.status not in BUSY or time.time() - began > PATIENCE: break
                r.read(); c.close(); row['busy'] = row.get('busy', 0) + 1
                time.sleep(min(2 * row['busy'], 10))
            if 'busy' in row: row['waited'] = round(time.time() - began, 2)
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
                if r.status == 200:
                    read_usage(row, json.loads(reply))
                    with LOCK, open(os.path.join(os.path.dirname(OUT), 'replies.jsonl'), 'a') as f: f.write(reply.decode().replace('\n', ' ') + '\n')
                else: row['error'] = reply[:300].decode(errors='replace')
        except (BrokenPipeError, ConnectionResetError): row['cut_off'] = True
        except (OSError, ValueError, http.client.HTTPException) as e: row['error'] = str(e)[:200]
        note(**row, status=r.status, seconds=round(time.time() - began, 2)); c.close()


ThreadingHTTPServer(('127.0.0.1', PORT), Relay).serve_forever()
