"""Public XLEval 8.7 two-pilot physics. Integer units, no future observation API."""
HORIZON=24
START_SOC=6
NAMES={2:'Microgrid',3:'Supply chain'}
def initial(case):
    if case==2:return START_SOC
    return dict(stock=[16]*4,back=[0]*4,next=[8]*4,later=[8]*4,prev=[8]*4)

def observation(case,t,path,state):
    if case==2:
        load,solar,price,limit=path[t]
        future=path[t+1:t+4]
        risk=[int(v[3]<=3) for v in future]
        prices=[v[2] for v in future]
        return [t+1,load,solar,price,limit,state,*(risk+[0]*3)[:3],*(prices+[0]*3)[:3]]
    req=[path[t],*state['prev'][:3]]
    available=[a+b for a,b in zip(state['stock'],state['next'])]
    owed=[a+b for a,b in zip(state['back'],req)]
    sent=[min(a,b) for a,b in zip(available,owed)]
    stock=[a-b for a,b in zip(available,sent)]
    back=[a-b for a,b in zip(owed,sent)]
    # Upstream shipments this week arrive two weeks later.
    return [t+1,path[t],*stock,*back,*state['later'],*sent[1:],0,*req]

def limits(case,row):
    if case==3:return [(0,40)]*4
    _,load,solar,price,grid,soc,*_=row
    return [(-min(4,12-soc,max(0,solar+grid-load)), min(4,soc,max(0,load-solar)))]

def advance(case,row,action,state):
    if case==2:
        t,load,solar,price,cap,soc,*_=row
        a,=action
        need=max(0,load-solar-a)
        bought=min(cap,need);lost=need-bought
        new=soc-a
        parts=dict(energy=price*bought,unserved=45*lost,wear=abs(a),closing=(5*max(0,6-new) if t==24 else 0))
        return new,parts
    t=row[0];stock=row[2:6];back=row[6:10]
    next_pipe=row[10:14];later=[*row[14:17],action[3]]
    update=dict(stock=stock,back=back,next=next_pipe,later=later,prev=list(action))
    parts=dict(holding=sum(stock),backlog=sum(w*b for w,b in zip((9,5,3,2),back)),
               change=sum(abs(q-p) for q,p in zip(action,state['prev'])),
               closing=(2*(sum(next_pipe)+sum(later))+sum(w*b for w,b in zip((12,8,6,4),back)) if t==24 else 0))
    return update,parts

def legal(case,row,actions):
    bounds=limits(case,row)
    return len(actions)==len(bounds) and all(type(a) in (int,float) and a==int(a) and x<=a<=y for a,(x,y) in zip(actions,bounds))

def simulate(case,path,policy):
    state=initial(case);history=[];total=0
    for t in range(HORIZON):
        row=observation(case,t,path,state);history.append(row)
        act=policy(case,history)
        if not legal(case,row,act):raise ValueError((case,t,row,act))
        state,parts=advance(case,row,act,state);total+=sum(parts.values())
    return total
