"""Tests for extract_text_from_image in Screenshot to Text/main.py
(task R35-T009: complexity experiment).

Run them with:  python3 work/R35-T009/check.py   (from the repository root)

extract_text_from_image(img) (L6) makes one call, pytesseract.image_to_string(img), and
returns its text; on any exception it prints the error and returns None (L10-12).
Inside that call pytesseract (a) writes the image to a temporary PNG file, (b) starts
the external `tesseract` program once on that file, (c) reads the text file tesseract
writes, and (d) deletes its temporary files.

Input size: n = width x height, the number of pixels in the image.

What the tests control:
  - the OCR engine: the `tesseract` program is replaced by FakeTesseract, a stand-in
    for the process pytesseract starts. It opens the real PNG file that pytesseract
    wrote, counts its pixels, and "recognises" the text stored in the image's first row
    (one character code per pixel, ending at the first pixel that is 0 or 255). It
    writes that text the way Tesseract 5 does: the text and a final newline, or nothing
    for a blank image. So these tests need no OCR engine and their results are exact.
  - GUI: main.py imports tkinter. The tests load it with stand-in tkinter modules, and
    main() (the window) is never called (the file only calls it under
    `if __name__ == "__main__":`). Screen and clipboard are not used.
  - files: pytesseract's temporary files go to the system temp folder; the tests check
    none are left behind.
  - network, clock: not used by the code.
Needs pytesseract and Pillow (python3 -m pip install pytesseract Pillow).

All literal inputs and expected outputs below were written by hand from reading the
source, before the source was edited.
"""
import glob
import importlib.util
import io
import os
import sys
import tempfile
import types
import unittest
from contextlib import contextmanager, redirect_stdout
from errno import ENOENT
from unittest import mock

from PIL import Image
import pytesseract

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "main.py")

# Filled while the tests run; work/R35-T009/check.py writes them into the evidence file.
REPORT = []        # every check: {check, input, expected, actual, result}
SOURCE_LINES = {}  # precondition -> (file, [line numbers], code)


