from engine import *
import unittest


class Tests(unittest.TestCase):
    def test_capacity(self):
        s = Scheduler(2, 2)
        for i in range(10):
            s.tick(800)
        self.assertEqual(s.history[-1][2], 400)
        s.hosts.clear()
        self.assertEqual(s.tick(80)[3], 80)

    def test_rollout(self):
        s = Scheduler()
        for i in range(4):
            s.tick(90)
        s.deploy("v2")
        for i in range(12):
            self.assertEqual(s.tick(90)[3], 0)
        self.assertEqual(s.stable, "v2")

    def test_rollback(self):
        s = Scheduler()
        s.deploy("bad", True)
        for i in range(8):
            s.tick(100)
        self.assertEqual(s.stable, "v1")
        self.assertIsNone(s.candidate)
