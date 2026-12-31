import os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(__file__); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
import spawn_floor as sf

class TestVerdict(unittest.TestCase):
    def test_below_floor_blocked(self):
        ok, _ = sf.verdict(5, "", "", 1, ""); self.assertFalse(ok)
    def test_above_floor_ok(self):
        ok, _ = sf.verdict(20, "", "", 1, ""); self.assertTrue(ok)
    def test_parallel_count_mismatch_blocked(self):
        ok, why = sf.verdict(5, "parallel", "a;b", 3, "")
        self.assertFalse(ok); self.assertIn("count", why)
    def test_parallel_ok(self):
        ok, _ = sf.verdict(5, "parallel", "a;b", 2, ""); self.assertTrue(ok)
    def test_unnamed_exception_blocked(self):
        ok, _ = sf.verdict(5, "money", "", 1, ""); self.assertFalse(ok)
        ok, _ = sf.verdict(5, "operator", "", 1, "operator asked"); self.assertTrue(ok)
    def test_unknown_exception_blocked(self):
        ok, _ = sf.verdict(5, "whatever", "", 1, "reason here"); self.assertFalse(ok)
    def test_tunable_floor(self):
        ok, _ = sf.verdict(10, "", "", 1, "", floor=5); self.assertTrue(ok)

class TestCliAudit(unittest.TestCase):
    def test_check_and_audit(self):
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, "SPAWN_FLOOR_LOG": os.path.join(d, "log.jsonl")}
            script = os.path.join(ROOT, "spawn_floor.py")
            r = subprocess.run([sys.executable, script, "check", "--est-min", "5"],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 10); self.assertIn("BLOCKED", r.stdout)
            r = subprocess.run([sys.executable, script, "check", "--est-min", "30"],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0)
            r = subprocess.run([sys.executable, script, "audit"],
                               capture_output=True, text=True, env=env)
            self.assertIn("decisions=2", r.stdout)
            self.assertIn("blocked=1", r.stdout)

if __name__ == "__main__":
    unittest.main()
