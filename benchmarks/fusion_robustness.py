"""Paired image-level test benchmark. Locks precede test; each score is computed once.

From the repo root use --help. Stage untouched inputs at data/raw/{validation,test}/<sample_id>
and publisher SHA-256 inventories at outputs/{validation,test}-sources/<dataset>.json.
"""
import argparse
import csv
import hashlib
import json
import platform
import sqlite3
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from importlib.metadata import version
from PIL import features
from pathlib import Path
from time import monotonic

import yaml

from aletheia.analyzers.ai_deep import AIDeepAnalyzer
from aletheia.analyzers.registry import create_analyzer
from aletheia.attacks.suite import apply_profile, list_profiles
from aletheia.core.io import decode_image
from aletheia.core.metrics import image_metrics
from aletheia.fusion import mean_score

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ('casia2', 'autosplice', 'comofod', 'cocoglide')
METHODS = ('jpeg_struct', 'copymove_noise', 'ai_deep', 'without_ai', 'with_ai')
SIZES = {'casia2': 7601, 'autosplice': 876, 'comofod': 320, 'cocoglide': 1024}
CHECKSUM = 'acbce2c73311ac2df081329369f55ebdedea7571530fc9a85e0c499ab2346b89'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest(ds, split):
    path = ROOT / 'data/splits' / f'{ds}.csv'
    with path.open(encoding='utf8', newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['split'] == split]
    return path, {r['sample_id']: r['source_group'] for r in rows}


def inputs(ds, split):
    _, groups = manifest(ds, split)
    src = ROOT / 'outputs' / f'{split}-sources' / f'{ds}.json'
    inv = json.loads(src.read_bytes()); hashes = {r['sample_id']: r['sha256'] for r in inv['files']}
    directory = ROOT / 'data/raw' / split
    if (len(hashes) != len(inv['files']) or hashes.keys() != groups.keys() or
        len(groups) != (SIZES[ds] if split == 'test' else 80)):
        raise ValueError(f'{ds}/{split}: source inventory differs from frozen manifest')
    for sid in sorted(groups):
        path = directory / sid
        label = int((path.stem.endswith('_F') if ds == 'comofod' else sid.split('/')[1] in ('Tp','manipulated')))
        yield sid, path, label, hashes[sid]


def threshold(pairs):
    """Maximize F1 at distinct observed scores; ties choose the highest threshold."""
    counts = defaultdict(lambda: [0, 0]); positives = negatives = 0
    for s, y in pairs:
        if s is None: continue
        counts[s][y] += 1; positives += y; negatives += 1-y
    if not positives or not negatives: return None
    best = None; num = 0; den = 1; tp = fp = 0
    for t in sorted(counts, reverse=True):
        n, p = counts[t]; tp += p; fp += n
        d = positives + tp + fp
        if best is None or tp*den > num*d:
            best, num, den = t, tp, d
    return best


def combined(j, c, a):
    return j, c, a, mean_score((j, c))[0], mean_score((j, c, a))[0]


def validate_weights(path):
    if sha(path.read_bytes()) != CHECKSUM:
        raise ValueError('checkpoint differs from the frozen RGB+SRM e009 weights')


def init_worker():
    global jpeg, cm
    jpeg, cm = create_analyzer('jpeg_struct'), create_analyzer('copymove_noise')


def classical(raw):
    image = decode_image(raw)
    return jpeg.analyze(image).score, cm.analyze(image).score


def score(db, ds, split, profile, ai, pool, workers):
    seen = dict(db.execute('select sid,source_hash from scores where dataset=? and split=? and profile=?',(ds,split,profile)))
    pending = {}; start = monotonic(); total = 0; saved = len(seen)
    def drain():
        nonlocal saved
        done, _ = wait(pending, return_when=FIRST_COMPLETED)
        batch = []
        for future in done:
            sid, label, source_hash, input_hash, a = pending.pop(future); j,c = future.result()
            batch.append((ds,split,profile,sid,label,source_hash,input_hash,j,c,a))
        with db: db.executemany('insert into scores values (?,?,?,?,?,?,?,?,?,?)',batch)
        saved += len(batch)
        if saved // 500 != (saved-len(batch)) // 500:
            print(f'{ds}/{profile}: {saved} saved',flush=True)
    for sid,path,label,source_hash in inputs(ds,split):
        total += 1
        if sid in seen:
            if seen[sid] != source_hash: raise ValueError(f'stale source: {sid}')
            continue
        raw = path.read_bytes()
        if sha(raw) != source_hash: raise ValueError(f'wrong bytes: {sid}')
        image = apply_profile(profile, decode_image(raw)); fut = pool.submit(classical, image.raw_bytes)
        pending[fut] = sid,label,source_hash,(source_hash if profile=='none' else sha(image.raw_bytes)),ai.analyze(image).score
        if len(pending)>=workers*2: drain()
    while pending: drain()
    count = db.execute('select count(*) from scores where dataset=? and split=? and profile=?',(ds,split,profile)).fetchone()[0]
    if count != total: raise ValueError(f'incomplete {ds}/{profile}')
    print(f'COMPLETE {ds}/{split}/{profile}: {count} rows ({monotonic()-start:.1f}s)',flush=True)


