import unittest
from energy import device_data, settings_data, summarize, DEFAULT_SETTINGS

class EnergyTests(unittest.TestCase):
    def make(self, **kw):
        raw = dict(name="Heater", category="Heating & cooling", watts=1000, hours=2, quantity=1, reduction=25)
        raw.update(kw)
        return device_data(raw)

    def test_exact_costs_and_savings(self):
        v = summarize([self.make()], DEFAULT_SETTINGS)
        self.assertAlmostEqual(v["monthly_kwh"], 60)
        self.assertAlmostEqual(v["yearly_kwh"], 730)
        self.assertAlmostEqual(v["monthly_cost"], 19.4)
        self.assertAlmostEqual(v["yearly_cost"], 235.2)
        self.assertAlmostEqual(v["scenario_monthly_saving"], 3.6)
        self.assertAlmostEqual(v["scenario_yearly_saving"], 43.8)
        self.assertAlmostEqual(v["alternative_monthly_cost"], 18.4)

    def test_quantity_and_period(self):
        s=dict(DEFAULT_SETTINGS, days=31)
        v=summarize([self.make(quantity=3)],s)
        self.assertEqual(v["monthly_kwh"],186)
        self.assertEqual(v["yearly_kwh"],2190)

    def test_empty_still_pays_fee(self):
        s=summarize([],DEFAULT_SETTINGS)
        self.assertEqual(s["monthly_kwh"],0)
        self.assertEqual(s["yearly_cost"],60)
        self.assertEqual(s["scenario_monthly_saving"],0)

    def test_full_reduction_keeps_fixed_fee(self):
        v=summarize([self.make(reduction=100)], DEFAULT_SETTINGS)
        self.assertEqual(v["scenario_monthly_cost"],5)
        self.assertEqual(v["scenario_yearly_kwh"],0)

    def test_zero_rate(self):
        v=summarize([self.make()],dict(DEFAULT_SETTINGS,rate=0))
        self.assertEqual(v["monthly_cost"],5)
        self.assertEqual(v["scenario_monthly_saving"],0)

    def test_invalid_devices(self):
        for bad in [{"name":""},{"category":"fake"},{"hours":25},{"watts":-1},{"quantity":1.5},
                    {"reduction":101},{"watts":"nan"},{"hours":True},{"name":"x\ny"},{"watts":float("inf")}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.make(**bad)

    def test_invalid_settings(self):
        for bad in [{"days":27},{"rate":-1},{"alternate_rate":"NaN"},{"fixed_fee":True},{"alternate_fee":10001}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                settings_data(dict(DEFAULT_SETTINGS,**bad))

if __name__=="__main__":
    unittest.main()
