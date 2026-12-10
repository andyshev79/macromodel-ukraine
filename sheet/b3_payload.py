"""Build the cell contents of Б3_Цены, its Коэффициенты rows and Ключевые_кв forecast links (block B3).

Output: JSON {range: 2D list}, formulas in ru_RU syntax (";" separators).
Ключевые_кв forecast formulas are written once per row and copied right in the sheet.
"""
import json
import sys

from macromodel import quarterly
from macromodel import scenario_layout as SL
from macromodel.blocks.prices import annual, coef_table

COEF_FIRST = 36  # B1 uses Коэффициенты rows 5-22, B2 rows 23-35
coefs = coef_table()
crow = {(r["eq"], r["var"]): COEF_FIRST + i for i, r in enumerate(coefs)}


def C(eq, v):
    return f"Коэффициенты!$E${crow[(eq, v)]}"


def k(eq, v):
    return f"{next(r['coef'] for r in coefs if (r['eq'], r['var']) == (eq, v)):.2f}".replace(".", ",")


out = {}
end = COEF_FIRST + len(coefs) - 1
out[f"Коэффициенты!A{COEF_FIRST}:L{end}"] = [
    [f"{r['eq']}_{r['var']}", "B3", r["eq"], r["var"], r["coef"], r["se"], round(r["coef"] / r["se"], 1),
     r.get("period", "2016–2025"), r["method"], r["r2"], "2026-10-21", r["note"]] for r in coefs]

# Stronger pass-through above the devaluation threshold (quarterly estimate); rows after the shocks block
FX_BIG_ROW, FX_THR_ROW = 95, 96
qc = quarterly.estimate()["CPI"]
out[f"Коэффициенты!A{FX_BIG_ROW}:L{FX_THR_ROW}"] = [
    ["CPI_FX_BIG", "B3", "CPI", "FX_BIG", round(qc["coef"]["FX_BIG"], 2), round(qc["se"]["FX_BIG"], 2),
     round(qc["coef"]["FX_BIG"] / qc["se"]["FX_BIG"], 1), "2011–2025", quarterly.METHOD, round(qc["r2"], 2), "2026-10-23",
     "Добавка к переносу курса на каждый п.п. девальвации сверх порога (строка ниже); оценена на кризисе 2014–2015"],
    ["CPI_FX_THR", "B3", "CPI", "FX_THR", quarterly.FX_THR, "", "", "", "калибровка", "", "2026-10-23",
     "Порог девальвации, % г/г: выше него перенос курса в ИПЦ сильнее. Подобран по качеству ретропрогноза (10–30%)"],
]
FXB = f"Коэффициенты!$E${FX_BIG_ROW}*MAX({{c}}11-Коэффициенты!$E${FX_THR_ROW};0)"
kb = f"{qc['coef']['FX_BIG']:.2f}".replace(".", ",")

a = annual().loc["2025"]


def col(i: int) -> str:
    s, i = "", i + 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


