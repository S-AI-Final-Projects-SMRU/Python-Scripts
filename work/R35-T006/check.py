#!/usr/bin/env python3
"""R35-T006 check: run the No Screensaver behaviour tests and save evidence.

Usage, from the repository root:
    python3 work/R35-T006/check.py              -> writes work/R35-T006/results.md
    python3 work/R35-T006/check.py --baseline   -> writes work/R35-T006/baseline.md
                                                   (run this before editing noscreensaver.py)

It runs only No Screensaver/NoScreensaverTest.py with unittest (the test framework the
repository's existing tests use). Those tests replace pyautogui with a fake that records
calls and presses Ctrl+C at a chosen moment, so nothing waits, nothing clicks and no
screen, network or account is involved.

The task is a refactor, so the same tests must pass before and after it, with the same
recorded behaviour. The evidence file therefore also shows:
  - the sha256 of the test file   (must be the SAME in baseline.md and results.md:
                                    the same tests were run both times)
  - the sha256 of noscreensaver.py (DIFFERENT: the code changed)
  - every recorded call trace and a fingerprint of all of them
                                   (the SAME: the behaviour did not change)

Dependencies: none beyond Python 3. noscreensaver.py itself needs pyautogui to really
run (python3 -m pip install pyautogui), but these checks never import it.

Exit code: 0 only if at least one test ran and every test passed; otherwise 1.
"""
import datetime
import hashlib
import io
import json
import os
import platform
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TEST_DIR = os.path.join(REPO, "No Screensaver")
TEST_FILE = "NoScreensaverTest.py"
TEST_MODULE = "NoScreensaverTest"
SCRIPT = os.path.join(TEST_DIR, "noscreensaver.py")


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def cell(value):
    """One markdown table cell."""
    text = value if isinstance(value, str) and "\n" not in value else repr(value)
    return "`%s`" % text.replace("|", "\\|").replace("`", "'")


def short_trace(calls):
    """Write a call list compactly: a repeated (wait, click) pair is shown once with a count."""
    parts, i = [], 0
    while i < len(calls):
        pair = calls[i:i + 2]
        n = 0
        while calls[i + 2 * n:i + 2 * n + 2] == pair and len(pair) == 2:
            n += 1
        if n > 1:
            parts.append("%d x [%s]" % (n, ", ".join(" ".join(map(str, c)) for c in pair)))
            i += 2 * n
        else:
            parts.append(" ".join(map(str, calls[i])))
            i += 1
    return ", ".join(parts)


def fingerprint(traces):
    return hashlib.sha256(json.dumps(traces, sort_keys=True).encode()).hexdigest()[:16]


def source_lines(module):
    for description, (filename, lines, code) in module.SOURCE_LINES.items():
        where = ", ".join("%s:L%d" % (filename, n) for n in lines) or "NOT FOUND"
        yield description, where, code


def write_evidence(path, run_label, command, result, log, module):
    passed = result.testsRun - len(result.failures) - len(result.errors)
    status = "PASS" if result.wasSuccessful() and result.testsRun > 0 else "FAIL"
    out = []
    out.append("# R35-T006 evidence: No Screensaver behaviour tests\n")
    out.append("- Run: %s" % run_label)
    out.append("- Command: `%s`" % command)
    out.append("- Date (UTC): %s" % datetime.datetime.now(datetime.timezone.utc)
               .strftime("%Y-%m-%d %H:%M:%S"))
    out.append("- Tests run: %d, passed: %d, failures: %d, errors: %d -> **%s**\n"
               % (result.testsRun, passed, len(result.failures), len(result.errors), status))

    out.append("## What was run\n")
    out.append("| item | value |\n|---|---|")
    out.append("| python | %s |" % platform.python_version())
    out.append("| platform | %s |" % platform.platform())
    out.append("| pyautogui | not needed: replaced by a recording fake |")
    out.append("| test file sha256 (same before and after = same tests) | `%s` |"
               % sha256(os.path.join(TEST_DIR, TEST_FILE)))
    out.append("| noscreensaver.py sha256 (the code under test) | `%s` |" % sha256(SCRIPT))
    if module is not None:
        out.append("| behaviour fingerprint (sha256 of every trace below) | `%s` |"
                   % fingerprint(module.TRACES))

    if module is None:
        out.append("\nThe test module could not be loaded; see the unittest output below.")
    else:
        out.append("\n## Preconditions and the source lines that set each one up\n")
        out.append("| precondition | source line(s) | code |\n|---|---|---|")
        for description, where, code in source_lines(module):
            out.append("| %s | %s | %s |" % (description, where, cell(code)))

        out.append("\n## Inputs (fixtures) and expected results, written by hand\n")
        out.append("- **smallest**: Ctrl+C during wait %d -> expected calls %s"
                   % (module.SMALLEST, cell(module.SMALLEST_EXPECTED["calls"])))
        out.append("- **ordinary**: 3 full steps, Ctrl+C during wait %d -> expected calls %s"
                   % (module.ORDINARY, cell(module.ORDINARY_EXPECTED["calls"])))
        out.append("- both: nothing printed, no error output, no file created, "
                   "stopped by Ctrl+C")

        out.append("\n## Every run of the script (recorded pyautogui calls)\n")
        out.append("| test | input | run as | outcome | calls |\n|---|---|---|---|---|")
        for run in module.TRACES:
            out.append("| %s | %s | %s | %s | %s |" % (
                run["test"], run["input"], cell(run["run as"]), run["outcome"],
                cell(short_trace(run["calls"]))))

        out.append("\n## Expected vs actual\n")
        out.append("| check | input | expected | actual | result |\n|---|---|---|---|---|")
        for row in module.REPORT:
            expected, actual = row["expected"], row["actual"]
            if isinstance(expected, list) and len(expected) > 10:
                expected, actual = short_trace(expected), short_trace(actual) \
                    if isinstance(actual, list) else actual
            out.append("| %s | %s | %s | %s | %s |" % (
                row["check"], cell(row["input"]), cell(expected), cell(actual),
                row["result"]))

    out.append("\n## unittest output\n")
    out.append("```\n%s```" % log)
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def main():
    baseline = "--baseline" in sys.argv[1:]
    command = "python3 work/R35-T006/check.py" + (" --baseline" if baseline else "")
    out_file = os.path.join(HERE, "baseline.md" if baseline else "results.md")
    run_label = ("baseline, before noscreensaver.py was edited" if baseline
                 else "final, after the refactor")

    suite = unittest.defaultTestLoader.discover(TEST_DIR, pattern=TEST_FILE,
                                                top_level_dir=TEST_DIR)
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    print(log.getvalue(), end="")

    module = sys.modules.get(TEST_MODULE)
    if module is not None:
        print("Preconditions (source lines):")
        for description, where, code in source_lines(module):
            print("  %-22s %-28s <- %s" % (where, code, description))
        print("\nRecorded behaviour:")
        for run in module.TRACES:
            print("  %-15s %-22s %s" % (run["test"], run["input"], short_trace(run["calls"])))
        print("\nTest file sha256:          %s" % sha256(os.path.join(TEST_DIR, TEST_FILE)))
        print("noscreensaver.py sha256:   %s" % sha256(SCRIPT))
        print("Behaviour fingerprint:     %s" % fingerprint(module.TRACES))

    write_evidence(out_file, run_label, command, result, log.getvalue(), module)
    print("\nCommand: %s" % command)
    print("Tests run: %d (nonzero required)" % result.testsRun)
    print("Evidence saved to %s" % os.path.relpath(out_file, REPO))

    ok = result.wasSuccessful() and result.testsRun > 0
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
