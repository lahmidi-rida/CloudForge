# CloudForge

## Forecast errors and recovery

Try the capacity cost simulator. Set the forecast to six ticks late and 100% of demand. At a price of 2, the fallback saves 3,056 simulated units. At 61 the scheduled policy wins. The two costs cross at 3,160 / 52, or about 60.77 units per pod-tick. The price is an illustrative tradeoff, not a cloud provider bill. Download the 30 policy outcomes as CSV to repeat the comparison.

Open index.html and scroll to **What if the forecast is wrong?** Change the timing and amplitude independently. The 15 cases reuse the same 80-tick traffic burst. Each controller reads two ticks ahead in a deliberately shifted schedule. The fallback also tracks the highest observed demand in four ticks, including the current tick. Both divide demand by 70 and round up, with at least two pods.

| Timing at 100% demand | Scheduled drops | Fallback drops | Scheduled pod-ticks | Fallback pod-ticks |
|---|---:|---:|---:|---:|
| Six ticks early | 4,980 | 240 | 376 | 493 |
| On time | 240 | 240 | 376 | 415 |
| Six ticks late | 4,980 | 1,820 | 376 | 428 |

The fallback spends 39 additional pod-ticks with no benefit when the forecast is exact. A late schedule still loses requests while new pods start. These are deterministic simulations on a single workload. [All cases](forecast.json) · [Controller](forecast.py). Rebuild with `python experiment.py`.


**New experiment** · [How much capacity buys fewer dropped requests?](STUDY.md) · [Recorded results](study.json)

A capacity planning lab for comparing scaling policies, watching failed deployments roll back and measuring a local HTTP workload.

**Research question** — How much request loss can be avoided by preparing capacity two ticks before a known burst, and what does that cost in allocated pod time?

![Service rate and allocated capacity for the burst scenario](burst.svg)

## Try the offline demo

Open **index.html** in a browser. The separate CloudForge.html download contains the same standalone dashboard. No installation is required for replay.

1. Select **Traffic burst** and inspect tick 18. The reactive controller has two ready pods when 700 requests arrive. It drops 500 requests at that tick.
2. Switch to **Scheduled** at the same tick. Ten ready pods absorb the burst. Use Play or drag the timeline to inspect the next spike.
3. Select **Host failure**. Two hosts disappear at tick 25 and return at tick 42. A restored host can stay empty because placement does not rebalance existing pods.
4. Select **Failed rollout**. Inspect the waiting v3 pod, then jump to the rollback event at tick 52. The stable release remains v2.
5. Select **Capacity ceiling**. All 12 slots together can serve 1,200 requests per tick. No scaling policy can fully serve a sustained demand of 1,450.

The four summary cards and comparison table cover the complete scenario. Host placement and request counts below the chart follow the selected tick. CSV export includes every tick in the selected run.

## Results

| Policy on traffic burst | Service rate | Lost requests | Pod-ticks |
|---|---:|---:|---:|
| Reactive | 92.25% | 1,820 | 350 |
| Fixed six | 92.59% | 1,740 | 480 |
| Scheduled | 98.98% | 240 | 376 |

The scheduled policy avoided 1,580 dropped requests versus reactive scaling while allocating 26 extra pod-ticks (+7.4%). Its advantage depends on knowing future traffic. Both policies had identical results in the constant-demand host failure scenario. The baseline has no advance failure warning.

[All 12 simulation results](results.json) · [Scenario definitions](experiment.py) · [Local HTTP trial](local-run.json)

### Method

Each workload runs for 80 deterministic ticks with a cold start. A ready pod serves up to 100 requests per tick. Startup takes two ticks. Four hosts have three slots each. Placement chooses the least occupied available host, with ties broken by ID. Requests exceeding capacity are lost immediately. All three policies share the same placement and rollout logic.

- Reactive targets the current demand divided by 70, rounded up, with a minimum of two pods.
- Fixed six targets six pods throughout the run.
- Scheduled applies the reactive formula to the maximum of current demand and the next two known values. This is an idealized schedule, not a learned forecast.

