"""Run code against an MBPP task's tests in a separate Python process.

The child process gets a fresh temp directory, no stdin, and a time limit. It runs the
task's imports, then the code, then each assert on its own, so we get one result per test.
This guards against hangs and crashes. It is NOT a security sandbox: run untrusted
model output only on a disposable machine (e.g. Colab).
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_TIMEOUT = 10  # seconds for all tests of one task together

# Status values, from best to worst:
#   pass          all tests passed
#   wrong_answer  a test's assert failed
#   test_error    a test raised another exception (e.g. NameError: wrong function name)
#   load_error    the code raised an exception while being defined
#   syntax_error  the code does not compile
#   timeout       the time limit was hit (e.g. infinite loop)
#   crash         the child process died without writing a result

# Runs inside the child process: reads payload.json, writes result.json.
_HARNESS = r'''
import json, sys

def short(e):
    return f"{type(e).__name__}: {e}"[:300]

with open("payload.json", encoding="utf-8") as f:
    p = json.load(f)
result = {"status": None, "error": None, "tests": []}

def finish():
    with open("result.json", "w", encoding="utf-8") as f:
        json.dump(result, f)
    sys.exit(0)

source = "\n".join(p["test_imports"]) + "\n" + p["code"]
try:
    compiled = compile(source, "<solution>", "exec")
except SyntaxError as e:
    result["status"], result["error"] = "syntax_error", f"SyntaxError: {e.msg} (line {e.lineno})"
    finish()

namespace = {"__name__": "solution"}  # so `if __name__ == "__main__":` blocks do not run
try:
    exec(compiled, namespace)
except BaseException as e:
    result["status"], result["error"] = "load_error", short(e)
    finish()

for test in p["test_list"]:
    try:
        exec(test, namespace)
        result["tests"].append({"test": test, "outcome": "pass", "error": None})
    except AssertionError:
        result["tests"].append({"test": test, "outcome": "fail", "error": "AssertionError"})
    except BaseException as e:
        result["tests"].append({"test": test, "outcome": "error", "error": short(e)})
finish()
'''


def run_tests(code, task, timeout=DEFAULT_TIMEOUT):
    """Run `code` against `task["test_list"]`. Returns a dict with `passed`, `status`, `error`, per-test results."""
    payload = {"code": code, "test_imports": task["test_imports"], "test_list": task["test_list"]}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        (tmp / "payload.json").write_text(json.dumps(payload), encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", _HARNESS],  # -I: ignore env vars and the current dir
                cwd=tmp,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return _summarize(task, "timeout", f"Timed out after {timeout} s", [])

        result_file = tmp / "result.json"
        if not result_file.exists():
            stderr = proc.stderr.decode(errors="replace").strip()
            return _summarize(task, "crash", stderr[-300:] or f"exit code {proc.returncode}", [])
        raw = json.loads(result_file.read_text(encoding="utf-8"))

    return _summarize(task, raw["status"], raw["error"], raw["tests"])


def _summarize(task, status, error, tests):
    n_passed = sum(t["outcome"] == "pass" for t in tests)
    if status is None:  # code loaded fine; status comes from the first failing test
        first_bad = next((t for t in tests if t["outcome"] != "pass"), None)
        if first_bad is None:
            status = "pass"
        else:
            status = "wrong_answer" if first_bad["outcome"] == "fail" else "test_error"
            error = first_bad["error"]
    return {
        "passed": status == "pass",
        "status": status,
        "error": error,
        "n_tests": len(task["test_list"]),
        "n_passed": n_passed,
        "tests": tests,
    }
