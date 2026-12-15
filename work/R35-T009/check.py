#!/usr/bin/env python3
"""R35-T009 check: test extract_text_from_image, measure its work, and save evidence.

Usage, from the repository root:
    python3 work/R35-T009/check.py              -> writes work/R35-T009/results.md
    python3 work/R35-T009/check.py --baseline   -> writes work/R35-T009/baseline.md
                                                   (run this before editing main.py)
    add --no-real to skip the real-tesseract timings even if tesseract is installed
    add --no-install to only report missing packages instead of installing them

What it runs:
  1. Screenshot to Text/ScreenshotToTextTest.py with unittest (the test framework the
     repository's existing tests use). These tests load only main.py, with stand-in
     tkinter modules and a stand-in for the tesseract program, so they need no OCR
     engine, window, screen or clipboard.
  2. work/R35-T009/experiment.py: 3 input sizes x 5 repetitions, fixed seeds, outputs
     checked outside the timed interval, median and range reported. Part A uses the
     stand-in engine; part B uses the real tesseract program if it is installed.
Timings are reported only: no pass/fail decision depends on speed. The check fails if
a test fails or if any measured call returns the wrong text.

Dependencies: main.py imports two packages, pytesseract and Pillow. They are listed
in work/R35-T009/requirements.txt. The check looks for them first; if one is missing,
the check installs them and runs again, so it also works in a clean environment:
  1. python -m pip install -r work/R35-T009/requirements.txt, into the Python that runs
     the check;
  2. if that is not allowed (e.g. a system Python marked "externally managed"), into a
     private virtual environment in the system temp folder, which is then used to run
     the check.
If neither works (e.g. no network), it prints what is missing and how to install it,
and exits 1 without running anything. Add --no-install to only report what is missing.
The tesseract program itself is needed only for part B (macOS: brew install tesseract;
Ubuntu: sudo apt install tesseract-ocr); without it part B is skipped.

Exit code: 0 only if at least one test ran, every test passed and every measured call
returned the right text; otherwise 1.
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
TEST_DIR = os.path.join(REPO, "Screenshot to Text")
TEST_FILE = "ScreenshotToTextTest.py"
TEST_MODULE = "ScreenshotToTextTest"

# The packages main.py imports (L1-2): (import name, pip package).
REQUIRED = [("pytesseract", "pytesseract"), ("PIL", "Pillow")]
REQUIREMENTS = os.path.join(HERE, "requirements.txt")
PRIVATE_VENV = os.path.join(tempfile.gettempdir(), "r35-t009-check-venv")
RERUN_FLAG = "R35_T009_CHECK_RERUN"  # set when the check runs itself again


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


def cell(value):
    text = value if isinstance(value, str) and "\n" not in value else repr(value)
    return "`%s`" % text.replace("|", "\\|").replace("`", "'")


def span(s):
    return "%.2f (%.2f to %.2f)" % (s["median"], s["min"], s["max"])


def timing_table(rows):
    out = ["| input | n (pixels) | right text (exact) | whole call | engine | read "
           "| python side |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append("| %s | %d | %d/%d (%d) | %s | %s | %s | %s |" % (
            r["input"], r["n"], r["correct"], r["repetitions"], r["exact"], span(r["total"]),
            span(r["engine"]), span(r["read"]), span(r["python side"])))
    return out


def growth(rows, key, minus=0.0):
    """Ratios between consecutive sizes: n, and the median of `key` (minus `minus`)."""
    out = []
    for a, b in zip(rows, rows[1:]):
        ta, tb = a[key]["median"] - minus, b[key]["median"] - minus
        out.append("%s -> %s: n x%.2f, %s x%.2f" % (
            a["input"].split(",")[0], b["input"].split(",")[0], b["n"] / a["n"],
            key + (" minus start-up" if minus else ""), tb / ta if ta > 0 else float("nan")))
    return out


def write_evidence(path, run_label, command, result, log, module, timings):
    passed = result.testsRun - len(result.failures) - len(result.errors)
    measured_ok = all_correct(timings)
    status = "PASS" if result.wasSuccessful() and result.testsRun > 0 and measured_ok \
        else "FAIL"
    a, b = timings.get("A"), timings.get("B")
    out = []
    out.append("# R35-T009 evidence: work done by extract_text_from_image\n")
    out.append("- Run: %s" % run_label)
    out.append("- Command: `%s`" % command)
    out.append("- Date (UTC): %s" % datetime.datetime.now(datetime.timezone.utc)
               .strftime("%Y-%m-%d %H:%M:%S"))
    out.append("- Tests run: %d, passed: %d, failures: %d, errors: %d" % (
        result.testsRun, passed, len(result.failures), len(result.errors)))
    out.append("- Measured calls with the right text: %s -> **%s**\n" % (
        "all" if measured_ok else "NOT ALL", status))

    out.append("## Tool versions\n")
    out.append("| tool | version |\n|---|---|")
    out.append("| python | %s |" % platform.python_version())
    out.append("| platform | %s |" % platform.platform())
    for name in ("pytesseract", "PIL"):
        out.append("| %s | %s |" % ("Pillow" if name == "PIL" else name,
                                     importlib.import_module(name).__version__))
    out.append("| tesseract program | %s |" % ((b or {}).get("tesseract") or
                                               "not used (not installed or --no-real)"))
    out.append("| tkinter | not needed: stand-in modules |")

    if module is not None:
        out.append("\n## Preconditions and the source lines that set each one up\n")
        out.append("| precondition | source line | code |\n|---|---|---|")
        for description, (filename, lines, code) in module.SOURCE_LINES.items():
            where = ", ".join("%s:L%d" % (filename, n) for n in lines) or "NOT FOUND"
            out.append("| %s | %s | %s |" % (description, where, cell(code)))

        out.append("\n## Inputs (fixtures), written by hand before main.py was edited\n")
        for name, case in (("smallest", module.SMALLEST), ("ordinary", module.ORDINARY)):
            out.append("- **%s**: %d x %d image (n = %d) holding %r -> expected %s"
                       % (name, case["width"], case["height"], case["pixels"],
                          case["text"], cell(case["expected"])))
        out.append("- **sizes**: %s" % ", ".join("%d x %d (n = %d)" % s for s in module.SIZES))

    out.append("\n## Operation counts (exact; from the tests)\n")
    out.append("For every input above, one call to extract_text_from_image made exactly 1 "
               "call to pytesseract.image_to_string, which started the engine exactly once "
               "and handed it exactly n pixels; no temporary file was left behind. The "
               "rows are in the Expected vs actual table below.")

    out.append("\n## Timings (milliseconds: median, and range over 5 repetitions)\n")
    out.append("whole call = engine + read + python side. engine = start the tesseract "
               "process, OCR, exit. read = read the text file it wrote. python side = "
               "write the temporary PNG, temp-file handling, clean-up, the wrapper.\n")
    if a:
        out.append("### Part A: stand-in engine (no process start-up, no OCR)\n")
        out.append("Warm-up call (not counted): %.2f ms\n" % a["warm-up ms"])
        out.extend(timing_table(a["rows"]))
        out.append("")
        out.extend("- " + line for line in growth(a["rows"], "python side"))
    if b:
        out.append("\n### Part B: real tesseract program (%s)\n" % b["tesseract"])
        out.append("Warm-up call (not counted): %.2f ms. The first row is the start-up "
                   "measurement: one word, so the engine time is almost all process "
                   "start-up and loading the language data. Right text = the same lines "
                   "in the same order, ignoring empty lines Tesseract adds between "
                   "paragraphs; (exact) = identical text.\n" % b["warm-up ms"])
        out.extend(timing_table(b["rows"]))
        startup = b["rows"][0]["engine"]["median"]
        out.append("")
        out.extend("- " + line for line in growth(b["rows"][1:], "engine", minus=startup))
        out.extend("- " + line for line in growth(b["rows"][1:], "python side"))
    else:
        out.append("\n### Part B: real tesseract program\n\nSkipped: the tesseract program "
                   "is not installed (or --no-real was given).")

    if module is not None:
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


def all_correct(timings):
    rows = [r for part in timings.values() if part for r in part["rows"]]
    return all(r["correct"] == r["repetitions"] for r in rows)


def main():
    baseline = "--baseline" in sys.argv[1:]
    real = "--no-real" not in sys.argv[1:]
    command = "python3 work/R35-T009/check.py" + (" --baseline" if baseline else "") + \
        ("" if real else " --no-real")
    out_file = os.path.join(HERE, "baseline.md" if baseline else "results.md")
    run_label = ("baseline, before main.py was edited" if baseline
                 else "final, after the complexity comment was added")

    missing = missing_dependencies()
    if missing:
        print("main.py needs packages that are not installed for this Python")
        print("(%s):" % sys.executable)
        for package, reason in missing:
            print("  - %-12s (%s)" % (package, reason))
        if "--no-install" not in sys.argv[1:] and not os.environ.get(RERUN_FLAG):
            print("\nInstalling them from %s ..." % os.path.relpath(REQUIREMENTS, REPO))
            python = install_dependencies()
            if python:
                print("Installed. Running the check again with %s\n" % python)
                return run_again(python)
            print("Could not install them.")
        print("\nCannot run the R35-T009 checks. Install the packages, then run again:")
        print("    python3 -m pip install -r work/R35-T009/requirements.txt")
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

    timings = {}
    if module is not None:
        sys.path.insert(0, HERE)
        import experiment
        print("Timing part A (stand-in engine) ...")
        timings["A"] = experiment.part_a(module)
        for line in timing_table(timings["A"]["rows"]):
            print("  " + line)
        if real:
            print("Timing part B (real tesseract) ...")
            timings["B"] = experiment.part_b(module)
            if timings["B"]:
                for line in timing_table(timings["B"]["rows"]):
                    print("  " + line)
            else:
                print("  skipped: the tesseract program is not installed")

    write_evidence(out_file, run_label, command, result, log.getvalue(), module, timings)
    print("\nCommand: %s" % command)
    print("Tests run: %d (nonzero required)" % result.testsRun)
    print("Measured calls with the right text: %s" % ("all" if all_correct(timings)
                                                       else "NOT ALL"))
    print("Evidence saved to %s" % os.path.relpath(out_file, REPO))

    ok = result.wasSuccessful() and result.testsRun > 0 and module is not None \
        and all_correct(timings)
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
