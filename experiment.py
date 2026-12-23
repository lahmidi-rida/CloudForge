"""Reproducible comparisons on a shared request trace."""
import json
from pathlib import Path
from math import ceil
from engine import Scheduler

ROOT = Path(__file__).resolve().parent
POLICIES = ["Reactive", "Fixed six", "Scheduled"]
SCENARIOS = ["Traffic burst", "Host failure", "Failed rollout", "Capacity ceiling"]


def workload(name):
    events = []
    for t in range(80):
        event = {"load":120}
        if name=="Traffic burst":
            event["load"] = 700 if 18<=t<33 else 490 if 49<=t<63 else 120
        elif name=="Host failure":
            event["load"] = 550
            event["down"] = [0,1] if 25<=t<42 else []
        elif name=="Failed rollout":
            event["load"] = 300
            if t==12:
                event["deploy"]="v2"
            if t==47:
                event.update(deploy="v3",broken=True)
        elif name=="Capacity ceiling":
            event["load"] = 1450 if 22<=t<56 else 280
        else:
            raise ValueError(name)
        events.append(event)
    return events


def simulate(events,policy):
    if policy not in POLICIES or not events:
        raise ValueError("Provide a known policy and a nonempty trace")
    cluster = Scheduler()
    frames = []
    previous = set()
    for t,event in enumerate(events):
        down = set(event.get("down",[]))
        if not down.issubset(range(4)):
            raise ValueError("Host index outside 0–3")
        cluster.hosts = set(range(4))-down
        changes = []
        for host in sorted(down-previous):
            changes.append(f"Host {host} offline")
        for host in sorted(previous-down):
            changes.append(f"Host {host} restored")
        previous = down
        if event.get("deploy"):
            cluster.deploy(event["deploy"],event.get("broken",False))
            changes.append("Deploy "+event["deploy"])
        target = None
        if policy=="Fixed six":
            target = 6
        elif policy=="Scheduled":
            peak = max(e["load"] for e in events[t:t+3])
            target = max(2,ceil(peak/70))
        old = cluster.desired
        row = cluster.tick(event["load"],target_override=target)
        if row[4]!=old:
            changes.append(f"Target {old} → {row[4]}")
        if row[9]:
            changes.append(row[9])
        hosts = [None if h in down else [
            [p.version,cluster.ready(p),p.load] for p in cluster.pods if p.host==h
        ] for h in range(4)]
        frames.append(dict(t=t,demand=row[1],served=row[2],lost=row[3],target=row[4],
            ready=row[5],pods=row[6],stable=row[7],canary=row[8],events=changes,hosts=hosts))
    demand = sum(f["demand"] for f in frames)
    served = sum(f["served"] for f in frames)
    units = sum(f["pods"] for f in frames)
    return dict(policy=policy,frames=frames,demand=demand,served=served,lost=demand-served,
                rate=served/demand if demand else 1,units=units,
                utilization=served/(100*units) if units else 0,
                shortfall=sum(f["lost"]>0 for f in frames))


def build():
    data = {name:[simulate(workload(name),p) for p in POLICIES] for name in SCENARIOS}
    summary = {name:[{k:v for k,v in r.items() if k!="frames"} for r in runs]
               for name,runs in data.items()}
    (ROOT/"results.json").write_text(json.dumps(summary,indent=2))
    page = (ROOT/"studio.html").read_text(encoding="utf8")
    js = (ROOT/"app.js").read_text(encoding="utf8")
    from forecast import sweep
    runs = sweep()
    summaries = [{**r, **{k:{n:v for n,v in r[k].items() if n!="trace"}
                            for k in ("planned","guarded")}} for r in runs]
    (ROOT/"forecast.json").write_text(json.dumps(summaries,indent=2))
    js += "\n;"+(ROOT/"forecast.js").read_text(encoding="utf8").replace("/*FORECAST*/",json.dumps(runs,separators=(",",":")))
    payload = json.dumps(data,separators=(",",":")).replace("<",r"\u003c")
    (ROOT/"index.html").write_text(page.replace("/*APP*/",js).replace("/*DATA*/",payload),encoding="utf8")


if __name__=="__main__":
    build()
