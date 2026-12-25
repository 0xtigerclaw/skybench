"""Lets TuriX use a current Claude model. TuriX's own Claude route names an old model and sends a temperature and a
forced tool, which Opus 5.6 refuses. This sends the same instructions, pictures and answer format the other
models get, through Anthropic's own SDK. Thinking stays at the model's default level."""
import copy, os, re, time
from types import SimpleNamespace
import anthropic


def for_claude(schema):
    """TuriX's answer format, in the subset of JSON Schema that Claude accepts."""
    schema = copy.deepcopy(schema)
    def clean(s):
        if isinstance(s, list): return [clean(x) for x in s]
        if not isinstance(s, dict): return s
        s = {('anyOf' if k == 'oneOf' else k): v for k, v in s.items() if k not in ('default', 'minimum', 'pattern', 'minItems')}
        if 'properties' in s: s['properties'] = {k: clean(v) for k, v in s['properties'].items()}
        for k in ('items', 'anyOf'):
            if k in s: s[k] = clean(s[k])
        if s.get('type') == 'object': s['additionalProperties'] = False
        return s
    return clean(schema)


def convert(messages):
    system, turns = [], []
    for m in messages:
        parts = m.content if isinstance(m.content, list) else [{'type': 'text', 'text': str(m.content)}]
        blocks = []
        for part in parts:
            if isinstance(part, str): part = {'type': 'text', 'text': part}
            if part['type'] == 'image_url':
                kind, data = re.fullmatch(r'data:(image/\w+);base64,(.*)', part['image_url']['url'], re.S).groups()
                blocks.append({'type': 'image', 'source': {'type': 'base64', 'media_type': kind, 'data': data}})
            elif part['text'].strip():
                blocks.append({'type': 'text', 'text': part['text']})
        if not blocks: continue
        if m.type == 'system': system += blocks
        elif m.type in ('human', 'ai'):
            role = 'user' if m.type == 'human' else 'assistant'
            if turns and turns[-1]['role'] == role: turns[-1]['content'] += blocks
            else: turns.append({'role': role, 'content': blocks})
        else: raise ValueError('Unexpected message type ' + m.type)
    return system, turns


class Claude:
    _turix_supports_tool_calling = False       # TuriX then writes its history as plain text
    _turix_supports_response_format = True

    def __init__(self, model, key, on_usage, schema=None):
        self.model = self.model_name = model
        self.client, self.on_usage, self.schema = anthropic.AsyncAnthropic(
            api_key=key, base_url=os.environ.get('MODEL_URL', '').removesuffix('/v1') or None), on_usage, schema

    def with_schema(self, response_format):
        new = copy.copy(self)
        new.schema = for_claude(response_format['json_schema']['schema'])
        return new

    async def ainvoke(self, messages, *args, **kw):
        system, turns = convert(messages)
        began = time.time()
        extra = {'output_config': {'format': {'type': 'json_schema', 'schema': self.schema}}} if self.schema else {}
        if system: extra['system'] = system
        r = await self.client.messages.create(model=self.model, max_tokens=16000, messages=turns, **extra)
        usage = {'input_tokens': r.usage.input_tokens, 'output_tokens': r.usage.output_tokens}
        self.on_usage(usage, began)
        if r.stop_reason != 'end_turn': raise RuntimeError(f'Claude stopped early: {r.stop_reason}')
        return SimpleNamespace(content=''.join(b.text for b in r.content if b.type == 'text'),
                               usage_metadata=usage, response_metadata={})