# Explicit quarter ranges per year (H = 2015Q1): a whole-row SUMIF would make a
# circular reference, because next year's Ключевые_кв cells depend on this year's result.
YEAR = {c: 2024 + i for i, c in enumerate("CDEFG")}
span = lambda c, r: f"Ключевые_кв!{col(7 + 4 * (YEAR[c] - 2015))}{r}:{col(10 + 4 * (YEAR[c] - 2015))}{r}"
avg = lambda c, r: f"AVERAGE({span(c, r)})"
sm = lambda c, r: f"SUM({span(c, r)})"
top = [
    ["3. Цены"],
    [""],
    ["Что считает", "Средний за год рост ИПЦ, ИЦП и дефлятора ВВП; номинальный ВВП"],
    ["Берёт", "Б2_Спрос (реальная зарплата), Сценарии (газ TTF, инфляция еврозоны), Ключевые_кв (курс, реальный ВВП), Коэффициенты"],
    ["Пишет в Ключевые_кв", "CPI_YOY, PPI_YOY, GDP_NOM"],
    ["Статус", "в работе: версия 1"],
    ["Как читать", "ИПЦ считается по кварталам (раздел 4). ИЦП и дефлятор — рост за год: он ставится во все прогнозные кварталы года; строка «с учётом факта» — среднее за год по Ключевые_кв вместе с фактом."],
    [""],
    ["1. Драйверы"],
    ["Код", "Показатель", "Единицы", 2025, 2026, 2027, 2028, "Как считается"],
    ["FX", "Девальвация гривны (средний курс)", "%", round(float(a["FX"]), 1),
     f"={avg('E', 12)}/{avg('D', 12)}*100-100", "=Б5_Внешний_сектор!F40", "=Б5_Внешний_сектор!G40",
     "2026: курс из Ключевые_кв. 2027–2028 — из Б5_Внешний_сектор (инфляционный разрыв и резервы)"],
    ["WAGE", "Рост номинальной зарплаты", "%", round(float(a["WAGE"]), 1), "=Б4_Труд!E30", "=Б4_Труд!F30", "=Б4_Труд!G30",
     "из Б4_Труд (с учётом факта)"],
    ["TTF", "Цена газа TTF", "EUR/МВт·ч", 36.5, *[f"=Сценарии!{s}{SL.Y['TTF']}" for s in "LMN"], "из Сценарии"],
    ["TTF_G", "Рост цены газа TTF", "%", round(float(a["TTF"]), 1), "=(E13/D13-1)*100", "=(F13/E13-1)*100", "=(G13/F13-1)*100", "из строки выше"],
    ["HICP", "Инфляция еврозоны", "%", float(a["HICP"]), *[f"=Сценарии!{s}{SL.Y['HICP']}" for s in "LMN"], "из Сценарии"],
    [""],
    ["2. Цены за год, % (ИПЦ декабрь к декабрю и средний; ИЦП и дефлятор — средний рост)"],
    ["Код", "Показатель", "Уравнение", 2025, 2026, 2027, 2028, "Комментарий"],
    # 2026-11-03, Andrey: the old annual CPI equation was unused (CPI comes from the quarterly blocks, section 4); this row
    # shows the December y/y instead, the measure Сводка and Ключевые_год use for the year
    ["CPI_DEC", "ИПЦ, декабрь к декабрю", "4 кв. Ключевые_кв строка 10 (г/г на конец года)"]
    + [f"=Ключевые_кв!{col(10 + 4 * (YEAR[c] - 2015))}10" for c in "DEFG"] + ["так год показан в Сводка и Ключевые_год"],
    ["CPI_YOY", "ИПЦ, среднее за год", "среднее четырёх кварталов Ключевые_кв (г/г на конец квартала)"] + [f"={avg(c, 10)}" for c in "DEFG"]
    + ["кварталы — раздел 4, ИПЦ по блокам НБУ"],
    ["PPI_M", "ИЦП, модель", f"{k('PPI','CPI')} × ИПЦ + {k('PPI','TTF')} × рост цены газа", round(float(a["PPI"]), 1)]
    + [f"={C('PPI','const')}+{C('PPI','CPI')}*{c}20+{C('PPI','TTF')}*{c}14" for c in "EFG"] + ["R² 0,89"],
    ["PPI_YOY", "ИЦП с учётом факта", "среднее кварталов Ключевые_кв"] + [f"={avg(c, 11)}" for c in "DEFG"],
    ["DEFL_M", "Дефлятор ВВП, модель", f"{k('DEFL','const')} + {k('DEFL','CPI')} × ИПЦ + {k('DEFL','PPI')} × ИЦП", round(float(a["DEFL"]), 1)]
    + [f"={C('DEFL','const')}+{C('DEFL','CPI')}*{c}20+{C('DEFL','PPI')}*{c}22" for c in "EFG"] + ["R² 0,92"],
    ["DEFL", "Дефлятор ВВП с учётом факта", "номинальный / реальный ВВП за год"]
    + [f"=({sm(c, 8)}/{sm(c, 5)})/({sm(p, 8)}/{sm(p, 5)})*100-100" for c, p in zip("DEFG", "CDEF")],
    ["GDP_NOM_G", "Рост номинального ВВП", "%"] + [f"={sm(c, 8)}/{sm(p, 8)}*100-100" for c, p in zip("DEFG", "CDEF")],
    ["GDP_NOM", "Номинальный ВВП", "млрд грн"] + [f"={sm(c, 8)}/1000" for c in "DEFG"],
    ["CPI_GAP", "ИПЦ − цель НБУ (5%)", "п.п., проверка на листе Проверки"] + [f"={c}20-5" for c in "DEFG"],
    [""],
]
out[f"Б3_Цены!A1:H{len(top)}"] = top

# Ключевые_кв: masters for the first forecast cell of each row; copied right to BK
look = lambda c, r: f"INDEX(Б3_Цены!$E${r}:$G${r};MATCH({c}$2;Б3_Цены!$E$10:$G$10;0))"
# nominal GDP: a quarter with a Gosstat estimate (Сценарии row NOM_Q, bn UAH) takes it; the next quarter of the same year keeps
# that quarter's deflator y/y (2026Q3 estimate +10% against the equation's +22.5%), later quarters follow the annual deflator
# equation (row 23). Since 10.12.2026.
from macromodel import scenario_layout as SL
_A = ["AX", "AY", "AZ", "BA", "BB", "BC", "BD", "BE", "BF", "BG", "BH", "BI", "BJ", "BK"]
_nom = lambda c: f"INDEX(Сценарии!$C${SL.NOM_Q}:$L${SL.NOM_Q};MATCH({c}$4;Сценарии!$C${SL.Q_HEAD}:$L${SL.Q_HEAD};0))"
row8 = []
for i, c in enumerate(_A[4:], start=4):
    y4, p, p4 = _A[i - 4], _A[i - 1], _A[i - 5]
    eq = f"(1+{look(c, 23)}/100)"
    g = eq if c == "BB" else f"IF(AND({c}$2={p}$2;IFERROR({_nom(p)}<>\"\";FALSE));{p}9/{p4}9;{eq})"
    row8.append(f"=IF(IFERROR({_nom(c)}<>\"\";FALSE);{_nom(c)}*1000;{c}5*{y4}9/100*{g})")
out["Ключевые_кв!BB8:BK8"] = [row8]
# Ключевые_кв row 11 (PPI) from 2026Q3: Текущий_квартал section 6 (fact of the quarter, then B3 annual + fading deviation)
out["Ключевые_кв!BD12"] = [[f"=AZ12*(1+{look('BD', 11)}/100)"]]

out["Проверки!A20:C22"] = [["Цены"], ["Инфляция против цели НБУ", "Средний ИПЦ за год − 5%; не выше порога", 1.0], ["  статус"]]
json.dump(out, sys.stdout, ensure_ascii=False)
