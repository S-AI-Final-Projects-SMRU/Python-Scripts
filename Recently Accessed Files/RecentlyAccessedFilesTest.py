"""Mutation-resistant tests for get_file_access_time in
Recently Accessed Files/recently_accessed_files.py (task R35-T010).

Run them with:  python3 work/R35-T010/check.py   (from the repository root)

get_file_access_time(file_path) (L4-5) returns os.path.getatime(file_path): the time the
file was last ACCESSED, as a float number of seconds since 1 Jan 1970 (README). It is
used twice by get_recently_accessed_files: to apply time_threshold (L15) and to sort the
result newest first (L18).

The mistake these tests must catch: getatime -> getmtime (the time the file was last
MODIFIED). A weak test creates a file and checks the time it gets back; that cannot see
the mistake, because a new file's access and modification times are the same. These
tests set the two times to DIFFERENT known values with os.utime, so the access time is
the only right answer.

What the tests control:
  - files and their times: every file is created in a fresh temporary folder and its
    access and modification times are then set exactly (in nanoseconds) with os.utime.
    After that the tests never read a file's contents: on most systems reading a file
    can update its access time.
  - clock: the code does not read the clock; all times are fixed numbers.
  - keyboard: main() (which asks for a folder) is not called; the file only calls it
    under `if __name__ == "__main__":`.
  - network, GUI: not used.
No third-party package is needed.

All literal inputs and expected outputs below were written by hand from reading the
source, before the source was edited.
"""
import importlib.util
import json
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "recently_accessed_files.py")

# Filled while the tests run; work/R35-T010/check.py writes them into the evidence file.
REPORT = []        # every check: {check, input, expected, actual, result}
SOURCE_LINES = {}  # precondition -> (file, [line numbers], code)


