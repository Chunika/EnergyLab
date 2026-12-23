"""Cross-check totals against independent Decimal arithmetic and storage reopening."""
from decimal import Decimal as D
import random
import tempfile
from pathlib import Path
import unittest
from energy import device_data, settings_data, summarize
from app import init_db, connect, state

class RegressionTests(unittest.TestCase):
    def test_random_households_against_decimal_reference(self):
        rng=random.Random(24333)
        for sample in range(500):
            days=rng.randint(28,31)
            rate=D(rng.randrange(0,1001))/1000
            alt=D(rng.randrange(0,1001))/1000
            fee=D(rng.randrange(0,2001))/100
            altfee=D(rng.randrange(0,2001))/100
            x=settings_data(dict(rate=str(rate),alternate_rate=str(alt),fixed_fee=str(fee),alternate_fee=str(altfee),days=days))
            devices=[]
            daily=D(0)
            savings=D(0)
            for i in range(rng.randint(0,20)):
                w=D(rng.randrange(0,30001))/10
                h=D(rng.randrange(0,241))/10
                q=rng.randrange(1,11)
                r=D(rng.randrange(0,101))
                daily+=w*h*q/1000
                savings+=w*h*q*r/100000
                devices.append(device_data(dict(name=f"Sample {i}",category="Other",watts=str(w),hours=str(h),quantity=q,reduction=str(r))))
            got=summarize(devices,x)
            expected={"monthly_kwh":daily*days,"yearly_kwh":daily*365,
                      "monthly_cost":daily*days*rate+fee,"yearly_cost":daily*365*rate+12*fee,
                      "alternative_monthly_saving":daily*days*(rate-alt)+fee-altfee,
                      "scenario_monthly_kwh":(daily-savings)*days,"scenario_yearly_saving":savings*365*rate}
            for k,v in expected.items():
                with self.subTest(sample=sample, key=k):
                    self.assertAlmostEqual(got[k],float(v),places=7)

    def test_database_reopen_preserves_changes(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"energy.sqlite3"
            init_db(db)
            with connect(db) as con:
                con.execute("DELETE FROM devices")
                con.execute("UPDATE settings SET rate=0.305 WHERE id=1")
            init_db(db)
            with connect(db) as con:
                snapshot=state(con)
            self.assertEqual(snapshot["summary"]["devices"],[])
            self.assertEqual(snapshot["settings"]["rate"],0.305)

    def test_maximum_allowed_values_remain_finite(self):
        d=device_data(dict(name="Large load",category="Other",watts=100000,hours=24,quantity=1000,reduction=100))
        s=settings_data(dict(rate=10,alternate_rate=0,fixed_fee=10000,alternate_fee=0,days=31))
        result=summarize([d]*100,s)
        self.assertEqual(result["monthly_kwh"],7_440_000_000)
        self.assertEqual(result["scenario_monthly_cost"],10_000)

if __name__=="__main__":
    unittest.main()
