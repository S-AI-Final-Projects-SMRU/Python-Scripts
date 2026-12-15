"""R35-T009 timing experiment for extract_text_from_image (run by check.py).

Input size: n = width x height (pixels).

One call to extract_text_from_image is timed as a whole, and split into three parts by
timing two pytesseract functions from the outside (pytesseract itself is not changed):
  - engine: pytesseract.run_tesseract  = start the tesseract process, OCR, process exit
  - read:   pytesseract._read_output   = read the text file tesseract wrote
  - python side = whole call - engine - read
                = writing the temporary PNG, temp-file handling, clean-up, the wrapper
The tesseract process start-up is measured on its own, as the engine time for the
smallest real input (one word). The first call of each part is a warm-up (imports,
caches, files loaded from disk) and is reported separately, not counted.

Each size is run 5 times. Every repetition gets a fresh image made from a fixed seed
(2026 + repetition). The text returned is checked AFTER the timed interval. Timings are
only reported (median and range); no pass/fail decision depends on them.

Part A uses the stand-in engine (FakeTesseract, no process start-up), so it measures
the Python side alone; it always runs, and its text must match exactly. Part B uses the
real tesseract program and runs only if it is installed. Its text is right when it has
the same lines in the same order, ignoring empty lines: Tesseract sometimes puts an empty
line between blocks of text it sees as separate paragraphs (seen once in testing, for
32 lines). The number of exact matches is reported too.
"""
import random
import shutil
import statistics
import time
from unittest import mock

from PIL import Image, ImageDraw, ImageFont
import pytesseract

PT = pytesseract.pytesseract
SEED = 2026
REPETITIONS = 5
FAKE_SIZES = [(200, 100), (400, 200), (800, 400)]  # n = 20,000 / 80,000 / 320,000
REAL_LINES = [2, 8, 32]                              # lines of text, see real_image()
REAL_WIDTH, LINE_HEIGHT, MARGIN = 900, 44, 20
WORDS = ("apple river green stone light paper water house table cloud music happy "
         "bread chair plant north south money smile horse").split()


def timed_call(main, image):
    """Run main.extract_text_from_image(image) once; return (text, total, engine, read)
    in nanoseconds. The patches are put in place before the clock starts."""
    spent = {"engine": 0, "read": 0}
    real_run, real_read = PT.run_tesseract, PT._read_output

    def run_tesseract(*args, **kwargs):
        start = time.perf_counter_ns()
        try:
            return real_run(*args, **kwargs)
        finally:
            spent["engine"] += time.perf_counter_ns() - start

    def read_output(*args, **kwargs):
        start = time.perf_counter_ns()
        try:
            return real_read(*args, **kwargs)
        finally:
            spent["read"] += time.perf_counter_ns() - start

    with mock.patch.object(PT, "run_tesseract", run_tesseract), \
            mock.patch.object(PT, "_read_output", read_output):
        start = time.perf_counter_ns()
        text = main.extract_text_from_image(image)
        total = time.perf_counter_ns() - start
    return text, total, spent["engine"], spent["read"]


def summary(values_ns):
    ms = [v / 1e6 for v in values_ns]
    return {"median": statistics.median(ms), "min": min(ms), "max": max(ms)}


def same_lines(text, expected):
    """Real OCR: the same non-empty lines, in the same order."""
    if text is None:
        return False
    return [line for line in text.splitlines() if line.strip()] == \
        [line for line in expected.splitlines() if line.strip()]


def measure(main, cases, right=lambda text, expected: text == expected):
    """cases: [(label, n, [(image, expected text) for each repetition])]."""
    rows = []
    for label, n, reps in cases:
        totals, engines, reads, pythons, correct, exact = [], [], [], [], [], []
        for image, expected in reps:
            text, total, engine, read = timed_call(main, image)
            correct.append(right(text, expected))  # checked outside the timed interval
            exact.append(text == expected)
            totals.append(total)
            engines.append(engine)
            reads.append(read)
            pythons.append(total - engine - read)
        rows.append({"input": label, "n": n, "repetitions": len(reps),
                     "correct": sum(correct), "exact": sum(exact),
                     "total": summary(totals),
                     "engine": summary(engines), "read": summary(reads),
                     "python side": summary(pythons)})
    return rows


def noise_image(width, height, seed, text):
    """Fresh image for part A: seeded random grey pixels, `text` in the first row."""
    rng = random.Random(seed)
    image = Image.frombytes("L", (width, height), rng.randbytes(width * height))
    for x, value in enumerate(list(text.encode("latin-1")) + [0]):
        image.putpixel((x, 0), value)
    return image


def part_a(test_module):
    main = test_module.main
    with test_module.fake_engine():
        warm = timed_call(main, noise_image(50, 20, SEED, "warm up"))
        cases = []
        for width, height in FAKE_SIZES:
            n = width * height
            reps = []
            for r in range(REPETITIONS):
                text = "seed %d n %d" % (SEED + r, n)
                reps.append((noise_image(width, height, SEED + r, text), text + "\n"))
            cases.append(("%d x %d" % (width, height), n, reps))
        rows = measure(main, cases)
    return {"warm-up ms": warm[1] / 1e6, "rows": rows}


def real_lines(count, seed):
    rng = random.Random(seed)
    return [" ".join(rng.choice(WORDS) for _ in range(6)) for _ in range(count)]


def real_image(lines, width=REAL_WIDTH):
    """Fresh image for part B: black text on white, one line every LINE_HEIGHT pixels."""
    font = ImageFont.load_default(size=28)
    image = Image.new("L", (width, MARGIN + LINE_HEIGHT * len(lines)), 255)
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        draw.text((MARGIN, 10 + LINE_HEIGHT * i), line, fill=0, font=font)
    return image


def tesseract_version():
    try:
        return str(pytesseract.get_tesseract_version())
    except Exception:  # noqa
        return None


def part_b(test_module):
    if shutil.which(PT.tesseract_cmd) is None:
        return None
    main = test_module.main
    warm = timed_call(main, real_image(["apple"], width=200))
    startup = [(real_image(["apple"], width=200), "apple\n") for _ in range(REPETITIONS)]
    cases = [("1 word, 200 x %d (start-up)" % (MARGIN + LINE_HEIGHT), 200 * (MARGIN + LINE_HEIGHT),
              startup)]
    for count in REAL_LINES:
        reps = []
        for r in range(REPETITIONS):
            lines = real_lines(count, SEED + r)
            reps.append((real_image(lines), "\n".join(lines) + "\n"))
        height = MARGIN + LINE_HEIGHT * count
        cases.append(("%d lines, %d x %d" % (count, REAL_WIDTH, height), REAL_WIDTH * height,
                      reps))
    return {"warm-up ms": warm[1] / 1e6, "rows": measure(main, cases, right=same_lines),
            "tesseract": tesseract_version()}
