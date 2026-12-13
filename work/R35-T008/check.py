#!/usr/bin/env python3
"""R35-T008 check: run the getInformation failure-path tests and save evidence.

Usage, from the repository root:
    python3 work/R35-T008/check.py              -> writes work/R35-T008/results.md
    python3 work/R35-T008/check.py --baseline   -> writes work/R35-T008/baseline.md
                                                   (run this before editing univRanking.py)

It runs only University Rankings/UnivRankingFailureTest.py with unittest (the test
framework the repository's existing tests use). That file loads only univRanking.py
(stopped at its input() prompt) and runs getInformation in fresh temporary folders, so
no keyboard, network or repository file is involved.

Dependencies: univRanking.py imports one package, pandas. It is listed in
work/R35-T008/requirements.txt. The check looks for it first; if it is missing, the
check installs it and runs again, so it also works in a clean environment:
  1. python -m pip install -r work/R35-T008/requirements.txt, into the Python that runs
     the check;
  2. if that is not allowed (e.g. a system Python marked "externally managed"), into a
     private virtual environment in the system temp folder, which is then used to run
     the check.
If neither works (e.g. no network), it prints what is missing and how to install it,
and exits 1 without running the tests. Add --no-install to only report what is missing.

Exit code: 0 only if at least one test ran and every test passed; otherwise 1.
"""
import datetime
import importlib
import io
import os
import platform
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TEST_DIR = os.path.join(REPO, "University Rankings")
TEST_FILE = "UnivRankingFailureTest.py"
TEST_MODULE = "UnivRankingFailureTest"

# The package univRanking.py imports (L1): (import name, pip package).
REQUIRED = [("pandas", "pandas")]
REQUIREMENTS = os.path.join(HERE, "requirements.txt")
PRIVATE_VENV = os.path.join(tempfile.gettempdir(), "r35-t008-check-venv")
RERUN_FLAG = "R35_T008_CHECK_RERUN"  # set when the check runs itself again


def missing_dependencies():
    """[(pip package, reason)] for each required package that cannot be imported."""
    missing = []
    for module, package in REQUIRED:
        try:
            importlib.import_module(module)
        except ImportError as error:
            missing.append((package, "%s: %s" % (type(error).__name__, error)))
    return missing


def pip_install(python):
    """Install REQUIREMENTS with `python`; True if pip succeeded."""
    command = [python, "-m", "pip", "install", "--disable-pip-version-check", "-q",
               "-r", REQUIREMENTS]
    print("  $ %s" % " ".join(command))
    return subprocess.run(command).returncode == 0


def install_dependencies():
    """Install the requirements; return the Python to run the check with, or None."""
    if pip_install(sys.executable):
        return sys.executable
    print("  Could not install into this Python. Trying a private virtual environment:")
    bin_dir = "Scripts" if os.name == "nt" else "bin"
    venv_python = os.path.join(PRIVATE_VENV, bin_dir,
                               "python.exe" if os.name == "nt" else "python")
    if not os.path.exists(venv_python):
        print("  $ %s -m venv %s" % (sys.executable, PRIVATE_VENV))
        if subprocess.run([sys.executable, "-m", "venv", PRIVATE_VENV]).returncode != 0:
            return None
    return venv_python if pip_install(venv_python) else None


def run_again(python):
    """Run this check again with `python` (so the new packages are imported fresh)."""
    env = dict(os.environ)
    env[RERUN_FLAG] = "1"
    return subprocess.run([python, os.path.abspath(__file__)] + sys.argv[1:],
                          env=env).returncode


def version(name):
    try:
        return importlib.import_module(name).__version__
    except Exception:  # noqa
        return "not installed"


def cell(value):
    """One markdown table cell: repr() keeps newlines visible."""
    text = value if isinstance(value, str) and "\n" not in value else repr(value)
    return "`%s`" % text.replace("|", "\\|").replace("`", "'")


def block(text):
    return "```\n%s```" % (text if text.endswith("\n") or not text else text + "\n") \
        if text else "_(empty file)_"


def source_lines(module):
    for description, (filename, lines, which, code) in module.SOURCE_LINES.items():
        if not lines:
            where = "NOT FOUND"
        elif len(lines) == 1:
            where = "%s:L%d" % (filename, lines[0])
        else:
            where = "%s:L%d (of %s)" % (filename, which, ", ".join("L%d" % n for n in lines))
        yield description, where, code


