# R35-T010 evidence: mutation-resistant tests for get_file_access_time

- Run: baseline, before recently_accessed_files.py was edited
- Command: `python3 work/R35-T010/check.py --baseline`
- Date (UTC): 2026-12-13 12:47:38
- Tests on the real source: 8 run, 8 passed, 0 failures, 0 errors
- Mutants killed: 6 of 6; main mutant failed the named assertion: yes
- Real source contains no mutant: yes -> **PASS**

## Tool versions

| tool | version |
|---|---|
| python | 3.13.18 |
| platform | Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39 |
| third-party packages | none needed |

## Preconditions and the source lines that set each one up

| precondition | source line | code |
|---|---|---|
| only the standard library is used | recently_accessed_files.py:L1 | `import os` |
| get_file_access_time takes one path | recently_accessed_files.py:L4 | `def get_file_access_time(file_path):` |
| THE PROTECTED LINE: the ACCESS time (st_atime) is returned | recently_accessed_files.py:L5 | `return os.path.getatime(file_path)` |
| the result list starts empty (anchor) | recently_accessed_files.py:L9 | `recently_accessed_files = []` |
| each file's access time is read once for the threshold | recently_accessed_files.py:L13 | `file_access_time = get_file_access_time(file_path)` |
| files accessed AT or after the threshold are kept (>=) | recently_accessed_files.py:L15 | `if time_threshold is None or file_access_time >= time_threshold:` |
| the list is sorted by access time, newest first | recently_accessed_files.py:L18 | `return sorted(recently_accessed_files, key=lambda file_path: get_file_access_time(file_path), reverse=True)` |
| loading the file does not ask for a folder | recently_accessed_files.py:L33 | `if __name__ == "__main__":` |

## Inputs (fixtures), written by hand before the source was edited

- **smallest file** `a` (0 bytes): access time 1000000000000000000 ns, modification time 900000000000000000 ns -> expected `1000000000.0` (float)
- **ordinary file** `report.txt` (6 bytes): access time 1765000000500000000 ns, modification time 1764000000250000000 ns -> expected `1765000000.5` (float)
- **smallest folder**: empty -> expected `[]`
- **ordinary folder** (access s, modification s): `notes.txt` (1765000300, 1765000100), `sub/photo.png` (1765000200, 1765000300), `todo.md` (1765000100, 1765000200) -> expected `['notes.txt', 'sub/photo.png', 'todo.md']`; with time_threshold 1765000200 -> `['notes.txt', 'sub/photo.png']`

## The main mutant

get_file_access_time returns the MODIFICATION time (getatime -> getmtime), in a throw-away copy only: L5 `return os.path.getatime(file_path)` -> `return os.path.getmtime(file_path)`

It fails the named assertion **smallest file: returns its access time, as a float**: expected `[1000000000.0, 'float']`, actual `[900000000.0, 'float']`. The reason is semantic: the mutant returns the file's modification time (900,000,000 s), not its access time (1,000,000,000 s).

A weak test (a new file whose times are not set; is the result a float within 5 seconds of now?) does not catch it: original `1797166058.471242` -> passes, mutant `1797166058.4718096` -> passes. A new file's access and modification times are (almost) the same, so only a file whose two times differ can tell them apart.

## All mutants (each one alone, in a throw-away copy)

Killed = at least one behaviour check failed. Every mutant also fails its precondition check (the source line changed); those are not counted.

| mutant | mistake | line | changed to | result | behaviour checks that failed |
|---|---|---|---|---|---|
| M1 | get_file_access_time returns the MODIFICATION time (getatime -> getmtime) | L5 | `return os.path.getmtime(file_path)` | KILLED (FAILED (failures=6)) | two fresh files with the same times: the same result<br>ordinary file: returns its access time, fraction included<br>smallest file: returns its access time, as a float<br>ordinary folder: every file, newest ACCESS first<br>ordinary folder, threshold 1765000200: accessed at or after it |
| M2 | get_file_access_time returns the change/creation time (getatime -> getctime) | L5 | `return os.path.getctime(file_path)` | KILLED (FAILED (failures=6)) | two fresh files with the same times: the same result<br>ordinary file: returns its access time, fraction included<br>smallest file: returns its access time, as a float<br>ordinary folder: every file, newest ACCESS first<br>ordinary folder, threshold 1765000200: accessed at or after it |
| M3 | get_file_access_time drops the fraction of a second (int(...)) | L5 | `return int(os.path.getatime(file_path))` | KILLED (FAILED (failures=4)) | two fresh files with the same times: the same result<br>ordinary file: returns its access time, fraction included<br>smallest file: returns its access time, as a float |
| M4 | threshold boundary: >= becomes > | L15 | `file_access_time > time_threshold` | KILLED (FAILED (failures=2)) | ordinary folder, threshold 1765000200: accessed at or after it |
| M5 | order: newest first becomes oldest first (reverse=True -> False) | L18 | `reverse=False)` | KILLED (FAILED (failures=3)) | ordinary folder: every file, newest ACCESS first<br>ordinary folder, threshold 1765000200: accessed at or after it |
| M6 | the sort uses the modification time instead of get_file_access_time | L18 | `key=lambda file_path: os.path.getmtime(file_path)` | KILLED (FAILED (failures=3)) | ordinary folder: every file, newest ACCESS first<br>ordinary folder, threshold 1765000200: accessed at or after it |

