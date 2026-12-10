"""v8.7.2 pilot: official public transitions. Zero-based Python data map to Policy!A:V."""
from functools import lru_cache
from itertools import product
CASES=(1,4,5,6)
NAMES={1:'急诊互援',4:'连续排班',5:'分层复核',6:'双路守塔'}
def initial(c):return {1:(1,),4:(0,0),5:(3,),6:(0,3)}[c]
def ring(i,j):return min(abs(i-j),8-abs(i-j))
def observation(c,t,event,state):
    row=[t+1]+list(event)+[0]*(21-len(event))
    row[17:17+len(state)]=state
    if c==5:row[18]=min(5,state[0]+row[19])
    return tuple(row)

@lru_cache(maxsize=4096)
def exposure(row):
    xs=row[1:9];ys=row[9:17]
    ranked=sorted(range(8),key=lambda i:(-xs[i],i))
    return tuple(xs[i]*(8-ranked.index(i))+ys[i] for i in range(8))

def options(c,r):
    if c==1:return [(j,) for j in range(1,9) if ring(j,r[17])<=2]
    if c==4:return [(p,q) for p,q in product((0,1),repeat=2) if (not p or r[17]<3) and (not q or r[18]<2)]
    if c==5:return [(p,q) for p in range(9) for q in range(9) if (p!=q or p==0) and 2*(p>0)+(q>0)<=r[18]]
    return [(side,units) for side in (-1,0,1) for units in range(3) if units+int(side*r[17]==-1)<=r[18]]

def transition(c,r,action):
    """Return next state, all four model outputs, and period costs including any terminal item."""
    if c==1:
        j,=action;travel=ring(j,r[17]);gaps=[]
        for i in range(1,9):
            distance=ring(i,j);extra=4 if distance==0 else int(distance==1)
            gaps.append(max(0,r[i]-r[i+8]-extra))
        outputs=(j,travel,sum(gaps),max(gaps))
        return (j,),outputs,1+2*travel+4*sum(gaps)+2*max(gaps)
    p,q=action
    if c==4:
        need,capacity,agency=r[1:4];a,b=r[17:19]
        shifts=((a+1)*p,(b+1)*q)
        outsource=max(0,need-capacity-4*p-3*q)
        fatigue=sum(z*z for z in shifts)
        return shifts,(p,q,outsource,fatigue),1+outsource*agency+2*p+q+fatigue
    if c==5:
        scores=exposure(r);remaining=r[18]-2*(p>0)-(q>0)
        residual=sum(scores)-(scores[p-1] if p else 0)-(scores[q-1]//2 if q else 0)
        return (remaining,),(p,q,residual,remaining),1+residual
    left,right,weight,recharge=r[1:5];switch=int(p*r[17]==-1)
    gl=max(0,left-((4+2*q) if p==-1 else (2+q if p==0 else 1)))
    gr=max(0,right-((4+2*q) if p==1 else (2+q if p==0 else 1)))
    reserve=min(5,r[18]-q-switch+recharge)
    return (p,reserve),(p,q,gl,gr),1+gl+gr+weight*max(gl,gr)+q+switch+(max(0,2-reserve)*3 if r[0]==24 else 0)
