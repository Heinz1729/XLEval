"""Public two-case entry; use the original v8.7.1 native public measurement and pricing."""
from pathlib import Path
import argparse,hashlib,json
from public_check import measure,price,load,save,sha
ROOT=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--replay',type=Path);a=p.parse_args()
    if a.out.exists() and any(a.out.iterdir()):raise ValueError('Choose an empty output directory')
    paths=load(ROOT/'public_paths.json');spec=load(ROOT/'public_budgets.json');rows=[]
    for c in (2,3):
        book=a.source/f'Case{c}.xlsx'
        if not book.exists():
            rows.append(dict(case=c,eligible=False,business=0,performance=0,total=0,violations=['missing workbook']))
            continue
        ps=paths[str(c)];name=f'Case{c}.json'
        inputs=hashlib.sha256(json.dumps(ps).encode()).hexdigest()
        if a.replay:
            raw=load(a.replay/name)
            if raw['book']!=sha(book) or raw['inputs']!=inputs:raise ValueError('Book or scenario mismatch')
        else:
            raw=measure(c,book,ps);raw['inputs']=inputs;save(a.out/name,raw)
        rows.append(price(c,raw,ps,spec[str(c)]['target'],spec[str(c)]['budget']))
    save(a.out/'score.json',dict(cases=rows,**{k:sum(r[k] for r in rows) for k in ('business','performance','total')}))
if __name__=='__main__':main()

