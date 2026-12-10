"""Layout of the FINANCING sheet: external financing 2026Q4-2028Q4 by source, status and scenario (since 2026-12-10).

SCENARIOS rows FIN_Q.. (budget, B6) and DEF_FIN_ROWS (defence through the balance of payments) are sums of this sheet.
Quarter columns C:L are 2026Q3..2028Q4, the same as SCENARIOS C:L, so a column letter means the same quarter on both sheets.
"""
QUARTERS = [f"{y}Q{q}" for y in (2026, 2027, 2028) for q in (1, 2, 3, 4)][2:]
QCOLS = "CDEFGHIJKL"
Y2027, Y2028 = "M", "N"  # annual sums
DEP = "O"                 # what the source depends on

HEAD = 5                  # column header row
SCEN = ("База", "Пессимистичный", "Оптимистичный")
STATUSES = ("подписано", "вероятно", "обещано", "нет договорённости")

# budget sources (go to B6 through SCENARIOS rows 83-85), then defence sources (SCENARIOS rows 140-142)
BUDGET = ["Q4_2026", "EU_USL_B", "UF", "IMF", "WB", "ERA", "BILAT", "EU_NEW"]
DEFENCE = ["EU_USL_D", "DEF_OTHER"]

BLOCK = 21                # rows per scenario block
FIRST = 7                 # first block title row


def block(s: int) -> dict:
    """Row numbers of scenario block s (0 = База, 1 = Пессимистичный, 2 = Оптимистичный)."""
    t = FIRST + s * BLOCK
    r = {"TITLE": t}
    for i, k in enumerate(BUDGET):
        r[k] = t + 1 + i
    r["BUDGET_SUM"] = t + 1 + len(BUDGET)                  # -> SCENARIOS FIN_Q + s
    r["DEF_TITLE"] = r["BUDGET_SUM"] + 1
    for i, k in enumerate(DEFENCE):
        r[k] = r["DEF_TITLE"] + 1 + i
    r["DEF_SUM"] = r["DEF_TITLE"] + 1 + len(DEFENCE)        # -> SCENARIOS DEF_FIN_ROWS[s]
    r["STAT"] = {st: r["DEF_SUM"] + 1 + i for i, st in enumerate(STATUSES)}
    r["NEED"] = r["DEF_SUM"] + 1 + len(STATUSES)            # Minfin budget need 2027 vs budget sources
    r["GAP"] = r["NEED"] + 1
    return r


BLOCKS = [block(s) for s in range(3)]
assert BLOCKS[0]["GAP"] < BLOCKS[1]["TITLE"]
LAST = BLOCKS[2]["GAP"]
