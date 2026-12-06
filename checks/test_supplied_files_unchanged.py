"""The classroom cases, their tests and the two tools must stay exactly as supplied.

Some supplied tests fail on purpose. This check fails if anyone edits a
supplied file, for example to make a failing test pass.
"""

import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

# SHA-256 of each file in the starter archive (with line endings normalized).
SUPPLIED = {
    "tools.py": "688cc4da988e26f65ff4742a4f8d05232241e34eb4d884e1a7683b5aa1683f46",
    "case_requirements.json": "c93da906368a390780bcf94b4b0e5754b83f754d5e88e51507715287c2017d80",
    "pyproject.toml": "e8c4628ed8f1f109ed9455dff39a67374c0711c7e24e6a5114517abe41fb61db",
    "sample_code/calculator.py": "2ec6fe07f43d355dc5d715abe988159df1d7c6d43f9a7a1f1beec85e9b372db2",
    "sample_code/average.py": "87eb2c4f1f1ce825da0df9c7b9d45c831ed2d9e3f648cef6210bfb6af0388c33",
    "sample_code/task_counter.py": "68a614fe68b25b6d8d3507dc77656f13425c7f40b848024b5db97515aa3d7ca7",
    "tests/test_calculator.py": "4b73c91156ef6a73781d3743011f2737e1612840a847af42bfa56aa017079d54",
    "tests/test_average.py": "487daefd173a28043c757bf951abaa318d5db96ea7cda9c73601d398ca3096f8",
    "tests/test_task_counter.py": "ebd99b864247da72a1cc1794d353fa1c992f434c1eef5076ddb2374cb64c935d",
}


@pytest.mark.parametrize("name", SUPPLIED)
def test_supplied_file_is_unchanged(name):
    content = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")

    assert hashlib.sha256(content).hexdigest() == SUPPLIED[name]


def test_no_extra_files_were_added_to_the_supplied_folders():
    found = {
        path.relative_to(ROOT).as_posix()
        for folder in ("sample_code", "tests")
        for path in (ROOT / folder).rglob("*.py")
    }

    assert found == {name for name in SUPPLIED if "/" in name}
