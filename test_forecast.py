import unittest
from forecast import replay, sweep
from experiment import simulate, workload


class ForecastTests(unittest.TestCase):
    def test_accounting(self):
        runs = sweep()
        self.assertEqual(len(runs), 15)
        for case in runs:
            for mode in ('planned','guarded'):
                for r in case[mode]['trace']:
                    self.assertEqual(r['load'], r['served']+r['dropped'])
                    self.assertLessEqual(r['ready'], r['pods'])

    def test_exact_schedule(self):
        case = sweep()[7]['planned']
        expected = simulate(workload('Traffic burst'),'Scheduled')
        self.assertEqual([r['dropped'] for r in case['trace']], [f['lost'] for f in expected['frames']])
        self.assertEqual(case['units'],expected['units'])

    def test_late_forecast(self):
        case = sweep()[9]
        self.assertLess(case['guarded']['dropped'],case['planned']['dropped'])
        a = replay([120]*10+[900]*10, 6, 1, True)
        b = replay([120]*20, 6, 1, True)
        self.assertEqual(a['trace'][:10],b['trace'][:10])
