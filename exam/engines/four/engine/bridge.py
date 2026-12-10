import hashlib,json,queue,re,subprocess,threading
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent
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

