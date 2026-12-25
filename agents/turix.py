"""Starts TuriX for a SkyBench run. TuriX's own files stay as downloaded; what differs is all here:
  - no AppleScript (it can run any command on the Mac) and it can only open the browser: Safari on a Mac,
    Chromium on Linux
  - the model is told about that browser only, not every app installed on this computer
  - scrolling works when the model leaves out dx or dy. TuriX tells the model both are optional, then refuses the
    scroll without them. The missing values are the ones TuriX's own scroll functions use
  - Claude models go through turix_claude.py, because TuriX's own Claude route is out of date
  - tokens of every model call are written to usage.jsonl, so the cost can be worked out
Usage: turix.py --task TEXT --steps N --model NAME --out DIR [--dry PICTURE]
--dry shows the model a saved picture and prints its actions. It touches nothing.
"""
import argparse, json, os, platform, sys, time
from pathlib import Path

MAC = platform.system() == 'Darwin'
BROWSER = 'Safari' if MAC else 'Chromium'
SRC = Path(os.environ.get('TURIX_SRC', Path.home() / 'turix/src'))
sys.path.insert(0, str(SRC)); sys.path.insert(0, str(SRC / 'examples'))
p = argparse.ArgumentParser()
for name in ('task', 'model', 'out'): p.add_argument('--' + name, required=True)
p.add_argument('--steps', type=int, required=True)
p.add_argument('--dry')
a = p.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

import src.agent.prompts as prompts
prompts.apps_message = f'The available apps in this macbook is: {BROWSER}' if MAC else (
    f'The available apps on this Linux machine are: {BROWSER}')
from src.agent.output_schemas import OutputSchemas
OutputSchemas.ACTION_SCHEMA['properties']['action']['items']['properties'].pop('run_apple_script')
import src.controller.views as views
for model in (views.ScrollUpAction, views.ScrollDownAction):
    for name, default in (('dx', -25), ('dy', 25)) if MAC else (('dx', -20), ('dy', 20)):
        field = model.model_fields[name]; field.default = default; field._attributes_set['default'] = default
    model.model_rebuild(force=True)
import main as turix
from langchain_core.callbacks import BaseCallbackHandler
from src.controller.service import Controller
from src.agent.views import ActionResult

class Usage(BaseCallbackHandler):
    def __init__(self, role): self.role = role; self.began = time.time()
    def on_chat_model_start(self, *args, **kw): self.began = time.time()
    def on_llm_end(self, response, **kw):
        self.save(getattr(response.generations[0][0].message, 'usage_metadata', None) or {})
    def save(self, u, began=None):
        with open(out / 'usage.jsonl', 'a') as f:
            f.write(json.dumps({'role': self.role, 'seconds': round(time.time() - (began or self.began), 1),
                                'in': u.get('input_tokens'), 'out': u.get('output_tokens')}) + '\n')

CLAUDE = a.model.startswith('claude-')
if CLAUDE:
    sys.path.insert(0, str(Path(__file__).parent))
    from turix_claude import Claude
    import src.agent.service as service
    plain = service.to_structured
    service.to_structured = lambda llm, schema, output: (
        llm.with_schema(schema) if isinstance(llm, Claude) else plain(llm, schema, output))
build = turix.build_llm
def build_llm(cfg, **kw):
    if CLAUDE: return Claude(a.model, os.environ['API_KEY'], Usage(cfg['role']).save)
    llm = build(cfg, **kw)
    llm.callbacks = [Usage(cfg['role'])]
    return llm
turix.build_llm = build_llm

class SafeController(Controller):
    def __init__(self): super().__init__(exclude_actions=['run_apple_script'])
    async def act(self, action, tree):
        chosen = action.model_dump(exclude_unset=True)
        if a.dry:
            print('ACTION', json.dumps(chosen), flush=True)
            return ActionResult(extracted_content='done', is_done='done' in chosen)
        app = (chosen.get('open_app') or {}).get('app_name')
        if app and app.strip().lower() not in (BROWSER.lower(), BROWSER.lower() + '.app'):
            return ActionResult(extracted_content=f'Only {BROWSER} is available', error=f'Only {BROWSER} is available')
        return await super().act(action, tree)
turix.Controller = SafeController
if a.dry:
    from PIL import Image
    from src.mac.tree import MacUITreeBuilder
    turix.has_screen_capture_permission = lambda: True   # a saved picture needs no screen access
    MacUITreeBuilder.capture_screenshot = lambda self: Image.open(a.dry).convert('RGB')

# TuriX's own example settings, with only the models, the task and the step limit filled in.
cfg = json.loads((SRC / 'examples/config.json').read_text())
for role in ('brain_llm', 'actor_llm', 'planner_llm', 'memory_llm'):
    cfg[role] = {'provider': 'turix', 'model_name': a.model, 'role': role,   # the key comes from API_KEY
                 'base_url': os.environ.get('MODEL_URL') or (
                     'https://api.anthropic.com' if CLAUDE else 'https://api.tokenfactory.nebius.com/v1')}
cfg['logging_level'] = 'INFO'
cfg['output_dir'] = str(out)
cfg['agent'].update(task=a.task, max_steps=a.steps)
(out / 'config.json').write_text(json.dumps(cfg, indent=2))
turix.main(str(out / 'config.json'))
