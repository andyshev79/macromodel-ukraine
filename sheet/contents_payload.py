"""Contents sheet «Оглавление» (10.12.2026): a diagram of the model where every box links to its sheet,
and below it a table of all sheets in tab order. Built from macromodel/sheet_names.py, so after adding
or renaming a sheet: update sheet_names.py (SHEETS, GROUPS, DESC, DIAGRAM) and run

    python -m sheet.contents_payload [dd.mm.yyyy] > contents.json

It prints {"values": rows for Оглавление!A1, "requests": [...]}: send requests (spreadsheets.batchUpdate)
first, then values (USER_ENTERED). Each diagram row is styled at once in the colour of its main group,
boxes of other groups are restyled on top; gap columns are reset to white at the end.

Layout: column A margin, boxes in columns B, D, F, H (one wide column each), gaps C, E, G.
Links use #gid=<sheetId>, so they survive renames. Sheet locale ru_RU: formula arguments use ";".
"""
import json
import sys
from datetime import date

from macromodel.sheet_names import ARROWS, CONTENTS_ID, DESC, DIAGRAM, GROUPS, HIDDEN, NAME, group_of

SID = CONTENTS_ID
NCOL = 8
SLOT_COL = [1, 3, 5, 7]
GREY = {"red": 0.45, "green": 0.45, "blue": 0.45}


def rgb(c, k=1.0):
    return {"red": round(c[0] * k, 3), "green": round(c[1] * k, 3), "blue": round(c[2] * k, 3)}


def tint(c, k):
    return rgb([x + (1 - x) * k for x in c])


def rng(r0, r1, c0, c1):
    return {"sheetId": SID, "startRowIndex": r0, "endRowIndex": r1, "startColumnIndex": c0, "endColumnIndex": c1}


def link(sid):
    return f'=HYPERLINK("#gid={sid}";"{NAME[sid].replace("_", " ")}")'


def fmt(req, r0, r1, c0, c1, bold=False, size=None, color=None, bg=None, align=None, italic=False, wrap="WRAP"):
    tf = {k: v for k, v in (("bold", bold), ("italic", italic), ("fontSize", size), ("foregroundColor", color)) if v}
    f = {"verticalAlignment": "MIDDLE", "wrapStrategy": wrap}
    if tf:
        f["textFormat"] = tf
    if align:
        f["horizontalAlignment"] = align
    if bg:
        f["backgroundColor"] = bg
    req.append({"repeatCell": {"range": rng(r0, r1, c0, c1), "cell": {"userEnteredFormat": f}, "fields": "userEnteredFormat"}})


def size(req, dim, i0, i1, px):
    req.append({"updateDimensionProperties": {"range": {"sheetId": SID, "dimension": dim, "startIndex": i0, "endIndex": i1},
                                              "properties": {"pixelSize": px}, "fields": "pixelSize"}})


def box_style(req, r, c0, c1, col):
    fmt(req, r, r + 1, c0, c1, bold=True, size=11, color=rgb(col, 0.75), bg=tint(col, 0.82), align="CENTER")
    fmt(req, r + 1, r + 2, c0, c1, size=9, bg=tint(col, 0.93), align="CENTER")
    b = {"style": "SOLID_MEDIUM", "color": rgb(col)}
    req.append({"updateBorders": {"range": rng(r, r + 2, c0, c1), "top": b, "bottom": b, "left": b, "right": b, "innerVertical": b}})


