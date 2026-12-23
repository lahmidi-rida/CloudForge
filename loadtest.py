"""A fixed-size experiment targeting the local CloudForge instance only."""
from concurrent.futures import ThreadPoolExecutor
from urllib.request import build_opener, ProxyHandler
from time import perf_counter
import json
import math
import statistics


def trial(port=8800,count=120):
    expected = sum(i*i%997 for i in range(5000))
    def request(_):
        opener = build_opener(ProxyHandler({}))
        start = perf_counter()
        with opener.open(f"http://127.0.0.1:{port}/work",timeout=5) as response:
            if json.load(response)["result"]!=expected:
                raise ValueError("Unexpected work response")
        return 1000*(perf_counter()-start)
    start = perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        times = sorted(pool.map(request,range(count)))
    return dict(requests=count,workers=4,wall_seconds=round(perf_counter()-start,4),
                median_ms=round(statistics.median(times),3),p95_ms=round(times[math.ceil(count*.95)-1],3))


if __name__=="__main__":
    print(json.dumps(trial(),indent=2))
