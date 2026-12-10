"""Sheet names (renamed to Russian 10.12.2026): no old English sheet refs left in code, contents covers every sheet."""
import re
from pathlib import Path

from macromodel.sheet_names import CONTENTS_ID, DESC, DIAGRAM, GROUPS, NAME, OLD_TO_NEW, SHEETS, tab_order
from sheet.contents_payload import build

ROOT = Path(__file__).resolve().parents[1]
SKIP = {"build_frame.py", "rename_sheets.py", "sheet_names.py", "fetch_history.py", "test_sheet_names.py"}


def test_no_old_sheet_refs_in_code():
    alt = "|".join(sorted(OLD_TO_NEW, key=len, reverse=True))
    ref = re.compile(rf"(?<![A-Za-z0-9_])({alt})!")
    bad = [f"{f.relative_to(ROOT)}:{i}" for f in ROOT.rglob("*.py") if f.name not in SKIP and ".git" not in f.parts
           for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1) if ref.search(line)]
    assert not bad, bad


def test_every_sheet_in_order_groups_and_contents():
    ids = set(SHEETS) | {CONTENTS_ID}
    assert sorted(tab_order()) == sorted(ids)
    assert set(DESC) == ids and set(NAME) == ids
    assert len({n for n in NAME.values()}) == len(NAME)
    on_diagram = {s for _, rows in DIAGRAM for row in rows for s in row}
    assert ids - on_diagram == {CONTENTS_ID, 23}  # contents itself and the hidden snapshot sheet
    assert all(len(row) <= 4 for _, rows in DIAGRAM for row in rows)
    vals, req = build("10.12.2026")
    text = "\n".join(c for row in vals for c in row)
    for sid in ids - {23}:
        assert f"#gid={sid}\"" in text, sid
    assert len(GROUPS) == 6
