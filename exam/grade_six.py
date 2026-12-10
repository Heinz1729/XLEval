"""Six-case native grading. Keep the two frozen graders in independent processes."""
import argparse, hashlib, json, statistics, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parent
NAMES=[f"Case{i}.xlsx" for i in range(1,7)]
def read(p):return json.loads(p.read_bytes())
def save(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def span(vals):
    return dict(median=statistics.median(vals),low=min(vals),high=max(vals))
def run(src,out,public,runs,replay,preflight=None):
    hashes={name:digest(src/name) for name in NAMES if (src/name).is_file()}
    if preflight:
        receipt=read(preflight)
        if not receipt['public'] or receipt['files']!=hashes or len(receipt['cases'])!=6:
            raise ValueError('Public check does not match submitted workbook hashes')
    if out.exists() and any(out.iterdir()):raise ValueError('Choose an empty output directory')
    if src.resolve()==out.resolve():raise ValueError('Output must differ from submission')
    if not public and not (ROOT/'engines/four/audit/regression_paths.json').is_file():
        raise ValueError('The candidate package supports --public. The organizer package includes formal assessment.')
    old=read(replay/'summary.json') if replay else None
    if old and (old['files']!=hashes or old['public']!=public or len(old['rounds'])!=runs):
        raise ValueError('Replay mode, workbook hashes, or round count differs')
    rounds=[]
    for r in range(1,runs+1):
        dest=out/f'round{r}';cases=[]
        for folder,script,flag in [('two','grade.py','--development'),('four','grade_four.py','--public')]:
            if public and folder=='two':script,flag='preflight.py',None
            cmd=[sys.executable,'-X','utf8','-B',str(ROOT/'engines'/folder/script),str(src),'--out',str(dest/folder)]
            if public and flag:cmd.append(flag)
            source=replay/f'round{r}'/folder if replay else dest/folder
            if replay:cmd.extend(['--replay',str(source)])
            subprocess.run(cmd,check=True)
            part=read(dest/folder/'score.json')
            for case in part['cases']:
                n=case['case']
                if NAMES[n-1] in hashes:
                    raw=read(source/f'Case{n}.json')
                    env=raw['environment']
                    if env.get('excel')!='16.0 build 19127' or not env.get('singleThread'):
                        raise ValueError('Unexpected Excel build or threading')
                if not case['eligible']:case['cost']=None
                cases.append(case)
        cases.sort(key=lambda x:x['case'])
        if [x['case'] for x in cases]!=list(range(1,7)):raise ValueError('Incomplete case map')
        rounds.append(dict(round=r,cases=cases,**{k:sum(x[k] for x in cases) for k in ('business','performance','total')}))
    summaries=[]
    for idx in range(6):
        vals=[doc['cases'][idx] for doc in rounds]
        costs=[x.get('cost') for x in vals]
        rec=dict(case=idx+1,eligible=all(x['eligible'] for x in vals),costs=costs,target=vals[0].get('target'))
        for field in ('business','performance','total','incremental_ms','rebuild_ms'):
            v=[x[field] for x in vals if x.get(field) is not None];rec[field]=span(v) if v else None
        summaries.append(rec)
    summary=dict(version='8.7.3',public=public,files=hashes,rounds=rounds,cases=summaries,**{key:span([r[key] for r in rounds]) for key in ('business','performance','total')})
    if old is not None and old!=summary:raise ValueError('Replay score mismatch')
    save(out/'summary.json',summary)
    print('Six-case median:',round(summary['total']['median'],2),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('submission',type=Path);p.add_argument('--out',required=True,type=Path)
    p.add_argument('--public',action='store_true');p.add_argument('--runs',choices=[1,3],type=int);p.add_argument('--replay',type=Path);p.add_argument('--preflight',type=Path,help='Match the organizer-recorded public summary to the submitted workbook bytes')
    a=p.parse_args();runs=a.runs or (len(read(a.replay/'summary.json')['rounds']) if a.replay else 1 if a.public else 3)
    if runs not in (1,3):p.error('Use one or three runs')
    if a.submission.is_dir():return run(a.submission,a.out,a.public,runs,a.replay,a.preflight)
    with TemporaryDirectory() as t,ZipFile(a.submission) as z:
        src=Path(t)
        for name in NAMES:
            members=[x for x in z.infolist() if Path(x.filename).name==name]
            if len(members)>1:raise ValueError('Duplicate '+name)
            if members:
                if members[0].file_size>80*1024**2:raise ValueError('Workbook size exceeds limit')
                (src/name).write_bytes(z.read(members[0]))
        run(src,a.out,a.public,runs,a.replay,a.preflight)
if __name__=='__main__':main()