def load_main():
    """Import main.py with stand-in tkinter modules, so no window library is needed."""
    tk = types.ModuleType("tkinter")
    for name in ("Tk", "Frame", "Button", "Text", "Scrollbar"):
        setattr(tk, name, mock.MagicMock(name="tkinter." + name))
    tk.END, tk.RIGHT, tk.Y, tk.WORD = "end", "right", "y", "word"
    tk.filedialog = types.ModuleType("tkinter.filedialog")
    tk.messagebox = types.ModuleType("tkinter.messagebox")
    fakes = {"tkinter": tk, "tkinter.filedialog": tk.filedialog,
             "tkinter.messagebox": tk.messagebox}
    with mock.patch.dict(sys.modules, fakes):
        spec = importlib.util.spec_from_file_location("screenshot_to_text_main", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


main = load_main()


class FakeTesseract:
    """Stands in for the tesseract process that pytesseract starts with subprocess.Popen."""
    runs = []

    def __init__(self, args, **kwargs):
        input_file, output_base, extension = args[1], args[2], args[-1]
        with Image.open(input_file) as image:
            image.load()
            width, height = image.size
            first_row = [image.getpixel((x, 0)) for x in range(width)]
            file_format = image.format
        codes = []
        for value in first_row:
            if value in (0, 255):
                break
            codes.append(value)
        text = bytes(codes).decode("latin-1")
        with open(output_base + "." + extension, "w") as f:
            f.write(text + "\n" if text else "")
        FakeTesseract.runs.append({"size": (width, height), "pixels": width * height,
                                   "file format": file_format,
                                   "file bytes": os.path.getsize(input_file)})
        self.returncode = 0
        self.stdin, self.stdout, self.stderr = io.BytesIO(), io.BytesIO(), io.BytesIO()

    def communicate(self, timeout=None):
        return b"", b""


@contextmanager
def fake_engine():
    """Replace the tesseract program with FakeTesseract; yield its list of runs."""
    FakeTesseract.runs = []
    with mock.patch.object(pytesseract.pytesseract.subprocess, "Popen", FakeTesseract):
        yield FakeTesseract.runs


def text_image(text, width, height, background=255):
    """A grey-scale image whose first row holds `text` (one character code per pixel,
    then a 0 pixel); every other pixel is `background`."""
    image = Image.new("L", (width, height), background)
    codes = list(text.encode("latin-1")) + [0]
    for x, value in enumerate(codes[:width]):
        image.putpixel((x, 0), value)
    return image


def temp_files():
    """pytesseract's temporary files (it names them tess_...)."""
    return set(glob.glob(os.path.join(tempfile.gettempdir(), "tess_*")))


# ---------------------------------------------------------------------------
# Inputs and expected results (literal, worked out by hand)
# ---------------------------------------------------------------------------
# Smallest valid input: a 2 x 1 image holding one character, "A" (code 65), then the end.
SMALLEST = {"text": "A", "width": 2, "height": 1,
            "expected": "A\n", "pixels": 2}
# Ordinary input: a 400 x 200 image holding "Hello, world!".
ORDINARY = {"text": "Hello, world!", "width": 400, "height": 200,
            "expected": "Hello, world!\n", "pixels": 80000}
# Three increasing sizes, each 4 times the pixels of the one before: the work
# extract_text_from_image hands on must be one engine run on exactly n pixels.
SIZES = [(200, 100, 20000), (400, 200, 80000), (800, 400, 320000)]
MISSING_ENGINE_MESSAGE = ("tesseract is not installed or it's not in your PATH. "
                          "See README file for more information.\n")

PRECONDITIONS = [
    ("pytesseract does the work", "import pytesseract"),
    ("the input is a Pillow image", "from PIL import Image, ImageGrab"),
    ("extract_text_from_image takes one image", "def extract_text_from_image(img):"),
    ("ONE call: the whole image is handed to pytesseract",
     "text = pytesseract.image_to_string(img)"),
    ("its text is returned unchanged", "return text"),
    ("any error is printed ...", "print(e)"),
    ("... and None is returned", "return None"),
    ("loading main.py does not open the window", 'if __name__ == "__main__":'),
]


class ExtractTextTest(unittest.TestCase):
    def check(self, name, given, expected, actual):
        """Record expected vs actual for the evidence file, then assert."""
        REPORT.append({"check": name, "input": given, "expected": expected, "actual": actual,
                       "result": "PASS" if expected == actual else "FAIL"})
        self.assertEqual(expected, actual,
                         "%s: expected %r, actual %r" % (name, expected, actual))

    def run_case(self, case):
        image = text_image(case["text"], case["width"], case["height"])
        before = (image.tobytes(), image.size, image.mode)
        self.temp_before = temp_files()
        with fake_engine() as runs, \
                mock.patch.object(pytesseract, "image_to_string",
                                  wraps=pytesseract.image_to_string) as calls:
            text = main.extract_text_from_image(image)
        return text, runs, calls, image, before


class PreconditionTests(ExtractTextTest):
    def test_each_precondition_is_set_up_by_a_source_line(self):
        with open(SCRIPT) as f:
            lines = [line.split("  #")[0].strip() for line in f.read().splitlines()]
        for description, code in PRECONDITIONS:
            found = [n for n, line in enumerate(lines, start=1) if line == code]
            SOURCE_LINES[description] = ("main.py", found, code)
            self.check("precondition: " + description, code, 1, len(found))


class FixtureTests(ExtractTextTest):
    """The smallest and the ordinary input, against values written out by hand."""

    def run_fixture(self, name, case):
        given = "%d x %d image holding %r" % (case["width"], case["height"], case["text"])
        text, runs, calls, image, before = self.run_case(case)
        self.check(name + ": text returned", given, case["expected"], text)
        self.check(name + ": calls to image_to_string, with this same image", given,
                   (1, True), (calls.call_count, calls.call_args[0][0] is image))
        self.check(name + ": engine runs, and pixels the engine read", given,
                   (1, case["pixels"]), (len(runs), sum(r["pixels"] for r in runs)))
        self.check(name + ": pixels, size and mode of the caller's image unchanged", given,
                   before, (image.tobytes(), image.size, image.mode))
        self.check(name + ": side effect: image.format set by pytesseract", given,
                   "PNG", image.format)
        self.check(name + ": temporary files left behind", given, [],
                   sorted(temp_files() - self.temp_before))

    def test_smallest_input(self):
        self.run_fixture("smallest", SMALLEST)

    def test_ordinary_input(self):
        self.run_fixture("ordinary", ORDINARY)


class ScalingTests(ExtractTextTest):
    """The representative regression for the complexity comment: for every size, one
    call hands exactly n pixels to exactly one engine run, and nothing else grows."""

    def test_work_handed_on_for_three_sizes(self):
        for width, height, n in SIZES:
            case = {"text": "size %d" % n, "width": width, "height": height}
            given = "%d x %d image (n = %d)" % (width, height, n)
            text, runs, calls, image, before = self.run_case(case)
            self.check("n = %d: text, image_to_string calls, engine runs, pixels read" % n,
                       given, ("size %d\n" % n, 1, 1, n),
                       (text, calls.call_count, len(runs), runs[0]["pixels"] if runs else 0))


class FailureTests(ExtractTextTest):
    def test_missing_engine_prints_the_error_and_returns_none(self):
        image = text_image(ORDINARY["text"], ORDINARY["width"], ORDINARY["height"])
        printed = io.StringIO()
        temp_before = temp_files()
        with mock.patch.object(pytesseract.pytesseract.subprocess, "Popen",
                               side_effect=OSError(ENOENT, "No such file")), \
                redirect_stdout(printed):
            text = main.extract_text_from_image(image)
        self.check("no tesseract program: return value and printed message",
                   "ordinary image, engine missing", (None, MISSING_ENGINE_MESSAGE),
                   (text, printed.getvalue()))
        self.check("no tesseract program: temporary files left behind",
                   "ordinary image, engine missing", [], sorted(temp_files() - temp_before))


if __name__ == "__main__":
    unittest.main(verbosity=2)
