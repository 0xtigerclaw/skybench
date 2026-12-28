"""Exercise all viewer configurations locally without fetching anything from the Hub."""
from pathlib import Path
import os, tempfile
ROOT=Path(__file__).resolve().parent/'dist'
with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(HF_HOME=tmp,HF_HUB_OFFLINE='1',HF_DATASETS_DISABLE_PROGRESS_BARS='1')
    import datasets, yaml, json, collections
    data=json.loads((ROOT/'space/data.json').read_text())
    def card(k):
        return yaml.safe_load((ROOT/k/'README.md').read_text().split('---')[1])
    assert card('space')['sdk']=='static' and (ROOT/'space'/card('space')['app_file']).exists()
    repo=str(ROOT/'dataset')
    assert set(datasets.get_dataset_config_names(repo))=={'cvs','answers','setups','runs','checks'}
    for name in card('dataset')['configs']:
        cfg=name['config_name']
        ds=datasets.load_dataset(repo,cfg)
        for split,rows in ds.items():
            expected=next(n for table,s,n,path in data['sets'] if (table,s)==(cfg,split))
            assert expected==len(rows)
            if cfg in ['runs','setups','checks']:
                assert list(rows)==data['groups' if cfg=='setups' else cfg]
            else:
                for row in rows:
                    seed=str(row.pop('seed'))
                    if cfg=='answers': assert row==data['answers'][seed]
                    else:
                        del row['prompt'],row['limit_seconds'],row['challenge_sha256']
                        row['all_skills']=row.pop('skill_options')
                        assert row==data['cvs'][seed]
            print(cfg,split,len(rows))
    run_ids={r['run_id'] for r in data['runs']}
    assert len(run_ids)==len(data['runs'])
    assert collections.Counter(c['run_id'] for c in data['checks'])=={rid:15 for rid in run_ids}
    assert sum(g['attempts'] for g in data['groups'])==len(run_ids)
    assert len(data['sets']) == 9
    assert not (set(data['seeds']['practice']) & {r['seed'] for r in data['runs']})
    code=(ROOT/'dataset/README.md').read_text().split('```python')[1].split('```')[0]
    exec(code.replace('"0xtigerclaw/skybench"',repr(repo)))
    assert passes==4 and len(sample)==5
