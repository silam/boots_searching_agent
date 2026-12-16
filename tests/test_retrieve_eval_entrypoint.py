import subprocess
import sys
import unittest
from pathlib import Path


class RetrieveEvalEntrypointTest(unittest.TestCase):
    def test_direct_script_imports_app_without_project_on_pythonpath(self):
        script = Path(__file__).resolve().parents[1] / "app" / "evaluation" / "retrieve_eval.py"
        code = """
import runpy
import sys

sys.path.insert(0, sys.argv[1])

def stop_before_evaluation(frame, event, arg):
    if event == "call" and frame.f_code.co_name == "evaluate":
        raise SystemExit(0)
    return stop_before_evaluation

sys.settrace(stop_before_evaluation)
runpy.run_path(sys.argv[2], run_name="__main__")
raise SystemExit("Evaluation was not reached")
"""
        result = subprocess.run(
            [sys.executable, "-I", "-c", code, str(script.parent), str(script)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
