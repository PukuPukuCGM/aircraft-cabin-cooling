"""Run the numerical, mission, HTTP and optional Streamlit tests."""
from pathlib import Path
import unittest

if __name__=='__main__':
    tests=unittest.defaultTestLoader.discover(str(Path(__file__).parent/'tests'))
    result=unittest.TextTestRunner(verbosity=2).run(tests)
    raise SystemExit(0 if result.wasSuccessful() else 1)
