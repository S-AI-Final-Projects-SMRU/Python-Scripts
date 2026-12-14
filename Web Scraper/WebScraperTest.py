"""Contract regression tests for Web Scraper/Web_Scraper.py (task R35-T001).

Run them with:  python3 work/R35-T001/check.py   (from the repository root)

Web_Scraper.py is a script: all of its code runs as soon as the file is
executed, and it has no function to call. So every test runs the real file
with runpy, and only two things are replaced by fixtures:

  * network: requests.get is patched to return a fake response holding
    literal HTML, so no real web request is ever made;
  * files:   the script runs inside a fresh temporary folder, so
    blog_titles.txt is written there and never into the repository.

The expected values below were worked out by hand from reading the source,
before the script was run or edited. Printed output (the script's "returned
value") and the file it writes (its "mutation") are tested separately.
"""
import io
import os
import runpy
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "Web_Scraper.py")

# Every check appends {check, input, expected, actual, result} here.
# work/R35-T001/check.py writes this list into the evidence file.
REPORT = []
# Precondition -> (line number, code) in Web_Scraper.py, filled by PreconditionTests.
SOURCE_LINES = {}

# ---------------------------------------------------------------------------
# Fixtures: literal inputs
# ---------------------------------------------------------------------------
URL = "https://www.python.org/blogs/"

# Smallest supported input: a valid page that has no blog titles at all.
SMALLEST_HTML = b"<html></html>"

# Ordinary input: two real titles (one padded with spaces, one inside a link)
# plus two decoys that must be ignored (wrong class, wrong tag).
ORDINARY_HTML = b"""<html><body>
<h2 class="blog-title">  Python 3.14 released  </h2>
<h2 class="blog-title"><a href="/pycon">Welcome to PyCon</a></h2>
<h2 class="sidebar">Not a blog title</h2>
<h3 class="blog-title">Wrong tag</h3>
</body></html>"""

# Repeated-value boundary: the same title twice. Nothing is de-duplicated.
REPEATED_HTML = b"""<html><body>
<h2 class="blog-title">Same title</h2>
<h2 class="blog-title">Same title</h2>
</body></html>"""

FIXTURES = {
    "smallest": SMALLEST_HTML,
    "ordinary": ORDINARY_HTML,
    "repeated": REPEATED_HTML,
}

# ---------------------------------------------------------------------------
# Independently calculated expected outputs
# ---------------------------------------------------------------------------
# print("Python.org Blog Titles:\n") prints the text, its own "\n", then print's "\n".
HEADER = "Python.org Blog Titles:\n\n"
# print("\nBlog titles saved to 'blog_titles.txt'.") starts with an empty line.
FOOTER = "\nBlog titles saved to 'blog_titles.txt'.\n"

EXPECTED_STDOUT = {
    "smallest": HEADER + FOOTER,
    "ordinary": HEADER + "1. Python 3.14 released\n2. Welcome to PyCon\n" + FOOTER,
    "repeated": HEADER + "1. Same title\n2. Same title\n" + FOOTER,
}
EXPECTED_FILE = {
    "smallest": "",
    "ordinary": "Python 3.14 released\nWelcome to PyCon\n",
    "repeated": "Same title\nSame title\n",
}

# Each precondition the tests rely on, and the exact source code that sets it up.
PRECONDITIONS = [
    ("the page address is fixed",
     'URL = "https://www.python.org/blogs/"'),
    ("exactly one GET request is made, to URL",
     "response = requests.get(URL)"),
    ("only response.content is read, parsed with html.parser",
     'soup = BeautifulSoup(response.content, "html.parser")'),
    ("titles are the <h2> tags with class blog-title",
     "titles = soup.find_all('h2', class_='blog-title')"),
    ("printed titles are numbered from 1 and stripped",
     'print(f"{i}. {title.get_text(strip=True)}")'),
    ("blog_titles.txt is opened in write mode, in the current folder",
     'with open("blog_titles.txt", "w") as file:'),
    ("each saved line is the stripped title plus a newline",
     'file.write(title.get_text(strip=True) + "\\n")'),
]


class FakeResponse:
    """Stands in for requests.Response. The script only reads .content."""

    def __init__(self, content):
        self.content = content