A decrease waits until five ticks have elapsed since the previous change. A rollout permits one surge pod if space exists. A candidate with no ready replica after five ticks rolls back. A pod-tick counts each allocated pod, including startup and failing replicas. Utilization is served requests divided by 100 times pod-ticks. These units model capacity rather than cloud billing. There is no queue, stochastic service time or real cluster scheduling in this simulation.

## Run the local service

Use Python 3.11 or 3.12. On Windows double-click **Start-CloudForge.cmd** or run the command below from the project folder.

```sh
python service.py
```

Open [the local dashboard](http://127.0.0.1:8800). Scroll to **Local HTTP service** to send 20 requests. The panel polls /metrics every two seconds. It reports per-process request counts, active work, uptime and p95 processing time for the latest 1,000 requests. /health is the readiness check. Only /work is measured.

Run `python loadtest.py` in a second terminal. It sends 120 requests with four workers to loopback and verifies each response. One local Linux run with Python 3.12.16 measured a 3.95 ms median and 7.517 ms p95 client time. Server-side p95 was 0.465 ms. Client measurements include HTTP and response verification. Server measurements cover the synthetic computation and serialization. Results are machine-dependent and separate from the simulated request counts.

## Docker and Kubernetes lab

These are optional local experiments. The source package includes a Dockerfile, a Deployment, a ClusterIP Service and a CPU-based HorizontalPodAutoscaler. Container and cluster deployment were not executed when preparing this package.

```sh
docker build -t cloudforge:lab .
docker run --rm -p 127.0.0.1:8800:8800 cloudforge:lab
```

For Kubernetes use a disposable local kind cluster with the default name, and confirm the context before applying anything. Stop the standalone server or container first to free port 8800. Use a fresh namespace.

```sh
kubectl config current-context
kind load docker-image cloudforge:lab --name kind
kubectl --context kind-kind create namespace cloudforge-lab
kubectl --context kind-kind -n cloudforge-lab apply -f kubernetes.yaml
kubectl --context kind-kind -n cloudforge-lab rollout status deployment/cloudforge
kubectl --context kind-kind -n cloudforge-lab get pods,hpa
kubectl --context kind-kind -n cloudforge-lab port-forward service/cloudforge 8800:8800
```

The HPA requires a working resource metrics API, usually provided by Metrics Server. Its CPU target is 70% of requested CPU with two to six replicas. This differs from the simulator's request-based scaling. Port forwarding reaches a single selected pod. The short load test does not guarantee an autoscaling event. The dashboard has no authentication and is intended for isolated local use. To remove only the lab resources, stop port forwarding and run `kubectl --context kind-kind -n cloudforge-lab delete -f kubernetes.yaml`.

## Reproduce the results

```sh
python experiment.py
python -m unittest -v
node test_ui.js
```

The first command regenerates the standalone dashboard and results from the Python scheduler. The Python suite covers accounting, placement, capacity, readiness, failure recovery, promotion, rollback and HTTP requests. The Node check uses DOM stubs. GitHub Actions adds Docker and Playwright checks, including desktop and mobile screenshots.

The original scheduler, tests and custom trace workflow remain available. Run `python dashboard.py sample.json` for the original single-policy report. Each trace entry requires a nonnegative integer load. Optional down lists unavailable host IDs for that tick. A deploy string starts a release and broken marks an unhealthy candidate.

## Local Docker release manager

Run `python containers.py deploy` from the project folder with Docker running. This builds the local demo, starts a labeled container on loopback port 8811 or 8812 and waits for health before stopping the previous release. Use the printed port. Run a second deployment after changing the demo to try rollback. Commands are deploy, history, start, stop, logs, stats and rollback. Stats streams the Docker CPU, memory and network view until Ctrl+C. Logs contain request counters, not request bodies.

This manager handles only its own demo containers. It does not expose the Docker socket over HTTP. Run one manager at a time. Stopped containers and images remain for inspection. A failed health check stops the new candidate. This is a local switch between ports, with no proxy or automatic traffic migration. Docker lifecycle tests use mocks. Run against a disposable Docker environment before publishing runtime claims.