## Expected vs actual (real source)

| check | input | expected | actual | result |
|---|---|---|---|---|
| two fresh files with the same times: the same result | `copy1.txt and copy2.txt, ordinary times` | `[1765000000.5, 1765000000.5]` | `[1765000000.5, 1765000000.5]` | PASS |
| a file that does not exist | `missing.txt` | `FileNotFoundError` | `FileNotFoundError` | PASS |
| ordinary file: returns its access time, fraction included | `ordinary file 'report.txt': atime 1765000000500000000 ns, mtime 1764000000250000000 ns` | `(1765000000.5, 'float')` | `(1765000000.5, 'float')` | PASS |
| ordinary file: size and times unchanged by the calls | `ordinary file 'report.txt': atime 1765000000500000000 ns, mtime 1764000000250000000 ns` | `(6, 1765000000500000000, 1764000000250000000)` | `(6, 1765000000500000000, 1764000000250000000)` | PASS |
| smallest file: returns its access time, as a float | `smallest file 'a': atime 1000000000000000000 ns, mtime 900000000000000000 ns` | `(1000000000.0, 'float')` | `(1000000000.0, 'float')` | PASS |
| smallest file: a second call gives the same value | `smallest file 'a': atime 1000000000000000000 ns, mtime 900000000000000000 ns` | `1000000000.0` | `1000000000.0` | PASS |
| smallest file: size and times unchanged by the calls | `smallest file 'a': atime 1000000000000000000 ns, mtime 900000000000000000 ns` | `(0, 1000000000000000000, 900000000000000000)` | `(0, 1000000000000000000, 900000000000000000)` | PASS |
| precondition: only the standard library is used | `import os` | `1` | `1` | PASS |
| precondition: get_file_access_time takes one path | `def get_file_access_time(file_path):` | `1` | `1` | PASS |
| precondition: THE PROTECTED LINE: the ACCESS time (st_atime) is returned | `return os.path.getatime(file_path)` | `1` | `1` | PASS |
| precondition: the result list starts empty (anchor) | `recently_accessed_files = []` | `1` | `1` | PASS |
| precondition: each file's access time is read once for the threshold | `file_access_time = get_file_access_time(file_path)` | `1` | `1` | PASS |
| precondition: files accessed AT or after the threshold are kept (>=) | `if time_threshold is None or file_access_time >= time_threshold:` | `1` | `1` | PASS |
| precondition: the list is sorted by access time, newest first | `return sorted(recently_accessed_files, key=lambda file_path: get_file_access_time(file_path), reverse=True)` | `1` | `1` | PASS |
| precondition: loading the file does not ask for a folder | `if __name__ == "__main__":` | `1` | `1` | PASS |
| ordinary folder: every file, newest ACCESS first | `ordinary folder` | `['notes.txt', 'sub/photo.png', 'todo.md']` | `['notes.txt', 'sub/photo.png', 'todo.md']` | PASS |
| ordinary folder: no file's size or times changed | `ordinary folder` | `{'notes.txt': (9, 1765000300000000000, 1765000100000000000), 'sub/photo.png': (13, 1765000200000000000, 1765000300000000000), 'todo.md': (7, 1765000100000000000, 1765000200000000000)}` | `{'notes.txt': (9, 1765000300000000000, 1765000100000000000), 'sub/photo.png': (13, 1765000200000000000, 1765000300000000000), 'todo.md': (7, 1765000100000000000, 1765000200000000000)}` | PASS |
| ordinary folder, threshold 1765000200: accessed at or after it | `ordinary folder` | `['notes.txt', 'sub/photo.png']` | `['notes.txt', 'sub/photo.png']` | PASS |
| empty folder: an empty list | `empty folder` | `([], 'list')` | `([], 'list')` | PASS |

## unittest output (real source)

```
test_fresh_equivalent_files_give_equal_results (RecentlyAccessedFilesTest.GetFileAccessTimeTests.test_fresh_equivalent_files_give_equal_results) ... ok
test_missing_file_raises (RecentlyAccessedFilesTest.GetFileAccessTimeTests.test_missing_file_raises) ... ok
test_ordinary_input (RecentlyAccessedFilesTest.GetFileAccessTimeTests.test_ordinary_input) ... ok
test_smallest_input (RecentlyAccessedFilesTest.GetFileAccessTimeTests.test_smallest_input) ... ok
test_each_precondition_is_set_up_by_a_source_line (RecentlyAccessedFilesTest.PreconditionTests.test_each_precondition_is_set_up_by_a_source_line) ... ok
test_ordinary_folder_newest_access_first (RecentlyAccessedFilesTest.RecentlyAccessedFilesTests.test_ordinary_folder_newest_access_first) ... ok
test_ordinary_folder_with_threshold (RecentlyAccessedFilesTest.RecentlyAccessedFilesTests.test_ordinary_folder_with_threshold) ... ok
test_smallest_input_empty_folder (RecentlyAccessedFilesTest.RecentlyAccessedFilesTests.test_smallest_input_empty_folder) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.003s

OK
```
