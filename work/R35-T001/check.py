#!/usr/bin/env python3
"""R35-T001 check: run the Web Scraper contract regression tests and save evidence.

Usage, from the repository root:
    python3 work/R35-T001/check.py              -> writes work/R35-T001/results.md
    python3 work/R35-T001/check.py --baseline   -> writes work/R35-T001/baseline.md
                                                   (run this before editing Web_Scraper.py)

It runs only Web Scraper/WebScraperTest.py with unittest (the test framework the
repository's existing tests use). The network and the output file are replaced by
fixtures inside the tests, so no web request is made.

Dependencies: Web_Scraper.py imports two packages, requests and beautifulsoup4 (bs4).
Both are listed in Web Scraper/README.md and in work/R35-T001/requirements.txt. The
check looks for them first; if one is missing, the check installs them and runs again,
so it also works in a clean environment:
  1. python -m pip install -r work/R35-T001/requirements.txt, into the Python that runs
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
TEST_DIR = os.path.join(REPO, "Web Scraper")
TEST_FILE = "WebScraperTest.py"
TEST_MODULE = "WebScraperTest"

# The packages Web_Scraper.py imports (L14-L15): (import name, pip package name).
REQUIRED = [("requests", "requests"), ("bs4", "beautifulsoup4")]
REQUIREMENTS = os.path.join(HERE, "requirements.txt")
PRIVATE_VENV = os.path.join(tempfile.gettempdir(), "r35-t001-check-venv")
RERUN_FLAG = "R35_T001_CHECK_RERUN"  # set when the check runs itself again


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


def tool_versions():
    versions = [("python", platform.python_version()), ("platform", platform.platform())]
    for name, module in (("requests", "requests"), ("beautifulsoup4", "bs4")):
        try:
            versions.append((name, __import__(module).__version__))
        except ImportError:
            versions.append((name, "NOT INSTALLED"))
    return versions


def cell(value):
    """One markdown table cell: repr() keeps newlines and spaces visible."""
    text = value if isinstance(value, str) and not value.count("\n") else repr(value)
    return "`%s`" % text.replace("|", "\\|").replace("`", "'")


def write_evidence(path, run_label, command, result, log, report, source_lines):
    passed = result.testsRun - len(result.failures) - len(result.errors)
    status = "PASS" if result.wasSuccessful() and result.testsRun > 0 else "FAIL"
    out = []
    out.append("# R35-T001 evidence: Web Scraper contract regression tests\n")
    out.append("- Run: %s" % run_label)
    out.append("- Command: `%s`" % command)
    out.append("- Date (UTC): %s" % datetime.datetime.now(datetime.timezone.utc)
               .strftime("%Y-%m-%d %H:%M:%S"))
    out.append("- Tests run: %d, passed: %d, failures: %d, errors: %d -> **%s**\n"
               % (result.testsRun, passed, len(result.failures), len(result.errors), status))

    out.append("## Tool versions\n")
    out.append("| tool | version |\n|---|---|")
    for name, version in tool_versions():
        out.append("| %s | %s |" % (name, version))

    out.append("\n## Preconditions and the source line that sets each one up\n")
    out.append("| precondition | source line | code |\n|---|---|---|")
    for description, (line, code) in source_lines.items():
        out.append("| %s | Web_Scraper.py:L%d | %s |" % (description, line, cell(code)))

    out.append("\n## Inputs (fixtures)\n")
    module = sys.modules.get(TEST_MODULE)
    if module is not None:
        for name, html in module.FIXTURES.items():
            out.append("- **%s**: %s" % (name, cell(html)))
        out.append("- network: `requests.get` is patched to return the fixture above")
        out.append("- files: the script runs in a fresh temporary folder")

    out.append("\n## Expected vs actual\n")
    out.append("| check | expected | actual | result |\n|---|---|---|---|")
    for row in report:
        out.append("| %s | %s | %s | %s |" % (row["check"], cell(row["expected"]),
                                               cell(row["actual"]), row["result"]))

    out.append("\n## unittest output\n")
    out.append("```\n%s```" % log)
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def main():
    baseline = "--baseline" in sys.argv[1:]
    command = "python3 work/R35-T001/check.py" + (" --baseline" if baseline else "")
    out_file = os.path.join(HERE, "baseline.md" if baseline else "results.md")
    run_label = ("baseline, before Web_Scraper.py was edited" if baseline
                 else "final, after the contract docstring was added")

    missing = missing_dependencies()
    if missing:
        print("Web_Scraper.py needs packages that are not installed for this Python")
        print("(%s):" % sys.executable)
        for package, reason in missing:
            print("  - %-15s (%s)" % (package, reason))
        if "--no-install" not in sys.argv[1:] and not os.environ.get(RERUN_FLAG):
            print("\nInstalling them from %s ..." % os.path.relpath(REQUIREMENTS, REPO))
            python = install_dependencies()
            if python:
                print("Installed. Running the check again with %s\n" % python)
                return run_again(python)
            print("Could not install them.")
        print("\nCannot run the R35-T001 checks. Install them (see Web Scraper/README.md),")
        print("then run the check again:")
        print("    python3 -m pip install -r work/R35-T001/requirements.txt")
        print("\nCommand: %s" % command)
        print("Tests run: 0 (no test was run; nonzero required). No evidence file was written.")
        print("RESULT: FAIL (missing dependencies)")
        return 1

    suite = unittest.defaultTestLoader.discover(TEST_DIR, pattern=TEST_FILE,
                                                top_level_dir=TEST_DIR)
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    print(log.getvalue(), end="")

    module = sys.modules.get(TEST_MODULE)
    report = module.REPORT if module else []
    source_lines = module.SOURCE_LINES if module else {}

    print("Preconditions (source lines):")
    for description, (line, code) in source_lines.items():
        print("  Web_Scraper.py:L%-3d %s  <- %s" % (line, code, description))

    write_evidence(out_file, run_label, command, result, log.getvalue(), report, source_lines)
    print("\nCommand: %s" % command)
    print("Tests run: %d (nonzero required)" % result.testsRun)
    print("Evidence saved to %s" % os.path.relpath(out_file, REPO))

    ok = result.wasSuccessful() and result.testsRun > 0
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
