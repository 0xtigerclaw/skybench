"""Build the two independent Hub folders offline from the checked-out SkyBench revision."""
from pathlib import Path
import csv, subprocess, json, statistics, hashlib, re, importlib.util
import pyarrow as pa
import pyarrow.parquet as pq

from records import batches

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'dist'
SOURCE = HERE.parent
if not __debug__:
    raise RuntimeError("Run with assertions enabled")
if ROOT.exists():
    raise SystemExit("Build in a clean directory. Move hub/dist aside before rebuilding.")
SPACE = ROOT/'space'
DATA = ROOT/'dataset'
REV = subprocess.check_output(['git','rev-parse','HEAD'],cwd=SOURCE,text=True).strip()
GITHUB = 'https://github.com/0xtigerclaw/skybench/blob/'+REV+'/'
X = 'https://x.com/0xsuperagent/status/2136968574795501596'
def source(path):
    file = SOURCE/path
    if not file.resolve().is_relative_to(SOURCE) or file.is_symlink():
        raise ValueError(path)
    return file.read_bytes()
def write(dest,obj):
    dest.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
def parquet(name,rows):
    path=DATA/'data'/(name+'.parquet')
    pq.write_table(pa.Table.from_pylist(rows),path,compression='zstd')
    assert pq.read_table(path).to_pylist()==rows
    return 'data/'+path.name

for path in ['LICENSE','skybench.py','bench.js','SCORING.md']+['challenges/job-application/'+f for f in ('rules.py','page.html','challenge.json')]:
    target=DATA/path if path=='LICENSE' else DATA/'harness'/path
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(source(path))
(DATA/'data').mkdir()
(DATA/'eval.yaml').write_bytes(source('hub/eval.yaml'))
SPACE.mkdir()
for name in ('index.html','app.js','style.css','grading.js'):
    (SPACE/name).write_bytes(source('hub/space/'+name))
for path in ['sky.svg','mark.svg','fonts/instrument.woff2','fonts/OFL.txt']:
    (SPACE/path).parent.mkdir(exist_ok=True)
    (SPACE/path).write_bytes(source('docs/'+path))
(SPACE/'LICENSE').write_bytes(source('LICENSE'))
js=source('docs/board.js').decode()
(SPACE/'tiles.js').write_text(js.split('const $ =')[0]+re.search('const marks = [^;]+;',js)[0]+'\n')
# RESULTS.md spans all challenges. Regrade it with the complete source checkout
# before records.batches selects only CV runs for the Hub export.
spec=importlib.util.spec_from_file_location('skybench',SOURCE/'skybench.py')
sb=importlib.util.module_from_spec(spec)
spec.loader.exec_module(sb)
info,make,_,digest=sb.load('job-application')
fields=list(make(1)[1])
names=['First name','Last name','Email','Phone','City','Current job title','Current employer','Year you started your current job','Total years of full-time work','Highest level of education','Where you earned it','Skills','Open to relocating','Earliest start date','Referral code']
assert len(fields)==len(names)==15
labels=dict(zip(fields,names))
seeds={'practice':[1,*range(10001,10100)],'linux':[101,102,103,104,105],'macos':[2,4,5]}
sets=[]; tasks={}; answers={}
for split,numbers in seeds.items():
    inputs=[]; keys=[]
    for seed in numbers:
        cv,key=make(seed)
        assert seed not in tasks and list(key)==fields
        tasks[seed]=cv;answers[seed]=key
        inputs.append(dict(seed=seed,name=cv['name'],city=cv['city'],email=cv['email'],phone=cv['phone'],
            jobs=cv['jobs'],education=cv['education'],skills=cv['skills'],details=cv['details'],reference=cv['reference'],
            skill_options=cv['all_skills'],prompt=info['prompt'],limit_seconds=info['limit_seconds'],challenge_sha256=digest))
        keys.append(dict(seed=seed,**key))
    for table,rows in [('cvs',inputs),('answers',keys)]:
        sets.append([table,split,len(rows),parquet(table+'-'+split,rows)])
assert len(set(map(lambda cv:json.dumps(cv,sort_keys=True),tasks.values())))==108
boards=json.loads(source('docs/data.js').decode().split(' = ',1)[1].strip()[:-1])
reportOnly=set(re.findall("'(mac-freefall-[^']+)'",js))
assert reportOnly
published={r['file']:r for r in csv.DictReader(source('results/runs.csv').decode().splitlines())}
runs=[];checks=[];groups=[];seen=set()

