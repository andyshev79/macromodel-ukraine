"""Build the cell contents of Б7_НБУ_кредит, its Коэффициенты rows and Ключевые_кв forecast links (block B7).

Output: JSON {range: 2D list}, formulas in ru_RU syntax (";" separators). Stocks in bn UAH.
The rate rule reads this year's end-of-year CPI (B3, row 52 via Ключевые_кв row 10) and reserves (B5);
the rate reaches CPI and demand only with a one-year lag, so there is no circular reference.
"""
import json
import sys

from macromodel.blocks.monetary import annual, coef_table, credit_q, transmission_table

COEF_FIRST = 65  # B1 5-22, B2 23-35, B3 36-44, B4 45-52, B5 53-59, B6 60-64
coefs = coef_table()
crow = {(r["eq"], r["var"]): COEF_FIRST + i for i, r in enumerate(coefs)}
C = lambda eq, v: f"Коэффициенты!$E${crow[(eq, v)]}"
k = lambda eq, v: f"{next(r['coef'] for r in coefs if (r['eq'], r['var']) == (eq, v)):g}".replace(".", ",")

TR_FIRST = 85  # after B8 (80-84)
tr = transmission_table()
T = lambda v: f"Коэффициенты!$E${TR_FIRST + [r['var'] for r in tr].index(v)}"
tk = lambda v: f"{next(r['coef'] for r in tr if r['var'] == v):g}".replace(".", ",").replace("-", "−")

out = {}
out[f"Коэффициенты!A{TR_FIRST}:L{TR_FIRST + len(tr) - 1}"] = [
    [f"TR_{r['var']}", "B7", r["eq"], r["var"], r["coef"], "", "", "2016–2025", "калибровка", "", "2026-10-22", r["note"]] for r in tr]
out[f"Коэффициенты!A{COEF_FIRST}:L{COEF_FIRST + len(coefs) - 1}"] = [
    [f"{r['eq']}_{r['var']}", "B7", r["eq"], r["var"], r["coef"], "" if r["se"] is None else r["se"],
     "" if not r["se"] else round(r["coef"] / r["se"], 1), r.get("period", "2016–2025") if r["se"] else "2025", r["method"],
     "" if r["r2"] is None else r["r2"], "2026-10-22", r["note"]] for r in coefs]

