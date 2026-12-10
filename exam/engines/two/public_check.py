import argparse,hashlib,json,math,queue,re,statistics,subprocess,sys,threading
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from model import initial,observation,advance,legal
ROOT=Path(__file__).resolve().parent

def load(p):return json.loads(p.read_bytes())

def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=1,allow_nan=False),encoding='utf8')

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def check_book(book):
    with ZipFile(book) as z:
        if len(z.infolist())>2000 or sum(x.file_size for x in z.infolist())>80*1024**2:raise ValueError('Workbook size exceeds limit')
        for name in z.namelist():
            if any(s in name.lower() for s in ('vbaproject','externallinks/','connections.xml','querytables/','embeddings/','macrosheets/','webextensions/','activex/')):raise ValueError('External or active content')
            if name.endswith('.rels') and b'TargetMode="External"' in z.read(name):raise ValueError('External relationship')
            if name.startswith('xl/') and name.endswith('.xml') and ('worksheets/' in name or name=='xl/workbook.xml'):
                for el in ET.fromstring(z.read(name)).iter():
                    if el.tag.split('}')[-1] in ('f','definedName') and re.search(r'\b(NOW|TODAY|RAND|RANDARRAY|RANDBETWEEN|WEBSERVICE|RTD|CALL|REGISTER\.ID|GET\.CELL|GET\.WORKBOOK|INDIRECT\.EXT|INFO|CELL|PY|STOCKHISTORY)\s*\(|\[[^\]]+\.xlsx?\]|[|][^!]*!',el.text or '',re.I):raise ValueError('External or nondeterministic formula')

class Excel:
    def __init__(self,book,case):
        self.proc=subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(ROOT/'native.ps1'),str(book.resolve()),str(case)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace',bufsize=1)
        self.lines=queue.Queue()
        def pump():
            for line in self.proc.stdout:self.lines.put(line)
            self.lines.put(None)
        threading.Thread(target=pump,daemon=True).start()
        try:self.environment=self.read()
        except BaseException:self.close();raise
    def read(self):
        try:line=self.lines.get(timeout=160)
        except queue.Empty:raise RuntimeError('Excel session timed out')
        if not line:raise RuntimeError('Excel session ended')
        v=json.loads(line.lstrip('\ufeff'))
        if 'error' in v:raise RuntimeError(v['error'])
        return v
    def send(self,**msg):
        self.proc.stdin.write(json.dumps(msg)+'\n');self.proc.stdin.flush()
        return self.read()
    def close(self):
        try:self.proc.stdin.close();self.proc.wait(timeout=15)
        except (OSError,subprocess.TimeoutExpired):self.proc.kill();self.proc.wait()

def measure(case,book,scenarios):
    check_book(book);xl=Excel(book,case)
    raw=dict(book=sha(book),environment=xl.environment,episodes=[])
    try:
        for path in scenarios:
            xl.send(op='reset');state=initial(case);episode=[]
            for t in range(24):
                row=observation(case,t,path,state)
                record=xl.send(op='step',row=row)
                episode.append(dict(row=row,**record))
                ok=record['formula'] and legal(case,row,record['action']) and record['stable']
                state,_=advance(case,row,[int(x) for x in record['action']] if ok else [0]*(1 if case==2 else 4),state)
            raw['episodes'].append(episode)
    finally:xl.close()
    return raw

def price(case,raw,scenarios,target,budget):
    if len(raw['episodes'])!=len(scenarios):raise ValueError('Episode count')
    violations=[];costs=[];incremental=[];full=[];components={};traces=[];observed={}
    for i,(path,ep) in enumerate(zip(scenarios,raw['episodes'],strict=True)):
        if len(ep)!=24:raise ValueError('Incomplete episode')
        st=initial(case);cost=0;trajectory=[];history=[]
        for t,rec in enumerate(ep):
            row=observation(case,t,path,st)
            if row!=rec['row']:raise ValueError('State replay mismatch')
            a=rec['action'];ok=rec['formula'] and rec['stable'] and legal(case,row,a)
            if not ok:violations.append([i+1,t+1,'illegal, unstable or missing native formula'])
            act=[int(x) for x in a] if ok else [0]*(1 if case==2 else 4)
            history.append(tuple(row));key=tuple(history)
            if key in observed and act!=observed[key]:violations.append([i+1,t+1,'same information, different action'])
            observed[key]=act
            st,parts=advance(case,row,act,st);cost+=sum(parts.values())
            for name,v in parts.items():components[name]=components.get(name,0)+v
            if len(rec['full'])!=(3 if t==23 else 0) or any(not math.isfinite(x) or x<=0 for x in [rec['inc'],*rec['full']]):raise ValueError('Invalid timing')
            incremental.append(rec['inc']);full.extend(rec['full']);trajectory.append(act)
        costs.append(cost);traces.append(trajectory)
    ci=sum(costs);inc=statistics.median(incremental);reb=statistics.median(full)
    if target<=0 or ci<=0:raise ValueError('Invalid cost anchor')
    business=700*min(1,target/ci) if not violations else 0
    perf=300*(.65*min(1,budget['inc']/inc)+.35*min(1,budget['full']/reb)) if not violations else 0
    return dict(case=case,eligible=not violations,cost=ci,by_scenario=costs,components=components,target=target,
                business=business,performance=perf,total=business+perf,incremental_ms=inc,rebuild_ms=reb,
                violations=violations,trace=hashlib.sha256(json.dumps(traces).encode()).hexdigest())

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Public native Excel preflight. Use the original v8.7 candidate kit with this overlay.')
    p.add_argument('submission',type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--replay',type=Path)
    a=p.parse_args()
    if a.out.exists() and any(a.out.iterdir()):p.error('Output must be new or empty')
    scenario=load(ROOT/'public_paths.json')
    for case,target,budget in [(2,6506,dict(inc=.22,full=.20)),(3,5820,dict(inc=.31,full=.33))]:
        book=a.submission/f'Case{case}.xlsx';paths=scenario[str(case)];name=f'Case{case}.json'
        if a.replay:raw=load(a.replay/name)
        else:raw=measure(case,book,paths)
        if raw['book']!=sha(book):raise ValueError('Wrong workbook hash')
        key=hashlib.sha256(json.dumps(paths).encode()).hexdigest()
        if 'inputs' in raw and key!=raw['inputs']:raise ValueError('Wrong input paths')
        raw['inputs']=key;save(a.out/name,raw)
        g=price(case,raw,paths,target,budget);save(a.out/f'Case{case}_score.json',g)
        print('Case',case,'eligible',g['eligible'],'operating points',g['business'],'calculation points',g['performance'],'first error',g['violations'][:1])
