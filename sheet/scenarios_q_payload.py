"""Optional quarterly detail in Сценарии and its links to B5, Ключевые_кв and the annual inputs.

Scenarios stay annual. A few inputs can be given by quarter:
- external financing tranches, per scenario (strike intensity on energy removed 2026-10-29);
- near-term quarters from fresh data and NBU estimates (GDP, CPI, FX, NBU rate), for all scenarios.
An empty quarter keeps the annual logic: the annual amount is split over the empty quarters
(financing) or the annual value is used (near-term rows).

Output: JSON {range: 2D list}, formulas in ru_RU syntax (";" separators).
Quarter columns C:L of Сценарии are 2026Q3..2028Q4, the same order as Ключевые_кв BB:BK.
"""
import json
import sys

import pandas as pd

from macromodel import scenario_layout as SL
from macromodel.blocks.real_sector import EXT

QUARTERS = [f"{y}Q{q}" for y in (2026, 2027, 2028) for q in (1, 2, 3, 4)][2:]
QCOLS = "CDEFGHIJKL"
HEAD = SL.Q_HEAD
F = SL.FIN_Q
R = {"FIN": (F, F + 1, F + 2), "FIN_ACT": SL.FIN_ACT,
     "GDP": SL.GDP_Q, "CPI": SL.CPI_Q, "FX": SL.FX_Q, "RATE": SL.RATE_Q}
YEAR_COLS = {2026: ("C", "D"), 2027: ("E", "H"), 2028: ("I", "L")}  # first and last quarter column per year
ANNUAL_COL = {2026: "L", 2027: "M", 2028: "N"}
blank = [""] * len(QCOLS)
choose = lambda c, rows: (f"=IFERROR(IF(CHOOSE(MATCH($C$3;$A$8:$A$10;0);{c}{rows[0]};{c}{rows[1]};{c}{rows[2]})=\"\";\"\";"
                          f"CHOOSE(MATCH($C$3;$A$8:$A$10;0);{c}{rows[0]};{c}{rows[1]};{c}{rows[2]}));\"\")")

rows = [
    ["Квартальная разбивка (необязательно)"],
    ["Пустая ячейка — модель считает как раньше: финансирование года делится поровну между пустыми кварталами, остальные строки берутся из годовых значений и уравнений. "
     "Если заполнены все кварталы года, финансирование года = их сумма."],
    ["Параметр", "Единицы"] + QUARTERS,
    ["Сценарные допущения по кварталам"],
    ["Внешнее финансирование бюджета — База", "млн USD"] + blank,
    ["Внешнее финансирование бюджета — Пессимистичный", "млн USD"] + blank,
    ["Внешнее финансирование бюджета — Оптимистичный", "млн USD"] + blank,
    ["Внешнее финансирование — активный сценарий", "млн USD"] + [choose(c, R["FIN"]) for c in QCOLS],
    [""],
    ["Ближайшие кварталы: свежие данные Госстата и оценки НБУ (для всех сценариев)"],
    # 2026Q3: Gosstat preliminary estimate of 10.12.2026 (real -0.8% y/y, -0.6% q/q sa); Б1_Производство closes on it through
    # market services (OT_MKT), so production, Ключевые_кв and Ключевые_год agree
    ["Рост реального ВВП", "% г/г; заполнено = оценка Госстата, Б1_Производство сходится к ней через рыночные услуги", -0.8] + blank[1:],
    # 2026Q4 was Andrey's estimate 12.3; since 12.11.2026 blank = the monthly nowcast (Б3_ИПЦ_мес) drives 2026Q4-2027Q1
    ["ИПЦ", "% г/г, конец квартала; пусто = nowcast Б3_ИПЦ_мес", 10, ""] + blank[2:],
    ["Курс UAH/USD, средний", "грн за 1 USD; 2026Q4 = среднее официального курса НБУ 01.10–21.12 45,18, на 21.12 45,22", 44.69, 45.2] + blank[2:],
    ["Учётная ставка НБУ", "%, конец квартала", 16, 16.5] + blank[2:],
    # nominal GDP of a quarter Gosstat has estimated (2026Q3: 2670.7 bn UAH, 10.12.2026); Ключевые_кв row 8, the deflator follows
    ["Номинальный ВВП", "млрд грн; заполнено = оценка Госстата, дефлятор квартала из неё", 2670.7] + blank[1:],
]
out = {f"Сценарии!A{SL.Q_FIN}:L{SL.Q_FIN + len(rows) - 1}": rows}

# annual financing: the sum of quarters when all forecast quarters of the year are given
fa = R["FIN_ACT"]
out["Б5_Внешний_сектор!E17:G17"] = [[
    f"=IF(COUNT(Сценарии!C{fa}:D{fa})=2;SUM(Ключевые_кв!AZ29:BA29)+SUM(Сценарии!C{fa}:D{fa});Сценарии!L{SL.Y['FIN']})",
    f"=IF(COUNT(Сценарии!E{fa}:H{fa})=4;SUM(Сценарии!E{fa}:H{fa});Сценарии!M{SL.Y['FIN']})",
    f"=IF(COUNT(Сценарии!I{fa}:L{fa})=4;SUM(Сценарии!I{fa}:L{fa});Сценарии!N{SL.Y['FIN']})"]]

