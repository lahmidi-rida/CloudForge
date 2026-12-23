# How much capacity buys fewer dropped requests?

## Implemented

Search five reserve sizes and four trailing demand windows on the traffic burst. Keep policies where neither loss nor cost can improve without worsening the other. Select the minimum of dropped requests plus twice pod-ticks, then freeze settings on four other traces. A pod-tick counts one allocated pod for one simulation step.

## Run from this directory

Use Python 3.11+ with the standard library.

```sh
python study.py
```

Use `replay(events, reserve, window)` with the event dictionaries from experiment.py. Each trace row records time, load, served, lost, target, ready count, pod count, stable version, candidate and event.

## Recorded findings

A four-pod reserve with a one-tick window cut repeated-pulse losses from 6,160 to 2,160 and increased pod-ticks from 440 to 690. During the failed rollout both lost 600 requests. Extra capacity did not fix the deployment failure.

## Tested and unverified

Twelve earlier tests and a stubbed UI test passed. The study checked served plus lost demand, prefix consistency and the cost frontier. These runs used the scheduler simulator. Docker and Kubernetes were not exercised.

Inspect [the implementation](study.py) and [the recorded output](study.json). This study is a separate command-line entry point. The original dashboard does not run it.

## Proposed only

Validate the cost weight against a service budget and replay a real workload on an isolated test cluster.