def run_script(html, existing_file=None):
    """Run Web_Scraper.py once, with the network and working folder replaced.

    Returns (printed text, blog_titles.txt contents or None,
    sorted names of files left in the folder, the fake requests.get).
    """
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        saved_path = os.path.join(tmp, "blog_titles.txt")
        if existing_file is not None:
            with open(saved_path, "w") as f:
                f.write(existing_file)
        printed = io.StringIO()
        with mock.patch("requests.get", return_value=FakeResponse(html)) as fake_get:
            os.chdir(tmp)
            try:
                with redirect_stdout(printed):
                    runpy.run_path(SCRIPT, run_name="__main__")
            finally:
                os.chdir(old_cwd)
        saved = None
        if os.path.exists(saved_path):
            with open(saved_path) as f:
                saved = f.read()
        files = sorted(os.listdir(tmp))
    return printed.getvalue(), saved, files, fake_get


class ContractTest(unittest.TestCase):
    def check(self, name, given, expected, actual):
        """Record expected vs actual for the evidence file, then assert."""
        REPORT.append({
            "check": name,
            "input": given,
            "expected": expected,
            "actual": actual,
            "result": "PASS" if expected == actual else "FAIL",
        })
        self.assertEqual(expected, actual,
                         "%s: expected %r, actual %r" % (name, expected, actual))


class PreconditionTests(ContractTest):
    """Each precondition is named together with the source line that sets it up."""

    def test_each_precondition_is_set_up_by_one_source_line(self):
        with open(SCRIPT) as f:
            lines = f.read().splitlines()
        for description, code in PRECONDITIONS:
            with self.subTest(precondition=description):
                found = [n for n, line in enumerate(lines, start=1) if line.strip() == code]
                where = ", ".join("Web_Scraper.py:L%d" % n for n in found) or "not found"
                if len(found) == 1:
                    SOURCE_LINES[description] = (found[0], code)
                # Expected: the code appears on exactly 1 line of the script.
                self.check("precondition: %s (%s), lines found" % (description, where),
                           code, 1, len(found))


class PrintedResultTests(ContractTest):
    """The script returns nothing; its result is what it prints."""

    def test_smallest_input_prints_only_header_and_footer(self):
        printed, _, _, _ = run_script(SMALLEST_HTML)
        self.check("printed output, smallest input", SMALLEST_HTML,
                   EXPECTED_STDOUT["smallest"], printed)

    def test_ordinary_input_prints_numbered_stripped_titles(self):
        printed, _, _, _ = run_script(ORDINARY_HTML)
        self.check("printed output, ordinary input", ORDINARY_HTML,
                   EXPECTED_STDOUT["ordinary"], printed)

    def test_repeated_titles_are_all_printed(self):
        printed, _, _, _ = run_script(REPEATED_HTML)
        self.check("printed output, repeated title", REPEATED_HTML,
                   EXPECTED_STDOUT["repeated"], printed)


class FileMutationTests(ContractTest):
    """The script's only side effect: it writes blog_titles.txt."""

    def test_smallest_input_writes_an_empty_file(self):
        _, saved, _, _ = run_script(SMALLEST_HTML)
        self.check("blog_titles.txt, smallest input", SMALLEST_HTML,
                   EXPECTED_FILE["smallest"], saved)

    def test_ordinary_input_writes_one_title_per_line(self):
        _, saved, _, _ = run_script(ORDINARY_HTML)
        self.check("blog_titles.txt, ordinary input", ORDINARY_HTML,
                   EXPECTED_FILE["ordinary"], saved)

    def test_repeated_titles_are_all_saved(self):
        _, saved, _, _ = run_script(REPEATED_HTML)
        self.check("blog_titles.txt, repeated title", REPEATED_HTML,
                   EXPECTED_FILE["repeated"], saved)

    def test_existing_file_is_overwritten_not_appended(self):
        _, saved, _, _ = run_script(ORDINARY_HTML, existing_file="OLD TITLE\n")
        self.check("blog_titles.txt already holds 'OLD TITLE'", ORDINARY_HTML,
                   EXPECTED_FILE["ordinary"], saved)

    def test_no_other_file_is_created(self):
        _, _, files, _ = run_script(ORDINARY_HTML)
        self.check("files in the working folder after a run", ORDINARY_HTML,
                   ["blog_titles.txt"], files)


class NetworkTests(ContractTest):
    """The only external dependency: one GET request to the fixed URL."""

    def test_one_get_request_to_the_fixed_url(self):
        _, _, _, fake_get = run_script(ORDINARY_HTML)
        self.check("requests.get calls", ORDINARY_HTML,
                   [mock.call(URL)], fake_get.call_args_list)


if __name__ == "__main__":
    unittest.main(verbosity=2)
