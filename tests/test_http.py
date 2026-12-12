"""Test the optional local launcher's real HTTP interface."""
import json
from pathlib import Path
import sys
import threading
import unittest
from urllib.request import urlopen,Request
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import local_server
from engine import Simulator
from http.server import ThreadingHTTPServer

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),local_server.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.base='http://127.0.0.1:'+str(cls.server.server_port)

    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()

    def setUp(self):local_server.simulation=Simulator()

    def post(self,action,data=None):
        req=Request(self.base+'/api/action',json.dumps(dict(action=action,data=data or {})).encode(),{'Content-Type':'application/json'})
        with urlopen(req) as response:return json.load(response)

    def test_real_http_state_and_controls(self):
        with urlopen(self.base+'/api/state') as r:self.assertEqual(json.load(r)['scenario'],'Free play')
        response=self.post('controls',{'changes':{'automatic':False,'flow':.5}})
        self.assertEqual(response['controls']['flow'],.5)
        response=self.post('step',{'seconds':5});self.assertEqual(response['time_s'],5)

    def test_occupancy_and_save_over_http(self):
        self.post('scenario',{'name':'Boarding'})
        response=self.post('step',{'seconds':60});self.assertAlmostEqual(response['row']['passengers'],18.)
        response=self.post('save',{'label':'Boarding A'});self.assertEqual(len(response['cases']),1)

    def test_bad_control_returns_400(self):
        with self.assertRaises(HTTPError) as cm:self.post('controls',{'changes':{'ratio':0}})
        self.assertEqual(cm.exception.code,400)

    def test_serves_real_html(self):
        with urlopen(self.base+'/') as r:text=r.read().decode()
        for required in ['Aircraft Cabin Cooling','id="system"','id="diagnose"','id="comfort-score"']:
            self.assertIn(required,text)

if __name__=='__main__':unittest.main()
