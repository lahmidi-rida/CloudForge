"""Tune capacity policy on one trace, freeze it, then evaluate on other traces."""
import json
from math import ceil
from engine import Scheduler
from experiment import workload, SCENARIOS


def replay(events, reserve, window):
    cluster = Scheduler()
    history, frames = [], []
    for e in events:
        cluster.hosts = set(range(4))-set(e.get('down',[]))
        if 'deploy' in e:
            cluster.deploy(e['deploy'],e.get('broken',False))
        history.append(e['load'])
        target = max(2,ceil(max(history[-window:])/70)+reserve)
        frames.append(cluster.tick(e['load'], target_override=target))
    assert all(row[1]==row[2]+row[3] for row in frames)
    return dict(reserve=reserve,window=window,lost=sum(f[3] for f in frames),
                pod_ticks=sum(f[6] for f in frames),peak=max(f[6] for f in frames),
                trace=frames)


def dominates(a,b):
    return (a['lost']<=b['lost'] and a['pod_ticks']<=b['pod_ticks'] and
            (a['lost']<b['lost'] or a['pod_ticks']<b['pod_ticks']))


def study():
    train = workload(SCENARIOS[0])
    grid = [replay(train,r,w) for r in range(5) for w in (1,4,12,24)]
    frontier = [a for a in grid if not any(dominates(b,a) for b in grid)]
    best = min(frontier,key=lambda a:a['lost']+2*a['pod_ticks'])
    params = best['reserve'],best['window']
    assert replay(train[:20],*params)['trace']==best['trace'][:20]
    assert not any(dominates(a,b) for a in frontier for b in frontier)
    tests = {name:workload(name) for name in SCENARIOS[1:]}
    tests['Repeated pulses'] = [dict(load=680 if t%15<6 else 100) for t in range(80)]
    return dict(training=SCENARIOS[0],chosen=params,
        frontier=[{k:v for k,v in x.items() if k!='trace'} for x in frontier],
        tests={k:dict(reactive=replay(v,0,1),tuned=replay(v,*params)) for k,v in tests.items()})


if __name__=='__main__':
    print(json.dumps(study(),indent=2))
