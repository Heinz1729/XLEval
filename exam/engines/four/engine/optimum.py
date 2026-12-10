"""Exhaustive Bellman recursion on observable histories; an achievable common-history policy."""
from functools import lru_cache
from student.model import initial,observation,options,transition

def solve(case,paths):
    paths=tuple(tuple(map(tuple,p)) for p in paths);horizon=len(paths[0])
    policy={}
    @lru_cache(None)
    def value(t,ids,state):
        if t==horizon:return 0
        groups={}
        for i in ids:groups.setdefault(paths[i][t],[]).append(i)
        total=0
        for event,members in groups.items():
            group=tuple(members);r=observation(case,t,event,state)
            def evaluate(a):
                next_state,_,cost=transition(case,r,a)
                return len(group)*cost+value(t+1,group,next_state)
            score,action=min((evaluate(a),a) for a in options(case,r))
            policy[t,group,state]=action;total+=score
        return total
    lower=value(0,tuple(range(len(paths))),initial(case))
    rows=[];actual=0
    for i,path in enumerate(paths):
        s=initial(case);ep=[]
        for t,event in enumerate(path):
            group=tuple(j for j,p in enumerate(paths) if p[:t+1]==path[:t+1])
            r=observation(case,t,event,s);a=policy[t,group,s];s,out,cost=transition(case,r,a)
            ep.append(dict(event=list(event),action=list(a),outputs=list(out),cost=cost));actual+=cost
        rows.append(ep)
    assert lower==actual and actual>0
    return dict(target=lower,episodes=rows,subproblems=value.cache_info().currsize)
