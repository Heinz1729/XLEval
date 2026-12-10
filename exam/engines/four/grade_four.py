"""Grade the four v8.7.2 pilot cases through one native Excel or recorded-evidence entry."""
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import argparse,hashlib,json,math,sys
from engine.bridge import check_book,Excel
from engine.optimum import solve
from student.model import CASES,initial,observation,options,transition
ROOT=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def save(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=1),encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inputs(ps):return hashlib.sha256(json.dumps(ps,separators=(',',':')).encode()).hexdigest()
def settle(c,row,rec):
    valid=options(c,row);out=rec['action']
    numeric=len(out)==4 and all(type(x) in (int,float) and math.isfinite(x) and x==int(x) for x in out)
    a=tuple(map(int,out[:1 if c==1 else 2])) if numeric else ()
    if a not in valid:a=valid[0];numeric=False
    state,expected,cost=transition(c,row,a)
    ok=bool(numeric and tuple(out)==expected and rec['formula'] and rec['stable'])
    return state,cost,ok
def measure(c,book,ps):
    check_book(book);xl=Excel(book,3);eps=[]
    try:
        for p in ps:
            xl.send(op='reset');s=initial(c);ep=[]
            for t,event in enumerate(p):
                row=observation(c,t,event,s);rec=xl.send(op='step',row=row);s,_,_=settle(c,row,rec)
                ep.append(dict(row=list(row),**rec))
            eps.append(ep)
    finally:xl.close()
    return dict(book=sha(book),inputs=inputs(ps),environment=xl.environment,episodes=eps)
def score(c,book,ps,raw,target,budget):
    assert raw['book']==sha(book) and raw['inputs']==inputs(ps)
    assert raw['environment']['excel']=='16.0 build 19127' and raw['environment']['singleThread']
    times=[];full=[];bad=[];costs=[];actions={};assert len(raw['episodes'])==len(ps)==6
    for j,(path,ep) in enumerate(zip(ps,raw['episodes'],strict=True)):
        s=initial(c);cost=0;assert len(ep)==len(path)==24
        for t,(event,rec) in enumerate(zip(path,ep,strict=True)):
            row=observation(c,t,event,s);assert list(row)==rec['row']
            s,period,ok=settle(c,row,rec);cost+=period
            if not ok:bad.append([j+1,t+1,'action, formula, stability or settlement'])
            key=tuple(map(tuple,path[:t+1]));action=rec['action']
            if key in actions and actions[key]!=action:bad.append([j+1,t+1,'different action after identical history'])
            actions[key]=action
            assert len(rec['full'])==(3 if t==23 else 0)
            assert all(math.isfinite(x) and x>0 for x in [rec['inc'],*rec['full']])
            times.append(rec['inc']);full.extend(rec['full'])
        costs.append(cost)
    actual=sum(costs);i=median(times);f=median(full)
    if not bad:assert actual>=target
    business=0 if bad else 700*target/actual
    performance=0 if bad else 300*(.65*min(1,budget[0]/i)+.35*min(1,budget[1]/f))
    return dict(case=c,eligible=not bad,cost=actual if not bad else None,by_path=costs if not bad else None,target=target,business=business,performance=performance,total=business+performance,incremental_ms=i,rebuild_ms=f,violations=bad)
def grade(src,out,public=False,replay=None):
    if out.exists() and any(out.iterdir()):raise ValueError('Choose a new or empty output directory')
    out.mkdir(parents=True,exist_ok=True);budgets=load(ROOT/'student/budgets.json')
    scenarios=load(ROOT/('student/public_paths.json' if public else 'audit/regression_paths.json'));results=[]
    for c in CASES:
        ps=scenarios[str(c)];book=src/f'Case{c}.xlsx'
        if not book.exists():results.append(dict(case=c,eligible=False,cost=None,business=0,performance=0,total=0,violations=['missing workbook']));continue
        proof=solve(c,ps);name=f'Case{c}.json'
        if replay:raw=load(replay/name)
        else:raw=measure(c,book,ps);save(out/name,raw)
        results.append(score(c,book,ps,raw,proof['target'],budgets[str(c)]))
    doc=dict(public=public,cases=results,**{k:sum(x[k] for x in results) for k in ('business','performance','total')})
    save(out/'score.json',doc);return doc
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('submission',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--public',action='store_true');p.add_argument('--replay',type=Path)
    a=p.parse_args()
    if a.submission.is_file():
        with ZipFile(a.submission) as z,TemporaryDirectory() as temp:
            src=Path(temp)
            for c in CASES:
                name=f'Case{c}.xlsx';members=[i for i in z.infolist() if Path(i.filename).name==name]
                if len(members)>1:raise ValueError('Duplicate '+name)
                if members:
                    if members[0].file_size>80_000_000:raise ValueError('Oversized workbook')
                    (src/name).write_bytes(z.read(members[0]))
            d=grade(src,a.out,a.public,a.replay)
    else:d=grade(a.submission,a.out,a.public,a.replay)
    print([(z['case'],z['eligible'],z['cost'],round(z['business'],2),round(z['performance'],2)) for z in d['cases']],flush=True)
