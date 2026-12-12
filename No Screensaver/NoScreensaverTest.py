"""Behaviour tests for No Screensaver/noscreensaver.py (task R35-T006: focused refactoring).

Run them with:  python3 work/R35-T006/check.py   (from the repository root)

noscreensaver.py has no inputs (no arguments, no typing, no files). When it runs it
repeats one keep-awake step forever: wait 40 seconds, then click once at screen
position (50, 400). The README says it is stopped with Ctrl+C.

The tests never touch the real screen or wait for real. They put a fake `pyautogui`
module in place (in sys.modules) that records every call and, at a chosen moment,
raises KeyboardInterrupt - exactly what pressing Ctrl+C does. The real script file is
then run with runpy. The real pyautogui package is never imported, so it does not need
to be installed for these tests.

These are behaviour tests only: they look at what the script does (which pyautogui
calls, with which values, in which order, and what else it touches), never at how the
code is arranged. So the same tests must pass before and after the refactor - that is
the proof the refactor did not change behaviour.

All literal inputs and expected values below were written by hand from reading the
source, before the source was edited.
"""
import io
import os
import runpy
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "noscreensaver.py")

# Filled while the tests run; work/R35-T006/check.py writes them into the evidence file.
REPORT = []        # every check: {check, input, expected, actual, result}
SOURCE_LINES = {}  # precondition -> (file, [line numbers], code)
TRACES = []        # every run: {test, input, outcome, calls}


class FakePyAutoGUI(types.ModuleType):
    """A stand-in for the pyautogui module. It records sleep and click calls without
    waiting or clicking, and "presses Ctrl+C" during wait number `ctrl_c_during_wait`
    (the user stops the script while it is waiting, where it spends almost all its time).
    Using any other pyautogui name is recorded too."""

    def __init__(self, ctrl_c_during_wait):
        super().__init__("pyautogui")
        self.ctrl_c_during_wait = ctrl_c_during_wait
        self.calls = []
        self.waits = 0

    def sleep(self, seconds):
        self.calls.append(("sleep", seconds))
        self.waits += 1
        if self.waits == self.ctrl_c_during_wait:
            raise KeyboardInterrupt  # what Ctrl+C does

    def click(self, *args, **kwargs):
        self.calls.append(("click",) + args + tuple(sorted(kwargs.items())))

    def __getattr__(self, name):  # any other pyautogui function the script might use
        if name.startswith("__"):
            raise AttributeError(name)
        self.calls.append(("OTHER pyautogui." + name,))
        return lambda *args, **kwargs: None


def run_script(ctrl_c_during_wait, test, run_name="__main__"):
    """Run noscreensaver.py with the fake pyautogui, in a fresh empty folder, and press
    Ctrl+C during wait number `ctrl_c_during_wait`."""
    fake = FakePyAutoGUI(ctrl_c_during_wait)
    out, err = io.StringIO(), io.StringIO()
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as folder:
        os.chdir(folder)
        try:
            with mock.patch.dict(sys.modules, {"pyautogui": fake}), \
                    mock.patch("time.sleep", side_effect=AssertionError("real time.sleep")), \
                    redirect_stdout(out), redirect_stderr(err):
                runpy.run_path(SCRIPT, run_name=run_name)
            outcome = "finished by itself"
        except KeyboardInterrupt:
            outcome = "stopped by Ctrl+C"
        except BaseException as error:  # noqa: anything else is a behaviour change
            outcome = "raised %s: %s" % (type(error).__name__, error)
        finally:
            os.chdir(old_cwd)
        files = sorted(os.listdir(folder))
    result = {"outcome": outcome, "calls": fake.calls, "printed": out.getvalue(),
              "errors printed": err.getvalue(), "files created": files}
    TRACES.append({"test": test, "input": "Ctrl+C during wait %d" % ctrl_c_during_wait,
                   "run as": run_name, "outcome": outcome, "calls": fake.calls})
    return result


# ---------------------------------------------------------------------------
# Inputs and expected results (literal, worked out by hand from the source)
# ---------------------------------------------------------------------------
WAIT = ("sleep", 40)       # L6: pyautogui.sleep(40)
CLICK = ("click", 50, 400)  # L9: pyautogui.click(50,400)

# Smallest valid input: Ctrl+C during the very first 40-second wait. The wait has
# started, no click has happened yet.
SMALLEST = 1
SMALLEST_EXPECTED = {"outcome": "stopped by Ctrl+C", "calls": [WAIT], "printed": "",
                     "errors printed": "", "files created": []}

