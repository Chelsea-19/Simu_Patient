import unittest
import tempfile
from pathlib import Path
from simutrace.runtime import Session
from simutrace.batch import check

class TestPolicy(unittest.TestCase):
    def test_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            def session(sid):
                return Session(Path(folder)/"db",sid,{("start","read"):"done"})
            def fail(*args):
                raise TimeoutError()
            a = session("one")
            with self.assertRaises(PermissionError):
                a.step(0,"x","write",{},fail)
            with self.assertRaises(TimeoutError):
                a.step(0,"x","read",{},fail)
            e = a.step(0,"x","read",{},fail,fallback=lambda *_: 42)
            self.assertEqual(e["primary_attempts"],2)
            self.assertEqual(session("one").step(0,"x","read",{},fail),e)
            self.assertTrue(check(a.trace())["consistent"])
            self.assertFalse(session("two").trace()["entries"])
            with self.assertRaises(ValueError):
                a.step(0,"x","read",1,fail)
            with self.assertRaises(ValueError):
                a.step(0,"y","read",{},fail)