def write_evidence(path, run_label, command, result, log, module):
    passed = result.testsRun - len(result.failures) - len(result.errors)
    status = "PASS" if result.wasSuccessful() and result.testsRun > 0 else "FAIL"
    out = []
    out.append("# R35-T008 evidence: getInformation failure path\n")
    out.append("- Run: %s" % run_label)
    out.append("- Command: `%s`" % command)
    out.append("- Date (UTC): %s" % datetime.datetime.now(datetime.timezone.utc)
               .strftime("%Y-%m-%d %H:%M:%S"))
    out.append("- Tests run: %d, passed: %d, failures: %d, errors: %d -> **%s**\n"
               % (result.testsRun, passed, len(result.failures), len(result.errors), status))

    out.append("## Tool versions\n")
    out.append("| tool | version |\n|---|---|")
    out.append("| python | %s |" % platform.python_version())
    out.append("| platform | %s |" % platform.platform())
    out.append("| pandas | %s |" % version("pandas"))
    out.append("| numpy (used by pandas) | %s |" % version("numpy"))

    if module is None:
        out.append("\nThe test module could not be loaded; see the unittest output below.")
    else:
        out.append("\n## Preconditions and the source lines that set each one up\n")
        out.append("| precondition | source line | code |\n|---|---|---|")
        for description, where, code in source_lines(module):
            out.append("| %s | %s | %s |" % (description, where, cell(code)))

        out.append("\n## Inputs (fixtures)\n")
        for name, files in [("smallest", module.SMALLEST), ("ordinary", module.ORDINARY)]:
            out.append("- **%s**: `TopUni.csv` %s, `capitals.csv` %s"
                       % (name, cell(files["ranking"]), cell(files["capitals"])))
        out.append("- **empty files**: only the header row in each file")
        out.append("- failing countries: smallest `'France'` (not in the file), ordinary "
                   "`'japan'` (lower-case typo), empty files `'Japan'`; then `'Japan'` "
                   "succeeds")
        out.append("- before each failing call, output.txt holds "
                   "`'report from an earlier run\\n'`")

        out.append("\n## The failure, as observed\n")
        out.append("| case | country | exception | raised in, line | state at that moment |")
        out.append("|---|---|---|---|---|")
        for name in ("smallest", "ordinary", "empty files"):
            f = module.FAILURES.get(name)
            if f and "exception" in f:
                out.append("| %s | %s | %s | %s | %s |" % (
                    name, cell(f["country"]), cell(f["exception"]),
                    cell("%s, L%d" % (f["function"], f["line"])), cell(f["state"])))
        for name in ("smallest", "ordinary", "empty files"):
            f = module.FAILURES.get(name)
            if f and "exception" in f:
                out.append("\n**%s**: output.txt while the caller still holds the "
                           "exception:\n\n%s\n" % (name, block(
                               f["output.txt while the exception is held"])))
                out.append("output.txt after the exception is released:\n\n%s"
                           % block(f["output.txt after the exception is released"]))
        kept = module.FAILURES.get("kept exception")
        if kept:
            out.append("\n**kept exception** (failed call on the ordinary files is kept; "
                       "valid call on the smallest files; then the error is let go). "
                       "output.txt right after the valid call:\n\n%s\n"
                       % block(kept["report before letting go"]))
            out.append("output.txt after the caller lets go of the kept error:\n\n%s"
                       % block(kept["report after letting go"]))

        out.append("\n## Expected reports for the valid calls (written by hand)\n")
        out.append("smallest, `'Japan'`:\n\n%s\n" % block(module.SMALLEST_REPORT))
        out.append("ordinary, `'Japan'`:\n\n%s" % block(module.ORDINARY_REPORT))

        out.append("\n## Warnings Python reported during each call\n")
        out.append("| call | warnings |\n|---|---|")
        for label, found in module.WARNINGS.items():
            out.append("| %s | %s |" % (label, cell("; ".join(found) or "none")))

        out.append("\n## Expected vs actual\n")
        out.append("| check | input | expected | actual | result |\n|---|---|---|---|---|")
        for row in module.REPORT:
            out.append("| %s | %s | %s | %s | %s |" % (
                row["check"], cell(row["input"]), cell(row["expected"]),
                cell(row["actual"]), row["result"]))

    out.append("\n## unittest output\n")
    out.append("```\n%s```" % log)
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def main():
    baseline = "--baseline" in sys.argv[1:]
    command = "python3 work/R35-T008/check.py" + (" --baseline" if baseline else "")
    out_file = os.path.join(HERE, "baseline.md" if baseline else "results.md")
    run_label = ("baseline, before univRanking.py was edited" if baseline
                 else "final, after the repair and the explanation")

    missing = missing_dependencies()
    if missing:
        print("univRanking.py needs a package that is not installed for this Python")
        print("(%s):" % sys.executable)
        for package, reason in missing:
            print("  - %-10s (%s)" % (package, reason))
        if "--no-install" not in sys.argv[1:] and not os.environ.get(RERUN_FLAG):
            print("\nInstalling it from %s ..." % os.path.relpath(REQUIREMENTS, REPO))
            python = install_dependencies()
            if python:
                print("Installed. Running the check again with %s\n" % python)
                return run_again(python)
            print("Could not install it.")
        print("\nCannot run the R35-T008 checks. Install the package, then run again:")
        print("    python3 -m pip install -r work/R35-T008/requirements.txt")
        print("\nCommand: %s" % command)
        print("Tests run: 0 (no test was run; nonzero required). No evidence file was written.")
        print("RESULT: FAIL (missing dependency)")
        return 1

    suite = unittest.defaultTestLoader.discover(TEST_DIR, pattern=TEST_FILE,
                                                top_level_dir=TEST_DIR)
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    print(log.getvalue(), end="")

    module = sys.modules.get(TEST_MODULE)
    if module is not None:
        print("Preconditions (source lines):")
        for description, where, code in source_lines(module):
            print("  %-36s %s\n  %36s <- %s" % (where, code, "", description))
        print("\nFailure observed:")
        for name in ("smallest", "ordinary", "empty files"):
            f = module.FAILURES.get(name)
            if f and "exception" in f:
                print("  %-12s %-10r %s at %s L%d; output.txt held: %d bytes, released: %d bytes"
                      % (name, f["country"], f["exception"], f["function"], f["line"],
                         len(f["output.txt while the exception is held"]),
                         len(f["output.txt after the exception is released"])))
        kept = module.FAILURES.get("kept exception")
        if kept:
            print("  kept error: later valid report %s after letting go of the error"
                  % ("UNCHANGED" if kept["report before letting go"] ==
                     kept["report after letting go"] else "OVERWRITTEN"))

    write_evidence(out_file, run_label, command, result, log.getvalue(), module)
    print("\nCommand: %s" % command)
    print("Tests run: %d (nonzero required)" % result.testsRun)
    print("Evidence saved to %s" % os.path.relpath(out_file, REPO))

    ok = result.wasSuccessful() and result.testsRun > 0
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