# Ordinary input: left running for 3 full steps (3 x 40 s = 2 minutes, e.g. while
# reading a PDF), then Ctrl+C during the 4th wait.
ORDINARY = 4
ORDINARY_EXPECTED = {"outcome": "stopped by Ctrl+C",
                     "calls": [WAIT, CLICK, WAIT, CLICK, WAIT, CLICK, WAIT],
                     "printed": "", "errors printed": "", "files created": []}

# Each precondition, with the code that sets it up. A refactor may move code, so each
# lists the line as it is in the original file and as it may be after the refactor.
# (description, file, [accepted code lines])
PRECONDITIONS = [
    ("pyautogui is the only outside module (faked in the tests)",
     "noscreensaver.py", ["import pyautogui"]),
    ("the loop has no exit: only Ctrl+C stops it",
     "noscreensaver.py", ["while 1>0:"]),
    ("each step first waits 40 seconds",
     "noscreensaver.py", ["pyautogui.sleep(40)", "WAIT_SECONDS = 40"]),
    ("then clicks once at x=50, y=400",
     "noscreensaver.py", ["pyautogui.click(50,400)", "CLICK_POSITION = (50, 400)"]),
]


class BehaviourTest(unittest.TestCase):
    def check(self, name, given, expected, actual):
        """Record expected vs actual for the evidence file, then assert."""
        REPORT.append({"check": name, "input": given, "expected": expected, "actual": actual,
                       "result": "PASS" if expected == actual else "FAIL"})
        self.assertEqual(expected, actual,
                         "%s: expected %r, actual %r" % (name, expected, actual))

    def check_run(self, label, given, expected, actual):
        for key in expected:
            self.check("%s: %s" % (label, key), given, expected[key], actual[key])


class PreconditionTests(BehaviourTest):
    """Each precondition is named together with the source line that sets it up."""

    def test_each_precondition_is_set_up_by_a_source_line(self):
        with open(SCRIPT) as f:
            lines = [line.split("  #")[0].strip() for line in f.read().splitlines()]
        for description, filename, accepted in PRECONDITIONS:
            found = [(n, line) for n, line in enumerate(lines, start=1) if line in accepted]
            SOURCE_LINES[description] = (filename, [n for n, _ in found],
                                         found[0][1] if found else " or ".join(accepted))
            self.check("precondition: " + description, accepted, 1, len(found))


class FixtureTests(BehaviourTest):
    """The smallest and the ordinary input, against values written out by hand."""

    def test_smallest_input_ctrl_c_during_the_first_wait(self):
        self.check_run("smallest input", "Ctrl+C during wait 1", SMALLEST_EXPECTED,
                       run_script(SMALLEST, "smallest input"))

    def test_ordinary_input_three_steps_then_ctrl_c(self):
        self.check_run("ordinary input", "Ctrl+C during wait 4", ORDINARY_EXPECTED,
                       run_script(ORDINARY, "ordinary input"))


class ContractTests(BehaviourTest):
    """The rest of the public behaviour the refactor must keep."""

    def test_it_never_stops_by_itself(self):
        # 100 steps (over an hour of real time): still running, still the same step.
        actual = run_script(101, "100 steps")
        self.check("100 steps then Ctrl+C: outcome", "Ctrl+C during wait 101",
                   "stopped by Ctrl+C", actual["outcome"])
        self.check("100 steps then Ctrl+C: calls", "Ctrl+C during wait 101",
                   [WAIT, CLICK] * 100 + [WAIT], actual["calls"])

    def test_the_wait_always_comes_before_the_click(self):
        actual = run_script(2, "order")
        self.check("first step: wait, then click, then the next wait", "Ctrl+C during wait 2",
                   [WAIT, CLICK, WAIT], actual["calls"])

    def test_importing_it_also_starts_the_loop(self):
        # There is no `if __name__ == "__main__":` guard, so importing the file runs the
        # loop too. The refactor keeps that (adding a guard would change behaviour).
        actual = run_script(2, "imported", run_name="noscreensaver")
        self.check("imported as a module: outcome and calls", "Ctrl+C during wait 2",
                   ("stopped by Ctrl+C", [WAIT, CLICK, WAIT]),
                   (actual["outcome"], actual["calls"]))

    def test_the_same_input_gives_the_same_trace_every_time(self):
        first, second = run_script(ORDINARY, "repeat"), run_script(ORDINARY, "repeat")
        self.check("ordinary input twice: identical", "Ctrl+C during wait 4", first, second)


if __name__ == "__main__":
    unittest.main(verbosity=2)