def build(today=None):
    """Returns (values, requests): values = rows for Оглавление!A1 (USER_ENTERED), requests = batchUpdate (send first)."""
    today = today or date.today().strftime("%d.%m.%Y")
    g = [[""] * NCOL for _ in range(100)]
    req = [{"unmergeCells": {"range": rng(0, 150, 0, 26)}},
           {"updateCells": {"range": rng(0, 150, 0, 26), "fields": "userEnteredValue,userEnteredFormat"}},
           {"updateSheetProperties": {"properties": {"sheetId": SID, "gridProperties": {"hideGridlines": True}},
                                      "fields": "gridProperties.hideGridlines"}}]
    size(req, "COLUMNS", 0, 1, 16)
    for c in SLOT_COL:
        size(req, "COLUMNS", c, c + 1, 260)
        if c > 1:
            size(req, "COLUMNS", c - 1, c, 20)
    size(req, "ROWS", 0, 150, 21)

    g[0][1] = "Макромодель Украины: структура листов"
    g[1][1] = f"Нажмите на название блока, чтобы перейти на лист. Цвет блока = цвет закладки. Обновлено {today}."
    fmt(req, 0, 1, 1, 2, bold=True, size=16, wrap="OVERFLOW_CELL")
    fmt(req, 1, 2, 1, 2, size=9, italic=True, color=GREY, wrap="OVERFLOW_CELL")
    size(req, "ROWS", 0, 1, 34)
    r = 3
    labels, arrows = [], []
    for k, (label, rows) in enumerate(DIAGRAM):
        g[r][1] = label
        labels.append(r)
        r += 1
        for row in rows:
            cols = [group_of(sid)[1] for sid in row]
            main = max(set(cols), key=cols.count)
            box_style(req, r, 1, SLOT_COL[len(row) - 1] + 1, main)
            for slot, sid in enumerate(row):
                g[r][SLOT_COL[slot]] = link(sid)
                g[r + 1][SLOT_COL[slot]] = DESC[sid]
                if cols[slot] != main:
                    box_style(req, r, SLOT_COL[slot], SLOT_COL[slot] + 1, cols[slot])
            size(req, "ROWS", r, r + 1, 30)
            size(req, "ROWS", r + 1, r + 2, 40)
            size(req, "ROWS", r + 2, r + 3, 8)
            r += 3
        if k < len(ARROWS) and ARROWS[k]:
            g[r][1] = ARROWS[k]
            arrows.append(r)
            req.append({"mergeCells": {"range": rng(r, r + 1, 1, NCOL), "mergeType": "MERGE_ALL"}})
            fmt(req, r, r + 1, 1, NCOL, color=GREY, align="CENTER")
            r += 1
        r += 1
    # gaps between boxes stay white and without horizontal lines
    for c in SLOT_COL[1:]:
        fmt(req, 3, r, c - 1, c)
        req.append({"updateBorders": {"range": rng(3, r, c - 1, c), "top": {"style": "NONE"}, "bottom": {"style": "NONE"},
                                      "innerHorizontal": {"style": "NONE"}}})
    for lr in labels:
        fmt(req, lr, lr + 1, 1, 2, bold=True, size=11, wrap="OVERFLOW_CELL")
        size(req, "ROWS", lr, lr + 1, 26)

    r += 1
    g[r][1] = "Все листы по порядку закладок"
    fmt(req, r, r + 1, 1, 2, bold=True, size=12, wrap="OVERFLOW_CELL")
    size(req, "ROWS", r, r + 1, 28)
    r += 1
    g[r][1], g[r][3], g[r][5] = "Группа", "Лист", "Что внутри"
    fmt(req, r, r + 1, 1, NCOL, bold=True, bg={"red": 0.93, "green": 0.93, "blue": 0.93}, wrap="OVERFLOW_CELL")
    t0 = r
    r += 1
    fmt(req, r, r + 29, 1, 2, size=9, wrap="OVERFLOW_CELL")
    fmt(req, r, r + 29, 3, 4, bold=True, wrap="OVERFLOW_CELL")
    fmt(req, r, r + 29, 5, 6, size=9, wrap="OVERFLOW_CELL")
    for gname, col, ids in GROUPS:
        fmt(req, r, r + len(ids), 1, 2, size=9, color=rgb(col, 0.75), bg=tint(col, 0.9), wrap="OVERFLOW_CELL")
        for sid in ids:
            g[r][1] = gname
            g[r][3] = NAME[sid].replace("_", " ") + " (скрытый)" if sid in HIDDEN else link(sid)
            g[r][5] = DESC[sid]
            r += 1
    thin = {"style": "SOLID", "color": {"red": 0.8, "green": 0.8, "blue": 0.8}}
    req.append({"updateBorders": {"range": rng(t0, r, 1, NCOL), "top": thin, "bottom": thin, "innerHorizontal": thin}})
    return g[:r], req


if __name__ == "__main__":
    vals, reqs = build(*sys.argv[1:])
    json.dump({"values": vals, "requests": reqs}, sys.stdout, ensure_ascii=False, separators=(",", ":"))