def add_group(base, items, official=None):
    batch = []
    for path, record in items:
        r = record
        seed = r['seed']
        rid = Path(path).stem
        assert rid not in seen and seed in answers and seed not in seeds['practice']
        seen.add(rid)
        assert not sb.problems(r), path
        assert r['challenge'] == 'job-application' and r['machine']['os'] == base['platform']
        assert r['agent_version'] == base['agent_version']
        grade = sb.grade(answers[seed], r['answer'])
        raw_cost = (r['cost'] or {}).get('usd')
        cost = published[path]['cost_usd'] if official else raw_cost
        cost = None if cost in ('', None) else float(cost)
        if raw_cost is not None:
            assert abs(raw_cost - cost) < 0.000051
        basis = 'unreported' if cost is None else 'published_csv' if official else base['cohort']
        run = dict(**base, run_id=rid, seed=seed, model_id=r['model'], outcome=r['outcome'],
                   passed=r['passed'], fields_correct=sum(grade.values()), score=r['score'],
                   seconds=float(r['seconds']), cost_usd=cost, cost_source=basis,
                   estimated_cost_usd=sb.estimated_cost(path, cost),
                   billing=r['billing'], inference=r['runs_where'], help_count=r['helped'],
                   recorded_at=r.get('date'), source=GITHUB+path,
                   source_sha256=hashlib.sha256(source(path)).hexdigest())
        batch.append(run)
        runs.append(run)
        for field, ok in grade.items():
            actual = (r['answer'] or {}).get(field, '')
            result = ('no_draft' if r['answer'] is None else 'correct' if ok else
                      'omitted' if not str(actual).strip() else
                      'unsupported_referral' if field == 'referral_code' else 'wrong')
            checks.append(dict(run_id=rid, seed=seed, field=field, correct=ok, result=result))

    full = sum(r['passed'] for r in batch)
    total = sum(r['cost_usd'] for r in batch) if all(r['cost_usd'] is not None for r in batch) else None
    seconds = statistics.median(r['seconds'] for r in batch)
    correct = sum(r['fields_correct'] for r in batch)
    if official:
        assert full == official['full'] and len(batch) == official['n'] and correct == official['fields']
        assert round(seconds) == official['seconds']
        assert [r['fields_correct'] for r in batch] == official['runs']
    groups.append(dict(**base, attempts=len(batch), correct=full, fields_correct=correct,
                       median_seconds=seconds, total_usd=total,
                       estimated_cost_per_success_usd=sb.estimate_per_success(batch, full),
                       cost_per_success_usd=total/full if total is not None and full else None))


for board, platform in [('linux', 'Linux'), ('mac', 'macOS')]:
    for g in boards[board]:
        uid = re.sub('[^a-z0-9]+', '-', ('-'.join((board, g['key'], g['model']))).lower())
        base = dict(setup_id=uid, platform=platform, cohort='report' if uid in reportOnly else 'official',
                    agent=g['agent'], agent_version=g['version'], model=g['model'])
        items = []
        for a in g['attempts']:
            path = a['file']
            assert path.startswith('results/'+board+'/official/') and '..' not in path
            r = json.loads(source(path))
            assert r['seed'] in seeds[platform.lower()] and int(a['seed']) == r['seed']
            assert r['agent'] == g['key'] and published[path]['cost_usd'] == a['cost_usd']
            items.append((path, r))
        add_group(base, items, g)

# Require the same complete batches and duplicate checks as RESULTS.md.
assert sb.table() == (SOURCE/'RESULTS.md').read_text()
for base, items in batches(SOURCE, boards, sb):
    add_group(base, items)
assert len(checks) == len(fields)*len(runs)
assert len(groups) == len({g['setup_id'] for g in groups})
for table, rows in [('setups', groups), ('runs', runs), ('checks', checks)]:
    sets.append([table, 'published', len(rows), parquet(table, rows)])

example = next(r for r in runs if r['model']=='DeepSeek V4.1 Flash' and r['agent']=='Kalino'
               and r['cohort']=='official' and r['seed']==101)
saved = json.loads(source(example['source'][len(GITHUB):]))['answer']
assert saved['referral_code']=='FERN-4821' and saved['years_full_time']==answers[101]['years_full_time']=='12'
write(SPACE/'data.json',dict(revision=REV,post=X,sets=sets,labels=labels,info=info,seeds=seeds,cvs=tasks,
      answers=answers,groups=groups,runs=runs,checks=checks,example=example['run_id'],code=saved['referral_code']))

counts = {key: sum(r['cohort']==key for r in runs) for key in ('community','reproduced','report')}
for name, platform in [('linux','Linux'),('mac','macOS')]:
    counts[name] = sum(r['cohort']=='official' and r['platform']==platform for r in runs)
counts.update(setups=len(groups), runs=len(runs), checks=len(checks))
values = {k: f'{v:,}' for k,v in counts.items()}
values.update(revision=REV, short=REV[:7])
for src, dest in [('dataset.md', DATA), ('space/README.md', SPACE)]:
    template = (HERE/src).read_text()
    (dest/'README.md').write_text(re.sub(r'@(\w+)@', lambda m: values[m[1]], template))
print(REV, counts)
