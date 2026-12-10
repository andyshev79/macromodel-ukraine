"""Rewrite old English sheet titles to the Russian ones in code and docs.

    python scripts/rename_sheets.py [paths...]   # default: whole repo

Python: replaces OLD as a whole word inside string literals and comments only
(cell refs "OLD!A1", sheet labels, SHEET constants); python identifiers such as
anchors.ANCHORS or ukrstat.CHECKS stay. KEEP lines are left alone.
Markdown: replaces OLD as a whole word (not file names like README.md).
Idempotent. Skips legacy build_frame.py (one-off frame builder of 2026-10-21).
"""
import io
import re
import tokenize
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from macromodel.sheet_names import OLD_TO_NEW  # noqa: E402

SKIP = {"build_frame.py", "rename_sheets.py", "sheet_names.py", "fetch_history.py", "test_sheet_names.py",
        }
# lines where a sheet-like word means something else (CPI nowcast model label)
KEEP = ('"NOWCAST", "BENCH"', '"NOWCAST": "nowcast"')
# files where a word is a data label, not a sheet (CPI nowcast model "NOWCAST")
NO_WORD = {"cpi_monthly.py": {"NOWCAST"}, "test_cpi_monthly.py": {"NOWCAST"}, "cpi_m_payload.py": {"NOWCAST"}}

OLD = sorted(OLD_TO_NEW, key=len, reverse=True)
ALT = "|".join(OLD)
WORD = re.compile(rf"(?<![A-Za-z0-9_.])({ALT})(?![A-Za-z0-9_]|\.md|\.py|\.csv)")


def fix_py(text, name):
    """Rename only inside string literals and comments, never python identifiers."""
    lines = text.splitlines(keepends=True)
    offs = [0]
    for ln in lines:
        offs.append(offs[-1] + len(ln))
    kinds = {tokenize.STRING, tokenize.COMMENT, getattr(tokenize, "FSTRING_MIDDLE", -1)}
    spans = []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type in kinds and not any(k in tok.line for k in KEEP):
            spans.append((offs[tok.start[0] - 1] + tok.start[1], offs[tok.end[0] - 1] + tok.end[1]))
    for a, b in reversed(spans):
        keep = NO_WORD.get(name, set())
        text = text[:a] + WORD.sub(lambda m: m.group(0) if m.group(1) in keep else OLD_TO_NEW[m.group(1)],
                                   text[a:b]) + text[b:]
    return text


def fix_md(text):
    return WORD.sub(lambda m: OLD_TO_NEW[m.group(1)], text)


def main(paths):
    files = []
    for p in paths or [ROOT]:
        p = Path(p)
        files += [p] if p.is_file() else [f for f in p.rglob("*") if f.suffix in (".py", ".md") and ".git" not in f.parts]
    changed = 0
    for f in files:
        if f.name in SKIP:
            continue
        old = f.read_text(encoding="utf-8")
        new = fix_py(old, f.name) if f.suffix == ".py" else fix_md(old)
        if new != old:
            f.write_text(new, encoding="utf-8")
            changed += 1
            print("rewrote", f.relative_to(ROOT) if f.is_relative_to(ROOT) else f)
    print(changed, "files changed")


if __name__ == "__main__":
    main(sys.argv[1:])
