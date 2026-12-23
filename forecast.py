"""Pair a known demand trace with deliberately imperfect launch schedules."""
from math import ceil
from engine import Scheduler
from experiment import workload


def replay(loads, offset, scale, guard):
    """Positive offset schedules the forecast later than actual demand."""
    plan = [round(scale*loads[min(len(loads)-1,max(0,i-offset))]) for i in range(len(loads))]
    scheduler = Scheduler()
    rows = []
    recent = []
    for i, load in enumerate(loads):
        recent.append(load)
        scheduled = max(plan[i:i+3])
        # The fallback only reads current and past measured demand.
        target = max(scheduled, max(recent[-4:])) if guard else scheduled
        frame = scheduler.tick(load, target_override=max(2,ceil(target/70)))
        rows.append(dict(tick=i, load=load, forecast=plan[i], served=frame[2],
                         dropped=frame[3], pods=frame[6], ready=frame[5]))
    return dict(dropped=sum(r['dropped'] for r in rows), units=sum(r['pods'] for r in rows),
                loss_ticks=sum(r['dropped']>0 for r in rows), trace=rows)


def sweep():
    loads = [event['load'] for event in workload('Traffic burst')]
    result = []
    for size in (70, 100, 130):
        for offset in (-6,-3,0,3,6):
            runs = [replay(loads, offset, size/100, guard) for guard in (False, True)]
            result.append(dict(size=size,offset=offset,planned=runs[0],guarded=runs[1]))
    return result
