import csv
import io
import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from app import create_server

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"test.sqlite3"
        self.server=create_server(self.db, port=0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.base=f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def call(self,path,method="GET",body=None,headers=None):
        data=json.dumps(body).encode() if body is not None else None
        req=Request(self.base+path,data=data,method=method,headers={"Content-Type":"application/json",**(headers or {})})
        try:
            res=urlopen(req, timeout=5)
        except HTTPError as exc:
            res=exc
        with res:
            status=res.status
            text=res.read().decode()
            return status,json.loads(text) if res.headers.get_content_type()=="application/json" else text

    def test_initial_state(self):
        code,s=self.call("/api/state")
        self.assertEqual(code,200)
        self.assertEqual(len(s["summary"]["devices"]),5)
        self.assertGreater(s["summary"]["monthly_kwh"],0)

    def test_crud_persistence_and_csv(self):
        d=dict(name="=1+2",category="Other",watts=1000,hours=1,quantity=2,reduction=50)
        code,s=self.call("/api/devices","POST",d)
        self.assertEqual(code,201)
        item=s["summary"]["devices"][-1]
        self.assertEqual(item["monthly_kwh"],60)
        path=f"/api/devices/{item['id']}"
        code,s=self.call(path,"PUT",dict(d,hours=2))
        self.assertEqual(code,200)
        self.assertEqual(s["summary"]["devices"][-1]["monthly_kwh"],120)
        code,c=self.call("/api/export.csv")
        self.assertEqual(code,200)
        self.assertIn("'=1+2",list(csv.reader(io.StringIO(c)))[6][0])
        self.assertEqual(self.call("/api/state")[1]["summary"]["devices"][-1]["hours"],2)
        self.assertEqual(self.call(path,"DELETE",{})[0],200)
        self.assertEqual(self.call(path,"DELETE",{})[0],404)
        self.assertEqual(len(self.call("/api/state")[1]["summary"]["devices"]),5)

    def test_settings_and_reset(self):
        original=self.call("/api/state")[1]
        updated=dict(original["settings"],rate=.5,days=31)
        code,s=self.call("/api/settings","PUT",updated)
        self.assertEqual(code,200)
        self.assertEqual(s["settings"],updated)
        self.assertGreater(s["summary"]["monthly_cost"],original["summary"]["monthly_cost"])
        self.assertEqual(self.call("/api/reset","POST",{})[1]["settings"],original["settings"])

    def test_validation_cross_origin_and_static(self):
        self.assertEqual(self.call("/api/devices","POST",{"name":"bad"})[0],400)
        self.assertEqual(self.call("/api/reset","POST",{},{"Origin":"https://other.invalid"})[0],403)
        self.assertEqual(self.call("/api/state",headers={"Host":"attacker.invalid"})[0],403)
        self.assertEqual(self.call("/api/reset","POST",{},{"Host":"attacker.invalid"})[0],403)
        self.assertEqual(self.call("/api/devices/10000000000","DELETE",{})[0],404)
        self.assertEqual(self.call("/unknown")[0],404)
        for path in ("/","/style.css","/app.js","/favicon.svg"):
            self.assertEqual(self.call(path)[0],200)

if __name__=="__main__":
    unittest.main()
