"""Discrete-time deployment controller and capacity simulator."""

from dataclasses import dataclass
from collections import Counter
import math, sys, json


@dataclass
class Pod:
    host: int
    version: str
    born: int
    load: int = 0


class Scheduler:
    def __init__(self, hosts=4, slots=3):
        self.hosts = set(range(hosts))
        self.slots = slots
        self.pods = []
        self.stable = "v1"
        self.candidate = None
        self.desired = 2
        self.last_scale = -10
        self.t = -1
        self.history = []

    def deploy(self, version, broken=False):
        if self.candidate or version == self.stable:
            raise ValueError("conflicting deployment")
        self.candidate = version
        self.broken = broken
        self.started = self.t + 1

    def ready(self, p):
        return self.t - p.born >= 2 and not (
            self.candidate and p.version == self.candidate and self.broken
        )

    def place(self, version):
        counts = Counter(p.host for p in self.pods)
        if not self.hosts:
            return False
        host = min(self.hosts, key=lambda h: (counts[h], h))
        if counts[host] >= self.slots:
            return False
        self.pods.append(Pod(host, version, self.t))
        return True

    def tick(self, demand, *, target_override=None):
        if type(demand) != int or demand < 0:
            raise ValueError("bad load")
        self.t += 1
        self.pods = [p for p in self.pods if p.host in self.hosts]
        event = ""
        target = max(2, math.ceil(demand / 70)) if target_override is None else target_override
        if (
            target > self.desired
            or self.t - self.last_scale >= 5
            and target < self.desired
        ):
            self.desired = target
            self.last_scale = self.t
        if (
            self.candidate
            and self.t - self.started >= 5
            and not any(
                self.ready(p) and p.version == self.candidate for p in self.pods
            )
        ):
            self.pods = [p for p in self.pods if p.version != self.candidate]
            event = "rollback " + self.candidate
            self.candidate = None
        while len(self.pods) < self.desired and self.place(self.stable):
            pass
        while len(self.pods) > self.desired + int(bool(self.candidate)):
            self.pods.remove(
                min(
                    self.pods,
                    key=lambda p: (self.ready(p), p.version == self.candidate),
                )
            )
        if self.candidate:
            old = [p for p in self.pods if p.version == self.stable]
            if old and sum(map(self.ready, self.pods)) > self.desired:
                self.pods.remove(old.pop())
            if (
                not old
                and len(self.pods) >= self.desired
                and all(map(self.ready, self.pods))
            ):
                self.stable = self.candidate
                self.candidate = None
                event = "promoted " + self.stable
            elif len(self.pods) <= self.desired:
                self.place(self.candidate)
            elif not any(p.version == self.candidate for p in self.pods):
                event = "waiting"
        ready = [p for p in self.pods if self.ready(p)]
        served = min(demand, 100 * len(ready))
        for i, p in enumerate(ready):
            p.load = served // len(ready) + int(i < served % len(ready))
        self.history.append(
            [
                self.t,
                demand,
                served,
                demand - served,
                self.desired,
                len(ready),
                len(self.pods),
                self.stable,
                self.candidate or "—",
                event,
            ]
        )
        return self.history[-1]


def demo():
    s = Scheduler()
    events = [
        {
            "load": 120 if i < 12 or i >= 50 else 470,
            "deploy": {6: "v2", 37: "bad"}.get(i),
            "broken": i == 37,
            "down": [1] if 21 <= i < 28 else [],
        }
        for i in range(65)
    ]
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            events = json.load(f)
    for e in events:
        s.hosts = set(range(4)) - set(e.get("down", []))
        if e.get("deploy"):
            s.deploy(e["deploy"], e.get("broken", False))
        s.tick(e["load"])
    h = s.history
    return (
        {
            "Served": sum(r[2] for r in h),
            "Dropped": sum(r[3] for r in h),
            "Peak pods": max(r[6] for r in h),
            "Stable": s.stable,
        },
        {
            "Demand": [r[1] for r in h],
            "Served": [r[2] for r in h],
            "Capacity": [100 * r[5] for r in h],
        },
        [
            "Tick",
            "Load",
            "Served",
            "Lost",
            "Target",
            "Ready",
            "Pods",
            "Stable",
            "Canary",
            "Event",
        ],
        h,
    )