def load_module():
    spec = importlib.util.spec_from_file_location("recently_accessed_files", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


raf = load_module()

NS = 1_000_000_000  # nanoseconds in a second

# ---------------------------------------------------------------------------
# Inputs and expected results (literal, worked out by hand)
# ---------------------------------------------------------------------------
# Smallest valid input: one empty file, accessed at 1,000,000,000 s
# (2001-09-09 01:46:40 UTC) and last modified earlier, at 900,000,000 s.
FILE_SMALLEST = {"name": "a", "content": b"",
                 "atime_ns": 1_000_000_000 * NS, "mtime_ns": 900_000_000 * NS,
                 "expected": 1000000000.0}
# Ordinary input: a small text file accessed at 1,765,000,000.5 s and modified one
# million seconds earlier, at 1,764,000,000.25 s (both fractions are exact in binary).
FILE_ORDINARY = {"name": "report.txt", "content": b"hello\n",
                 "atime_ns": 1_765_000_000_500_000_000, "mtime_ns": 1_764_000_000_250_000_000,
                 "expected": 1765000000.5}

# The anchor recently_accessed_files = [] (L9): with no files it is returned empty.
FOLDER_SMALLEST = {"files": {}, "expected": [], "threshold": None}
# Ordinary folder: three files, one in a sub-folder. Their access-time order is the
# reverse of their modification-time order, so a sort by the wrong time is visible.
FOLDER_ORDINARY = {
    "files": {  # path: (access time s, modification time s)
        "notes.txt": (1_765_000_300, 1_765_000_100),
        "sub/photo.png": (1_765_000_200, 1_765_000_300),
        "todo.md": (1_765_000_100, 1_765_000_200),
    },
    # newest access first: 300, 200, 100
    "expected": ["notes.txt", "sub/photo.png", "todo.md"],
    # time_threshold 1,765,000,200: accessed at or after it (>=, L15) -> 300 and 200
    "threshold": 1_765_000_200,
    "expected with threshold": ["notes.txt", "sub/photo.png"],
}

# The one assertion the deliberate mistake (getatime -> getmtime) must fail.
NAMED_ASSERTION = "smallest file: returns its access time, as a float"

PRECONDITIONS = [
    ("only the standard library is used", "import os"),
    ("get_file_access_time takes one path", "def get_file_access_time(file_path):"),
    ("THE PROTECTED LINE: the ACCESS time (st_atime) is returned",
     "return os.path.getatime(file_path)"),
    ("the result list starts empty (anchor)", "recently_accessed_files = []"),
    ("each file's access time is read once for the threshold",
     "file_access_time = get_file_access_time(file_path)"),
    ("files accessed AT or after the threshold are kept (>=)",
     "if time_threshold is None or file_access_time >= time_threshold:"),
    ("the list is sorted by access time, newest first",
     "return sorted(recently_accessed_files, key=lambda file_path: "
     "get_file_access_time(file_path), reverse=True)"),
    ("loading the file does not ask for a folder", 'if __name__ == "__main__":'),
]


def make_file(folder, name, content, atime_ns, mtime_ns):
    path = os.path.join(folder, *name.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(content)
    os.utime(path, ns=(atime_ns, mtime_ns))
    return path


def file_state(path):
    """What a call must not change: size, access time and modification time (ns)."""
    st = os.stat(path)
    return (st.st_size, st.st_atime_ns, st.st_mtime_ns)


def make_folder(folder, spec):
    for name, (atime, mtime) in spec["files"].items():
        make_file(folder, name, name.encode(), atime * NS, mtime * NS)


def relative(folder, paths):
    return [os.path.relpath(p, folder).replace(os.sep, "/") for p in paths]


class RecentlyAccessedTest(unittest.TestCase):
    def check(self, name, given, expected, actual):
        """Record expected vs actual for the evidence file, then assert."""
        REPORT.append({"check": name, "input": given, "expected": expected, "actual": actual,
                       "result": "PASS" if expected == actual else "FAIL"})
        self.assertEqual(expected, actual,
                         "%s: expected %r, actual %r" % (name, expected, actual))


class PreconditionTests(RecentlyAccessedTest):
    def test_each_precondition_is_set_up_by_a_source_line(self):
        with open(SCRIPT) as f:
            lines = [line.split("  #")[0].strip() for line in f.read().splitlines()]
        for description, code in PRECONDITIONS:
            found = [n for n, line in enumerate(lines, start=1) if line == code]
            SOURCE_LINES[description] = ("recently_accessed_files.py", found, code)
            self.check("precondition: " + description, code, 1, len(found))


class GetFileAccessTimeTests(RecentlyAccessedTest):
    """get_file_access_time itself: value, type, and that it changes nothing."""

    def run_file(self, label, spec):
        given = "%s file %r: atime %s ns, mtime %s ns" % (
            label, spec["name"], spec["atime_ns"], spec["mtime_ns"])
        with tempfile.TemporaryDirectory() as folder:
            path = make_file(folder, spec["name"], spec["content"],
                             spec["atime_ns"], spec["mtime_ns"])
            before = file_state(path)
            result = raf.get_file_access_time(path)
            again = raf.get_file_access_time(path)
            after = file_state(path)
        return given, result, again, before, after

    def test_smallest_input(self):
        given, result, again, before, after = self.run_file("smallest", FILE_SMALLEST)
        # First check in this test, so it is always evaluated (also for a mutant).
        self.check(NAMED_ASSERTION, given, (FILE_SMALLEST["expected"], "float"),
                   (result, type(result).__name__))
        self.check("smallest file: a second call gives the same value", given,
                   FILE_SMALLEST["expected"], again)
        self.check("smallest file: size and times unchanged by the calls", given,
                   (0, FILE_SMALLEST["atime_ns"], FILE_SMALLEST["mtime_ns"]), after)

    def test_ordinary_input(self):
        given, result, again, before, after = self.run_file("ordinary", FILE_ORDINARY)
        self.check("ordinary file: returns its access time, fraction included", given,
                   (FILE_ORDINARY["expected"], "float"), (result, type(result).__name__))
        self.check("ordinary file: size and times unchanged by the calls", given,
                   (6, FILE_ORDINARY["atime_ns"], FILE_ORDINARY["mtime_ns"]), after)

    def test_fresh_equivalent_files_give_equal_results(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = [make_file(folder, name, FILE_ORDINARY["content"],
                               FILE_ORDINARY["atime_ns"], FILE_ORDINARY["mtime_ns"])
                     for name in ("copy1.txt", "copy2.txt")]
            results = [raf.get_file_access_time(p) for p in paths]
        self.check("two fresh files with the same times: the same result",
                   "copy1.txt and copy2.txt, ordinary times", [1765000000.5, 1765000000.5],
                   results)

    def test_missing_file_raises(self):
        with tempfile.TemporaryDirectory() as folder:
            try:
                raf.get_file_access_time(os.path.join(folder, "missing.txt"))
                outcome = "no error"
            except OSError as error:
                outcome = type(error).__name__
        self.check("a file that does not exist", "missing.txt", "FileNotFoundError", outcome)


class RecentlyAccessedFilesTests(RecentlyAccessedTest):
    """Where the access time is used: the threshold (L15) and the order (L18)."""

    def test_smallest_input_empty_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            result = raf.get_recently_accessed_files(folder)
        self.check("empty folder: an empty list", "empty folder", ([], "list"),
                   (result, type(result).__name__))

    def test_ordinary_folder_newest_access_first(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, FOLDER_ORDINARY)
            states = {n: file_state(os.path.join(folder, *n.split("/")))
                      for n in FOLDER_ORDINARY["files"]}
            result = raf.get_recently_accessed_files(folder)
            after = {n: file_state(os.path.join(folder, *n.split("/")))
                     for n in FOLDER_ORDINARY["files"]}
            self.check("ordinary folder: every file, newest ACCESS first", "ordinary folder",
                       FOLDER_ORDINARY["expected"], relative(folder, result))
        self.check("ordinary folder: no file's size or times changed", "ordinary folder",
                   states, after)

    def test_ordinary_folder_with_threshold(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, FOLDER_ORDINARY)
            result = raf.get_recently_accessed_files(folder, FOLDER_ORDINARY["threshold"])
            self.check("ordinary folder, threshold 1765000200: accessed at or after it",
                       "ordinary folder", FOLDER_ORDINARY["expected with threshold"],
                       relative(folder, result))


def tearDownModule():
    """check.py runs these tests on mutated copies of the source in other processes; it
    asks for the report as JSON through this environment variable."""
    path = os.environ.get("R35_T010_REPORT_JSON")
    if path:
        with open(path, "w") as f:
            json.dump(REPORT, f, default=repr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