h = annual().loc["2025"]
q2 = credit_q().loc["2026Q2"]  # last actual quarter of bank loans
pairs = list(zip("EFG", "DEF"))
EFG = lambda f: [f(c, p) for c, p in pairs]
bn = lambda x: round(float(x) / 1000, 1)
YEARS = {"D": "AV{r}:AY{r}", "E": "AZ{r}:BC{r}", "F": "BD{r}:BG{r}", "G": "BH{r}:BK{r}"}
avg = lambda r: [f"=AVERAGE(Ключевые_кв!{YEARS[c].format(r=r)})" for c in "DEFG"]
rows = [
    ["7. Монетарный блок"],
    [""],
    ["Что считает", "Учётная ставка НБУ, ставки по новым кредитам и депозитам, кредиты и депозиты в гривне, избыточная ликвидность"],
    ["Берёт", "Б3_Цены (ИПЦ, номинальный ВВП), Б5_Внешний_сектор (резервы), Ключевые_кв (факт ставок), Коэффициенты"],
    ["Пишет в Ключевые_кв", "NBU_RATE (с 2027), LOAN_RATE и DEP_RATE (с 2026Q3); через раздел 4 — в B1, B2, B3 (спрос и инфляция)"],
    ["Статус", "в работе: версия 2 (ставка влияет на спрос и инфляцию)"],
    ["Как читать", "Ставка на конец года по правилу; внутри года ставка идёт к ней равными шагами. Кредиты, депозиты и сертификаты НБУ — млрд грн на конец года."],
    [""],
    ["1. Драйверы"],
    ["Код", "Показатель", "Единицы", 2025, 2026, 2027, 2028, "Откуда"],
    ["CPI", "ИПЦ, средний за год", "%"] + [f"=Б3_Цены!{c}20" for c in "DEFG"] + ["Б3_Цены"],
    ["GDP_NOM_G", "Рост номинального ВВП", "%"] + [f"=Б3_Цены!{c}25" for c in "DEFG"] + ["Б3_Цены"],
    ["GDP_NOM", "Номинальный ВВП", "млрд грн"] + [f"=Б3_Цены!{c}26" for c in "DEFG"] + ["Б3_Цены"],
    ["RES_M", "Резервы, месяцев импорта", "месяцев"] + [f"=Б5_Внешний_сектор!{c}35" for c in "DEFG"] + ["Б5_Внешний_сектор"],
    ["CPI_DEC", "ИПЦ на конец года (декабрь к декабрю)", "%"] + [f"=Ключевые_кв!{c}10" for c in ("AY", "BC", "BG", "BK")]
    + ["Ключевые_кв строка 10 (Б3_Цены, строка 44); на него смотрит правило ставки"],
    ["2. Ставки, %"],
    ["Код", "Показатель", "Уравнение", 2025, 2026, 2027, 2028, "Комментарий"],
    ["RES_PREM", "Надбавка за нехватку резервов", f"{k('RATE','RES')} п.п. × месяцев ниже {k('RATE','MONTHS')}, не больше {k('RATE','RES_MAX')}", ""]
    + EFG(lambda c, p: f"=MIN({C('RATE','RES_MAX')};{C('RATE','RES')}*MAX(0;{C('RATE','MONTHS')}-{c}14))"),
    ["RATE_M", "Учётная ставка по правилу, конец года",
     f"{k('RATE','RHO')} × ставка прошлого года + {k('RATE','RHO')} × (нейтральная {tk('NEUTRAL')} + ИПЦ на конец года "
     f"+ {k('RATE','PHI')} × (ИПЦ на конец года − цель {k('RATE','TARGET')})) + надбавка", ""]
    + EFG(lambda c, p: f"={C('RATE','RHO')}*{p}20+(1-{C('RATE','RHO')})*({T('NEUTRAL')}+{c}15+{C('RATE','PHI')}*({c}15-{C('RATE','TARGET')}))+{c}18")
    + ["правило Тейлора: реакция на инфляцию 1,5 > 1; 2026 — для сравнения с фактом"],
    ["RATE", "Учётная ставка, конец года", "2025–2026 из Ключевые_кв, дальше правило", "=Ключевые_кв!AY14", "=Ключевые_кв!BC14", "=F19", "=G19"],
    ["RATE_AVG", "Учётная ставка, средняя за год", "среднее кварталов Ключевые_кв"] + avg(14),
    ["REAL_RATE", "Реальная учётная ставка", "средняя ставка − средний ИПЦ"] + [f"={c}21-{c}11" for c in "DEFG"] + ["проверка на листе Проверки"],
    ["LOAN_RATE", "Ставка по новым кредитам в гривне", f"{k('LOAN','const')} + {k('LOAN','RATE_AVG')} × учётная ставка"] + avg(15) + [f"R² {next(r['r2'] for r in coefs if (r['eq'], r['var']) == ('LOAN', 'const')):g}; поквартально в Ключевые_кв".replace(".", ",")],
    ["DEP_RATE", "Ставка по новым депозитам в гривне", f"{k('DEP','const')} + {k('DEP','RATE_AVG')} × учётная ставка"] + avg(16) + ["R² 0,47; поквартально в Ключевые_кв"],
    [""],
    ["3. Кредиты, депозиты и ликвидность, млрд грн"],
    ["Код", "Показатель", "Уравнение", 2025, 2026, 2027, 2028, "Комментарий"],
    ["LOANS_G", "Рост кредитов в гривне", f"{k('LOANS_G','const')} + {k('LOANS_G','GDPN_G')} × рост номинального ВВП {k('LOANS_G','REAL')} × (ставка по кредитам − ИПЦ)".replace("  ", " ").replace("ВВП -", "ВВП − "),
     round(float(h["LOANS_G"]), 1)]
    + EFG(lambda c, p: f"={C('LOANS_G','const')}+{C('LOANS_G','GDPN_G')}*{c}12+{C('LOANS_G','REAL')}*({c}23-{c}11)") + ["%, R² 0,54"],
    ["LOANS", "Кредиты в гривне, конец года", "прошлый год × рост; 2026 — факт на июнь + полгода роста по модели", bn(h["LOANS"]),
     f"={bn(q2['LOANS_UAH'])}*(1+E28/200)".replace(".", ",")] + EFG(lambda c, p: f"={p}29*(1+{c}28/100)")[1:]
    + ["корпорации и домохозяйства"],
    ["DEPS", "Депозиты в гривне, конец года", f"{k('DEPS','GDP')}% номинального ВВП", bn(h["DEPS"])] + EFG(lambda c, p: f"={C('DEPS','GDP')}/100*{c}13")
    + ["доля 2025 года"],
    ["DEPS_G", "Рост депозитов в гривне", "%"] + EFG(lambda c, p: f"=({c}30/{p}30-1)*100"),
    ["LDR", "Кредиты / депозиты", "%"] + [f"={c}29/{c}30*100" for c in "DEFG"] + ["низкая доля — банки держат деньги в ОВГЗ и сертификатах"],
    ["CD", "Депозитные сертификаты НБУ (избыточная ликвидность)", f"прошлый год + {k('LIQ','SHARE')} × (прирост депозитов − прирост кредитов)", bn(h["CD"])]
    + EFG(lambda c, p: f"={p}33+{C('LIQ','SHARE')}*(({c}30-{p}30)-({c}29-{p}29))"),
    ["CD_DEP", "Сертификаты НБУ / депозиты", "%"] + [f"={c}33/{c}30*100" for c in "DEFG"],
    [""],
    ["4. Передача ставки в экономику (лаг один год), п.п."],
    ["Код", "Показатель", "Уравнение", 2025, 2026, 2027, 2028, "Куда идёт"],
    ["RR_GAP_L", "Жёсткость политики прошлого года", f"реальная ставка прошлого года − нейтральная {tk('NEUTRAL')}%", ""]
    + EFG(lambda c, p: f"={p}22-{T('NEUTRAL')}") + ["> 0 — политика сдерживает спрос и цены"],
    ["TR_HH", "Влияние на рост потребления домохозяйств", f"{tk('HH')} × жёсткость", ""] + EFG(lambda c, p: f"={T('HH')}*{c}38")
    + ["Б2_Спрос (GDPE_HH) → B1 (прочие отрасли)"],
    ["TR_GFCF", "Влияние на рост инвестиций", f"{tk('GFCF')} × жёсткость", ""] + EFG(lambda c, p: f"={T('GFCF')}*{c}38") + ["Б2_Спрос (GDPE_GFCF)"],
    ["TR_CONSTR", "Влияние на рост строительства", f"{tk('CONSTR')} × жёсткость", ""] + EFG(lambda c, p: f"={T('CONSTR')}*{c}38") + ["Б1_Производство (GVA_F)"],
    ["TR_CPI", "Влияние на ИПЦ", f"{tk('CPI')} × жёсткость", ""] + EFG(lambda c, p: f"={T('CPI')}*{c}38") + ["Б3_Цены (Б3_ИПЦ_мес)"],
]
out[f"Б7_НБУ_кредит!A1:H{len(rows)}"] = rows

