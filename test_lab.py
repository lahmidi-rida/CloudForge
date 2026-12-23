from experiment import SCENARIOS, POLICIES, simulate, workload
from service import create
from loadtest import trial
import json
import threading
import unittest
from urllib.request import urlopen


class LabTests(unittest.TestCase):
    def test_accounting_and_placement(self):
        for scenario in SCENARIOS:
            source = workload(scenario)
            for policy in POLICIES:
                result = simulate(source,policy)
                self.assertEqual(result["served"]+result["lost"],sum(e["load"] for e in source))
                for f in result["frames"]:
                    pods = [p for h in f["hosts"] if h for p in h]
                    self.assertEqual(len(pods),f["pods"])
                    self.assertEqual(sum(p[2] for p in pods),f["served"])
                    self.assertTrue(all(p[2]<=100 and (p[1] or not p[2]) for p in pods))
                    self.assertTrue(all(len(h or [])<=3 for h in f["hosts"]))
                    self.assertEqual(f["ready"],sum(p[1] for p in pods))

    def test_preparation(self):
        source = workload("Traffic burst")
        reactive,fixed,scheduled = [simulate(source,p) for p in POLICIES]
        self.assertLess(scheduled["lost"],reactive["lost"])
        self.assertEqual(scheduled["frames"][18]["lost"],0)
        self.assertEqual(fixed["units"],480)
        self.assertGreater(scheduled["units"],reactive["units"])

    def test_failure_and_recovery(self):
        frames = simulate(workload("Host failure"),"Reactive")["frames"]
        self.assertEqual(frames[25]["hosts"][:2],[None,None])
        self.assertTrue(all(h is not None for h in frames[42]["hosts"]))

    def test_release(self):
        for policy in POLICIES:
            frames = simulate(workload("Failed rollout"),policy)["frames"]
            self.assertIn("rollback v3",frames[52]["events"])
            self.assertEqual(frames[-1]["stable"],"v2")
            self.assertFalse(any(p[1] for f in frames for h in f["hosts"] for p in h if p[0]=="v3"))

    def test_invalid_trace(self):
        for trace in [[],[{"load":-1}],[{"load":1,"down":[4]}]]:
            with self.assertRaises(ValueError):
                simulate(trace,"Reactive")

    def test_service(self):
        server = create(port=0)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}"
        with urlopen(url+"/health",timeout=3) as response:
            self.assertTrue(json.load(response)["ready"])
        with urlopen(url,timeout=3) as response:
            self.assertIn(b"CloudForge",response.read())
        result = trial(server.server_port,12)
        self.assertGreaterEqual(result["p95_ms"],result["median_ms"])
        with urlopen(url+"/metrics",timeout=3) as response:
            metrics = json.load(response)
            self.assertEqual(metrics["total"],12)
            self.assertEqual(metrics["active"],0)
            self.assertGreater(metrics["p95"],0)
