import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Portable(unittest.TestCase):
    def test_stream(self):
        data = json.loads((ROOT / "examples/input.jsonl").read_text())
        other = dict(data,entries=data["entries"]*2)
        stream = "\n".join([json.dumps(data), '{"x":1,"x":2}', json.dumps(other)])
        result = subprocess.run([sys.executable, "-m", "simutrace.batch"], text=True,
                                input=stream, capture_output=True)
        self.assertEqual(result.returncode, 1)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 3, result.stderr)
        self.assertIn('consistent": true', lines[0])
        self.assertEqual(json.loads(lines[1]), {"line": 2, "error": "invalid_input"})
        self.assertIn('duplicate_action', lines[2])
