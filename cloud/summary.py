"""Adds the cost to Modal results and prints one line for each. Usage: summary.py FOLDER..."""
import json, subprocess, sys
from pathlib import Path
PRICES = {'claude-opus-5-6': (4, 20), 'zai-org/GLM-5.3-Flash': (.15, .5), 'nvidia/Nemotron-3.5-Super-VL': (.3, .9),
          'thinkingmachines/Inkling-2-Small': (.3, 1), 'deepseek-ai/DeepSeek-V4.1-Flash-1017': (.3, 1.2),
          'Qwen/Qwen3.8-27B': (.45, 3), 'meta-models/muse-spark-open': (1.25, 4.25), 'zai-org/GLM-5.4': (1.4, 4.4),
          'moonshotai/Kimi-K3.1-Pro': (2, 10),
          # These run on our own rented graphics card, so there is no price per word.
          'microsoft/Mage-VL-Cowork': (0, 0), 'microsoft/Mage-VL-Cowork-qwen-form': (0, 0), 'Qwen/Qwen3.5-9B': (0, 0)}
for folder in map(Path, sys.argv[1:]):
    files = list(folder.glob('*-*-[0-9]*.json'))
    if not files: print(folder.name, 'NO RESULT'); continue
    r = json.loads(files[0].read_text()); p = PRICES[r['model']]
    log = next((f for f in (folder / 'calls.jsonl', folder / 'log/usage.jsonl') if f.exists()), None)
    calls = [json.loads(x) for x in log.read_text().splitlines()] if log else []
    # Claude counts stored text apart from new text. All of it is charged here at full price, as the rules say.
    a = sum(c.get(k) or 0 for c in calls for k in ('in', 'cache_read', 'cache_write'))
    b = sum(c.get('out') or 0 for c in calls)
    if calls and r['cost'] is None:
        subprocess.run([sys.executable, 'skybench.py', 'cost', files[0], '--tokens-in', str(a), '--tokens-out', str(b),
                        '--price-in', str(p[0]), '--price-out', str(p[1])], check=True, stdout=subprocess.DEVNULL)
    names = sorted({c['answered_by'] for c in calls if c.get('answered_by')})
    waited = sum(c.get('waited') or 0 for c in calls)
    bad = sum(1 for c in calls if c.get('status', 200) != 200)
    print(f"{r['agent']:9} {r['model']:38} seed {r['seed']} {r['outcome']:11} {r['score']:5} right {sum(r['checks'].values()):2}/{len(r['checks'])} "
          f"{r['seconds']:6}s calls {len(calls):2} failed {bad} waited {waited:.0f}s ${(a*p[0]+b*p[1])/1e6:.3f} answered by {names}")