look = lambda c, r: f"INDEX(Б7_НБУ_кредит!$E${r}:$G${r};MATCH({c}$2;Б7_НБУ_кредит!$E$10:$G$10;0))"
# the rate moves to the year-end value in equal steps over the quarters left
out["Ключевые_кв!BD14"] = [[f"=BC14+({look('BD', 20)}-BC14)/(5-VALUE(RIGHT(BD$4;1)))"]]
out["Ключевые_кв!BB15"] = [[f"={C('LOAN','const')}+{C('LOAN','RATE_AVG')}*BB14"]]
out["Ключевые_кв!BB16"] = [[f"={C('DEP','const')}+{C('DEP','RATE_AVG')}*BB14"]]
out["Проверки!A27:D28"] = [
    ["Реальная учётная ставка", "Средняя ставка НБУ − средний ИПЦ, п.п.; не ниже порога", 0,
     "=IFERROR(INDEX(Б7_НБУ_кредит!$D$22:$G$22;MATCH(D$4;Б7_НБУ_кредит!$D$10:$G$10;0));\"\")"],
    ["  статус", "", "", "=IF(D27=\"\";\"нет данных\";IF(D27>=$C$27;\"OK\";\"ВНИМАНИЕ\"))"]]
json.dump(out, sys.stdout, ensure_ascii=False)