ov = lambda col, r: f"INDEX(Сценарии!$C${r}:$L${r};MATCH({col}$4;Сценарии!$C${HEAD}:$L${HEAD};0))"
# quarterly financing received: given tranche, else the rest of the year over the empty quarters
# 2026Q3: fact from the NBU monthly balance of payments (government loans, portfolio, IMF, grants; BOP_m);
# the reserve change then closes on "other flows" (B5 section 5); 2026Q4 = rest of the year
bop = pd.read_csv(EXT / "bop_fin_m.csv", index_col="month")
fin_q3 = round(float(bop.loc["2026-07":"2026-09", "FIN_RECEIVED"].sum()))
out["Ключевые_кв!BB29:BC29"] = [[f"=IF({ov('BB', fa)}<>\"\";{ov('BB', fa)};{fin_q3})",
                             f"=IF({ov('BC', fa)}<>\"\";{ov('BC', fa)};Б5_Внешний_сектор!$E$32-SUM($AZ29:$BB29))"]]
# 2027-2028: budget tranche (given, else the rest of the year's budget financing, B5 row 17) + partners' defence money
# through the balance of payments (Сценарии rows DEF_FIN_*, off-budget: not in B6), since 2026-12-10
acol = ["BD", "BE", "BF", "BG", "BH", "BI", "BJ", "BK"]
row29 = []
for i, a in enumerate(acol):
    y = 2027 if i < 4 else 2028
    c0, c1 = YEAR_COLS[y]
    q = f"Сценарии!${c0}${fa}:${c1}${fa}"
    b5 = "F" if y == 2027 else "G"
    row29.append(f"=IF({ov(a, fa)}<>\"\";{ov(a, fa)};(Б5_Внешний_сектор!${b5}$17-SUM({q}))/(4-COUNT({q})))+Сценарии!{QCOLS[i + 2]}{SL.DEF_FIN_ACT}")
out["Ключевые_кв!BD29:BK29"] = [row29]

# partners' defence money through the balance of payments (EU Ukraine Support Loan defence part etc.), mln USD per quarter.
# Rows DEF_FIN_ROWS (and budget rows FIN_Q.. from 2026Q4) are sums of sheet Финансирование by source (financing_payload, since
# 2026-12-10); this payload writes labels and the active row only
D0, DR, DA = SL.DEF_FIN, SL.DEF_FIN_ROWS, SL.DEF_FIN_ACT
dch = lambda c: f"=IFERROR(CHOOSE(MATCH($C$3;$A$8:$A$10;0);{c}{DR[0]};{c}{DR[1]};{c}{DR[2]});0)"
out[f"Сценарии!A{D0}:L{D0}"] = [["Оборонное финансирование партнёров через платёжный баланс (вне бюджета; оборонная часть EU Ukraine Support Loan и др.)", ""] + QUARTERS]
out[f"Сценарии!A{DR[0]}:B{DR[2]}"] = [[f"Оборонные деньги через ПБ — {s}", "млн USD"] for s in ("База", "Пессимистичный", "Оптимистичный")]
out[f"Сценарии!A{DA}:L{DA + 1}"] = [
    ["Оборонные деньги через ПБ — активный", "млн USD", "", ""] + [dch(c) for c in QCOLS[2:]],
    ["Как считается (10.12.2026): строки 83–85 — только деньги для бюджета (идут в B6: гранты, внешние займы, долг). "
     "Здесь — оборонные деньги партнёров, которые проходят через платёжный баланс (закупки оружия и конвертация для украинских "
     "заводов), в бюджет и долг модели не идут (решение Андрея 04.11.2026: военная часть USL вне бюджета). Добавляются к "
     "бюджетным траншам в Ключевые_кв строка 29 → B5 раздел 5 (FINQ). Доля, проходящая через ПБ, ~75% (2026: факт ПБ против "
     "оценки НБУ 50 + 32 млрд). База 2027: €25 млрд ЕС × 1,12 × 0,75 = 21 млрд, решение ЕС в конце января. Песс: €15 млрд "
     "только со 2 полугодия. 2026 год здесь пустой: факт ПБ в строках 83–85 уже включает оборонные деньги. Разбор "
     "источников — справка «Внешнее финансирование 2027–2028». С 10.12.2026 строки 83–85 (с 2026Q4) и 140–142 — "
     "суммы листа Финансирование (источники, статусы, от чего зависят); суммы меняются там."] + [""] * 11]

# near-term overrides in Ключевые_кв (copied right over BB:BK)
o = lambda r: ov("BB", r)
out["Ключевые_кв!BB5"] = [[f"=IF({o(R['GDP'])}<>\"\";AX5*(1+{o(R['GDP'])}/100);BB6)"]]
# CPI (Ключевые_кв row 10) is written by cpi_blocks_payload: NBU blocks in Б3_Цены section 4
# FX: given quarter, else last quarter × (1 + quarterly depreciation rule of Б5_Внешний_сектор row 45); B5 columns J:S = BB:BK
ACOLS = ["BA", "BB", "BC", "BD", "BE", "BF", "BG", "BH", "BI", "BJ", "BK"]
out["Ключевые_кв!BB12:BK12"] = [[f"=IF({ov(a, R['FX'])}<>\"\";{ov(a, R['FX'])};{p}12*(1+Б5_Внешний_сектор!{b}45/100))"
                             for p, a, b in zip(ACOLS, ACOLS[1:], "JKLMNOPQRS")]]
out["Ключевые_кв!BB14"] = [[f"=IF({o(R['RATE'])}<>\"\";{o(R['RATE'])};BA14)"]]
out["Ключевые_кв!BD14"] = [[f"=IF({ov('BD', R['RATE'])}<>\"\";{ov('BD', R['RATE'])};BC14+(INDEX(Б7_НБУ_кредит!$E$20:$G$20;MATCH(BD$2;Б7_НБУ_кредит!$E$10:$G$10;0))-BC14)/(5-VALUE(RIGHT(BD$4;1))))"]]
json.dump(out, sys.stdout, ensure_ascii=False)