def locks(db, ds, ai_threshold):
    source = 'autosplice' if ds=='cocoglide' else ds
    if source=='comofod':
        rows = list(db.execute("select label,j,c,a from scores where dataset='comofod' and split='validation' and profile='none'"))
        if len(rows)!=80: raise ValueError('missing CoMoFoD validation records')
        y=[r[0] for r in rows]; scores=[combined(*r[1:]) for r in rows]
    else:
        folder = ROOT/'outputs/fusion-validation-e009'/source
        with (folder/'scores.csv').open(encoding='utf8',newline='') as f: rows=list(csv.DictReader(f))
        _, expected=manifest(source,'validation')
        if len(rows)!=len(expected) or {r['sample_id'] for r in rows}!=expected.keys(): raise ValueError('incomplete validation cache')
        y=[int(r['label']) for r in rows]; scores=[combined(*(float(r[k]) if r[k] else None for k in METHODS[:3])) for r in rows]
    result={}
    for ix,name in enumerate(METHODS):
        t=threshold((s[ix],label) for s,label in zip(scores,y)); origin=source+'/validation:max_f1_highest_on_tie'
        if source!='comofod' and name in METHODS[-2:]:
            locked=yaml.safe_load((folder/f'locked_{name}.yaml').read_bytes()); old=locked['thresholds']['fusion']
            if t!=old or locked['provenance']['scores_sha256']!=sha((folder/'scores.csv').read_bytes()):raise ValueError(f'validation lock changed: {source}/{name}')
        if name=='ai_deep':t,origin=ai_threshold,'checkpoint:autosplice/validation'
        if t is None:t,origin=.5,'default_no_validation_evidence'
        result[name]={'threshold':t,'origin':origin}
    return result


def write_csv(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def summarize(db, directory, frozen):
    baseline=[];robust=[]; refs={}; profiles=list_profiles()
    for ds in DATASETS:
        _,groups=manifest(ds,'test')
        for profile in profiles:
            rows=list(db.execute('select sid,label,j,c,a from scores where dataset=? and split=? and profile=? order by sid',(ds,'test',profile)))
            if not rows:continue
            if {r[0] for r in rows}!=groups.keys():continue  # only publish complete cells
            values=[combined(*r[2:]) for r in rows];ids=[r[0] for r in rows];labels=[r[1] for r in rows]
            counts=[Counter(sum(v is not None for v in vs[:n]) for vs in values) for n in (2,3)]
            for ix,name in enumerate(METHODS):
                lock=frozen[ds][name];t=lock['threshold'];vs=[v[ix] for v in values];avail=[i for i,v in enumerate(vs) if v is not None];
                def metrics(ii,s):return image_metrics([labels[i] for i in ii],[s[i] for i in ii],t) if ii else dict(auc=None,f1=None,accuracy=None)
                m=metrics(avail,vs); entry=dict(dataset=ds,profile=profile,method=name,total=len(rows),scored=len(avail),abstained=len(rows)-len(avail),threshold=t,threshold_source=lock['origin'],auc=m['auc'],f1=m['f1'],accuracy=m['accuracy'],contributors_histogram=json.dumps(counts[ix-3],sort_keys=True) if ix>=3 else '')
                if profile=='none':baseline.append(entry);refs[ds,name]=(vs,m,ids); continue
                old,bm,baseline_ids=refs[ds,name];assert ids==baseline_ids
                common=[i for i in avail if old[i] is not None];before=metrics(common,old);after=metrics(common,vs)
                entry.update(delta_scored=len(avail)-sum(x is not None for x in old),paired_n=len(common))
                for key in m:
                    entry['delta_'+key]=m[key]-bm[key] if m[key] is not None and bm[key] is not None else None
                    entry['paired_delta_'+key]=after[key]-before[key] if after[key] is not None and before[key] is not None else None
                robust.append(entry)
    if baseline:write_csv(directory/'baseline.csv',baseline)
    if robust:write_csv(directory/'robustness.csv',robust)
    return len(baseline),len(robust)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--checkpoint',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True);parser.add_argument('--workers',type=int,default=6);args=parser.parse_args();validate_weights(args.checkpoint)
    if args.workers<1:parser.error('--workers must be positive')
    directory=args.output_dir.resolve();directory.mkdir(exist_ok=True,parents=True);db=sqlite3.connect(directory/'scores.sqlite');db.execute('pragma journal_mode=WAL');db.execute('pragma synchronous=NORMAL')
    db.execute('create table if not exists scores(dataset text, split text, profile text, sid text,label integer,source_hash text,input_hash text,j real,c real,a real,primary key(dataset,split,profile,sid)) without rowid')
    ai=AIDeepAnalyzer.from_checkpoint(args.checkpoint,device='cpu');env={'git_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'python':platform.python_version(),'versions':{p:version(p) for p in ('numpy','torch','pillow')},'checkpoint_sha256':CHECKSUM,'conditions':list(list_profiles()),'manifests':{ds:sha(manifest(ds,'test')[0].read_bytes()) for ds in DATASETS},'metric_scope':'image-level, simulated screen recapture; no pixel claims','profile_source_sha256':sha((ROOT/'src/aletheia/attacks/suite.py').read_bytes()),'runner_sha256':sha(Path(__file__).read_bytes())}
    def record(path,data):
        if path.exists() and json.loads(path.read_bytes())!=data:raise ValueError(f'changed provenance: {path}; use fresh output directory')
        path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    env['jpeg_codec'] = features.version_codec('jpg')
    record(directory/'provenance.json',env)
    with ProcessPoolExecutor(args.workers,initializer=init_worker) as pool:
        score(db,'comofod','validation','none',ai,pool,args.workers)
        thresholds={ds:locks(db,ds,ai.image_threshold) for ds in DATASETS};record(directory/'locks.json',thresholds)
        for profile in list_profiles():
            for ds in DATASETS:
                score(db,ds,'test',profile,ai,pool,args.workers);counts=summarize(db,directory,thresholds)
        if counts!=(20,120):raise ValueError(f'incomplete benchmark: {counts}')
    db.execute('pragma wal_checkpoint(TRUNCATE)');db.close();print('ALL_COMPLETE 20 baseline + 120 robustness rows',flush=True)

if __name__=='__main__':main()
