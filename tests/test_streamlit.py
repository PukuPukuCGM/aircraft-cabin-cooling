"""A real Streamlit smoke test; skips if Streamlit is not installed."""
import importlib.util
from pathlib import Path
import unittest

@unittest.skipUnless(importlib.util.find_spec('streamlit'),'Streamlit is not installed in this environment.')
class StreamlitTests(unittest.TestCase):
    def test_entrypoint_loads(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=30).run()
        self.assertEqual(len(app.exception),0)
        self.assertEqual(app.session_state['simulator'].name,'Free play')

if __name__=='__main__':unittest.main()
