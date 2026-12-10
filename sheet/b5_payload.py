"""Build the cell contents of Б5_Внешний_сектор, its Коэффициенты rows and Ключевые_кв forecast links (block B5).

Output: JSON {range: 2D list}, formulas in ru_RU syntax (";" separators).
The exchange rate rule uses last year's reserves, so B2-B5 have no circular reference.
"""
import json
import sys

import pandas as pd

from macromodel import scenario_layout as SL
from macromodel.blocks import external as X
from macromodel.blocks.external import EXT, annual, coef_table
from macromodel.blocks.real_sector import quarterly

COEF_FIRST = 53  # B1 5-22, B2 23-35, B3 36-44, B4 45-52
coefs = coef_table()
crow = {(r["eq"], r["var"]): COEF_FIRST + i for i, r in enumerate(coefs)}
C = lambda eq, v: f"Коэффициенты!$E${crow[(eq, v)]}"
k = lambda eq, v: f"{next(r['coef'] for r in coefs if (r['eq'], r['var']) == (eq, v)):g}".replace(".", ",")

out = {}
out[f"Коэффициенты!A{COEF_FIRST}:L{COEF_FIRST + len(coefs) - 1}"] = [
    [f"{r['eq']}_{r['var']}", "B5", r["eq"], r["var"], r["coef"], "" if r["se"] is None else r["se"],
     "" if not r["se"] else round(r["coef"] / r["se"], 1), "2016–2025" if r["se"] else "", r["method"],
     "" if r["r2"] is None else r["r2"], "2026-10-22", r["note"]] for r in coefs]

a = annual().loc["2025"]
# --- quarter grid (sections 4-6): B5 columns D:S = 2025Q1..2028Q4 = Ключевые_кв AV:BK
col = lambda i: chr(ord("A") + i) if i < 26 else chr(ord("A") + i // 26 - 1) + chr(ord("A") + i % 26)
QS = [f"{y}Q{q}" for y in (2025, 2026, 2027, 2028) for q in (1, 2, 3, 4)]
QC = [col(3 + i) for i in range(16)]  # D..S
AC = {q: col(47 + i) for i, q in enumerate(QS)}  # Ключевые_кв AV..BK
B2Q = [col(47 + i) for i in range(16)]  # Б2_Спрос AV..BK = 2025Q1..2028Q4 (same columns as Ключевые_кв)
YC = {"2025": "D", "2026": "E", "2027": "F", "2028": "G"}  # annual columns of this sheet and of B6
PY = {"2026": "D", "2027": "E", "2028": "F"}
Q0 = {"2025": 0, "2026": 4, "2027": 8, "2028": 12}
LAYOUT = [("T4", 43), ("H4", 44), ("FXQ_RULE", 45), ("FXQ_AVG", 46), ("FXQ_EOP", 47), ("EURUSD", 48), ("EURUSD_G", 49), ("EURUAH", 50),
          ("T5", 52), ("H5", 53), ("SEAS_EXP", 54), ("SEAS_IMP", 55), ("EXPQ", 56), ("IMPQ", 57), ("TBQ", 58), ("EXPQ_UAH", 59),
          ("IMPQ_UAH", 60), ("TB_FX", 61), ("REMQ_G", 62), ("REMQ", 63), ("REMQ_OFF", 64), ("REMQ_INF", 65), ("FDIQ", 66),
          ("OTHERQ", 67), ("FINQ", 68), ("NEEDQ", 69), ("GAPQ", 70), ("RES_REVAL", 71), ("RESQ", 72), ("RESQ_M", 73),
          ("RES_CHK", 74), ("REM_CHK", 75), ("T6", 77), ("H6", 78), ("DEBT_START", 79), ("DEBT_REVAL_USD", 80),
          ("DEBT_REVAL_UAH", 81), ("DEBT_REVAL_GDP", 82), ("NOTE6", 83),
          ("T7", 85), ("H7", 86), ("RES_PRE", 87), ("RES_FLOOR", 88), ("RES_NEED", 89), ("EXTRA_AV", 90), ("EXTRA_FIN", 91),
          ("IMP_CUT", 92), ("IMP_CUT_SH", 93), ("BOP_CHK", 94), ("NOTE7", 95)]
QROW = dict(LAYOUT)
BOP_FIRST = 233
BOP_ROW = {"FLOOR_M": BOP_FIRST, "FX_CRISIS": BOP_FIRST + 1}
XF = SL.EXTRA_FIN  # Сценарии: extra financing partners are ready to give, Base / Pess / Opt / active, columns C:M as the main block
q4 = lambda c, code, last=False: (f"{QC[Q0[YR[c]] + 3]}{QROW[code]}" if last else f"{QC[Q0[YR[c]]]}{QROW[code]}:{QC[Q0[YR[c]] + 3]}{QROW[code]}")
YR = {v: k for k, v in YC.items()}
hq = quarterly()
dq = X.dollar_q()
rem_y = dq["REM_TOT"].groupby(dq.index.str[:4]).sum(min_count=4)
other_2025 = float(a["RES"] - annual().loc["2024", "RES"] - (a["TRADE_BAL"] + rem_y["2025"] + a["FDI_L_USD"] + a["FIN_RECEIVED_USD"]))
pairs = list(zip("EFG", "DEF"))
# rolled steel that the stopped mills no longer supply comes in as imports (Andrey, 28.10.2026): domestic supply of
# rolled steel × the idle share of metallurgy by quarter (Б1_Производство row 117) × import price
STEEL_FIRST = 229
out[f"Коэффициенты!A{STEEL_FIRST}:L{STEEL_FIRST + 2}"] = [
    ["STEEL_IMP_DOM", "B5", "STEEL_IMP", "DOM", 2040, "", "", "2025", "оценка", "", "2026-10-28",
     "Свой прокат на внутреннем рынке, тыс. т в год: потребление 3,4 млн т × (1 − 40,1% импорта), GMK Center / Метинвест-СМЦ 2025; "
     "около трети — арматура и сортовой прокат для стройки"],
    ["STEEL_IMP_PRICE", "B5", "STEEL_IMP", "PRICE", 650, "", "", "2025–2026", "оценка", "", "2026-10-28",
     "Цена импортного проката, USD/т (арматура ~600, лист ~700). Оценка Claude"],
    ["EXPQ_PORT_SEA", "B5", "EXPQ_PORT", "SEA", 0.4, "", "", "", "калибровка", "", "2026-10-28",
     "Доля экспорта, которая идёт морем и следует за портами внутри года (зерно, руда, металл; остальное — сушей, Дунаем, услуги). "
     "Годовой экспорт задаёт B2; это только распределение по кварталам. Оценка Claude"],
]
out[f"Коэффициенты!A{BOP_FIRST}:L{BOP_FIRST + 1}"] = [
    ["BOP_FLOOR_M", "B5", "BOP", "FLOOR_M", 3, "", "", "", "оценка", "", "2026-10-28",
     "Порог резервов, месяцев импорта: ниже резервы не опускаются, разрыв закрывается доп. финансированием или сжатием импорта "
     "(критерий достаточности МВФ — 3 месяца)"],
    ["BOP_FX_CRISIS", "B5", "BOP", "FX_CRISIS", 2, "", "", "2014–2015", "оценка", "", "2026-10-28",
     "Доп. девальвация следующего года, п.п. на 1% вынужденного сжатия импорта. 2014–2015: резервы ~1 месяц импорта, "
     "импорт −30% в год, гривна −40% и −50%. Оценка Claude"],
]
# mln USD per quarter, 2026Q3..2028Q4 (2026Q3 is a fact quarter and unused). Research 03.11.2026, see docs/model_logic.md section 5
EXTRA = {"База": [1500, 2500] + [2500] * 4 + [1500] * 4,
         "Пессимистичный": [0, 0] + [1000] * 4 + [0] * 4,
         "Оптимистичный": [3000, 5000] + [4000] * 4 + [3000] * 4}
EXTRA_NOTE = ("Исследование 03.11.2026. 2026: остаток денег ЕС на конец года — 33,7 млрд EUR (на 02.10, из них 17,1 млрд — поддержка "
              "бюджета); III кв. дал меньше ожиданий (задержка реформ), НБУ ждёт добора в IV кв. 2027: ЕС — 45 млрд EUR (31,7 млрд на "
              "оборонную промышленность, часть тратится на украинское производство и приходит валютой сверх бюджетных 52,6 млрд), плюс "
              "досрочная выплата 2027 года. 2028: резерв для Украины в бюджете ЕС 2028–2034 (100 млрд EUR предложение) и программа МВФ "
              "до 2029; непокрытый разрыв МВФ ~17–20 млрд USD. Оценка Claude")
out[f"Сценарии!A{XF - 1}:O{XF + 3}"] = [
    ["Дополнительное финансирование, если резервы ниже порога (Б5_Внешний_сектор раздел 7)"]] + [
    [f"Готовность партнёров дать дополнительно — {k}", "млн USD за квартал, максимум", ""] + v +
    (["сумма за квартал", EXTRA_NOTE] if k == "База" else ["", ""])
    for k, v in EXTRA.items()] + [
    ["Готовность партнёров дать дополнительно — активный", "млн USD за квартал, максимум", ""] +
    [f"=CHOOSE(MATCH($C$3;$A$8:$A$10;0);{c}{XF};{c}{XF + 1};{c}{XF + 2})" for c in "DEFGHIJKLM"] + ["", ""]]
STEEL_Q = {"E": "AZ117:BC117", "F": "BD117:BG117", "G": "BH117:BK117"}  # Б1_Производство section 8, MET_Q by year
EFG = lambda f: [f(c, p) for c, p in pairs]
rows = [
    ["5. Внешний сектор"],
    [""],
    ["Что считает", "Экспорт и импорт в USD, платёжный баланс, потребность во внешнем финансировании, резервы, курс"],
    ["Берёт", "Б2_Спрос (реальный экспорт и импорт), Б3_Цены (газ, инфляция), Сценарии (пшеница, сталь, финансирование), Коэффициенты"],
    ["Пишет в Ключевые_кв", "EXP_USD, IMP_USD, RES_USD, FIN_NEED_USD, FIN_RECEIVED_USD; курс 2027–2028 отдаёт в B3"],
    ["Статус", "версия 2 (2026-10-26): кварталы — курс USD и EUR, торговля, переводы, резервы, переоценки"],
    ["Как читать", "Разделы 1–3 — годовые итоги, млн USD (их берут B2, B3, B6, B7). Разделы 4–6 — те же расчёты по кварталам 2025Q1–2028Q4: "
     "курс, торговля и переводы, резервы, курсовые переоценки. Разрыв > 0 покрывается резервами; ниже 3 месяцев импорта — ВНИМАНИЕ."],
    [""],
    ["1. Драйверы"],
    ["Код", "Показатель", "Единицы", 2025, 2026, 2027, 2028, "Откуда"],
    ["EXPR", "Рост реального экспорта", "%"] + [f"=Б2_Спрос!{c}23" for c in "DEFG"] + ["Б2_Спрос"],
    ["IMPR", "Рост реального импорта", "%"] + [f"=Б2_Спрос!{c}24" for c in "DEFG"] + ["Б2_Спрос"],
    ["WHEAT", "Цена пшеницы", "USD/т", 230] + [f"=Сценарии!{s}{SL.Y['WHEAT']}" for s in "LMN"] + ["Сценарии"],
    ["STEEL", "Цена стали (заготовка)", "USD/т", 445] + [f"=Сценарии!{s}{SL.Y['STEEL']}" for s in "LMN"] + ["Сценарии"],
    ["PX", "Рост цен экспортного сырья", "%", round(float(a["PX"]), 1)] + EFG(lambda c, p: f"=(({c}13/{p}13-1)+({c}14/{p}14-1))/2*100") + ["среднее пшеницы и стали"],
    ["TTF_G", "Рост цены газа TTF", "%"] + [f"=Б3_Цены!{c}14" for c in "DEFG"] + ["Б3_Цены"],
    ["FIN", "Внешнее финансирование бюджета", "млн USD", round(float(a["FIN_RECEIVED_USD"]))] + [f"=Сценарии!{s}{SL.Y['FIN']}" for s in "LMN"] + ["Сценарии (обещано)"],
    ["HICP", "Инфляция еврозоны", "%"] + [f"=Б3_Цены!{c}15" for c in "DEFG"] + ["Б3_Цены"],
    ["CPI", "ИПЦ Украины", "%"] + [f"=Б3_Цены!{c}20" for c in "DEFG"] + ["Б3_Цены"],
    ["STEEL_IMP", "Доп. импорт проката вместо своего (металлурги стоят)", "млн USD", 0]
    + [f"=Коэффициенты!$E${STEEL_FIRST}*Коэффициенты!$E${STEEL_FIRST + 1}/1000*SUMPRODUCT(1-Б1_Производство!{STEEL_Q[c]}/100)/4" for c in "EFG"]
    + ["свой прокат × простой металлургии (Б1_Производство строка 117) × цена; справочно: с 03.11.2026 входит в импорт сам "
       "(металлургия падает в B1, спрос на прокат в B2 остаётся, разница ввозится)"],
    ["2. Торговля и платёжный баланс, млн USD"],
    ["Код", "Показатель", "Уравнение", 2025, 2026, 2027, 2028, "Комментарий"],
    ["EXP_P", "Рост цен экспорта в USD", f"{k('EXP_P','const')} + {k('EXP_P','PX')} × рост цен сырья", round(float(a["EXP_P"]), 1)]
    + EFG(lambda c, p: f"={C('EXP_P','const')}+{C('EXP_P','PX')}*{c}15") + ["%, R² 0,87"],
    ["EXP_USD", "Экспорт товаров и услуг", "прошлый год × реальный рост × рост цен", round(float(a["EXP_USD"]))]
    + EFG(lambda c, p: f"={p}24*(1+{c}11/100)*(1+{c}23/100)"),
    ["IMP_P", "Рост цен импорта в USD", f"{k('IMP_P','const')} + {k('IMP_P','TTF')} × рост цены газа", round(float(a["IMP_P"]), 1)]
    + EFG(lambda c, p: f"={C('IMP_P','const')}+{C('IMP_P','TTF')}*{c}16") + ["%, R² 0,58"],
    ["IMP_USD", "Импорт товаров и услуг", "сумма кварталов (раздел 5): реальный импорт B2 (замыкающая статья) × цены импорта",
     round(float(a["IMP_USD"]))]
    + [f"=SUM({q4(c, 'IMPQ')})" for c in "EFG"] + ["с 03.11.2026: объём не из уравнения, а из баланса ВВП (B2 раздел 6)"],
    ["TRADE_BAL", "Сальдо торговли", "экспорт − импорт"] + [f"={c}24-{c}26" for c in "DEFG"],
    ["REMIT", "Частные переводы (оплата труда + трансферты)", "сумма кварталов (раздел 5)", round(float(rem_y["2025"]))]
    + [f"=SUM({q4(c, 'REMQ')})" for c in "EFG"] + ["лист Dollar (НБУ); до 2026-10-26 здесь были только трансферты"],
    ["FDI", "Прямые инвестиции (чистые обязательства)", "2026 — сумма кварталов (факт + остаток); дальше на уровне 2026", round(float(a["FDI_L_USD"])),
     f"=SUM({q4('E', 'FDIQ')})", "=E29", "=F29"],
    ["OTHER", "Прочие потоки", "сумма кварталов: Коэффициенты BOP_OTHER (−2 млрд в год с 10.12.2026) / 4", round(other_2025)]
    + [f"=SUM({q4(c, 'OTHERQ')})" for c in "EFG"] + ["доходы, погашения долга, частный отток; 2026 3 кв.: транш — остаток по факту резервов"],
    ["FIN_NEED", "Потребность во внешнем финансировании", "−(сальдо + переводы + ПИИ + прочие)"] + [f"=-({c}27+{c}28+{c}29+{c}30)" for c in "DEFG"],
    ["FIN_RECEIVED", "Получено внешнего финансирования", f"бюджет (строка 17) + оборонные деньги через ПБ (Сценарии строка {SL.DEF_FIN_ACT})",
     "=D17", "=E17", f"=F17+SUM(Сценарии!E{SL.DEF_FIN_ACT}:H{SL.DEF_FIN_ACT})", f"=G17+SUM(Сценарии!I{SL.DEF_FIN_ACT}:L{SL.DEF_FIN_ACT})"],
    ["FIN_GAP", "Разрыв (потребность − получено)", "> 0: покрывается резервами"] + [f"={c}31-{c}32" for c in "DEFG"],
    ["RES", "Международные резервы, конец года", "4 кв. раздела 5: прошлый квартал − разрыв + переоценка евро", round(float(a["RES"]))]
    + [f"={q4(c, 'RESQ', last=True)}" for c in "EFG"],
    ["RES_M", "Резервы, месяцев импорта", "резервы / импорт × 12"] + [f"={c}34/{c}26*12" for c in "DEFG"] + ["проверка на листе Проверки"],
    ["EXTRA_FIN", "Дополнительное финансирование сверх обещанного", "сумма кварталов (раздел 7): держит резервы на пороге", 0]
    + [f"=SUM({q4(c, 'EXTRA_FIN')})" for c in "EFG"] + ["меняет структуру долга (внешний вместо внутреннего), не его сумму"],
    ["IMP_CUT", "Вынужденное сжатие импорта", "% импорта года: денег нет ни в резервах, ни у партнёров (раздел 7)", 0]
    + [f"=SUM({q4(c, 'IMP_CUT')})/{c}26*100" for c in "EFG"] + ["→ девальвация следующего года (раздел 4)"],
    ["3. Курс"],
    ["Код", "Показатель", "Уравнение", 2025, 2026, 2027, 2028, "Комментарий"],
    ["FX_DEP", "Девальвация гривны (средний курс)", "ИПЦ прошлого года − инфляция еврозоны + 3 п.п. × нехватка резервов ниже 5 месяцев",
     "=Б3_Цены!D11", "=Б3_Цены!E11"]
    + [f"={c}41/{p}41*100-100" for c, p in pairs[1:]] + ["из квартального курса (раздел 4): ИПЦ прошлого года − инфляция еврозоны + давление резервов"],
    ["FX_AVG", "Курс UAH/USD, средний", "грн за 1 USD"] + [f"=AVERAGE(Ключевые_кв!{r})" for r in ["AV12:AY12", "AZ12:BC12", "BD12:BG12", "BH12:BK12"]],
]
out[f"Б5_Внешний_сектор!A1:H{len(rows)}"] = rows

# --- sections 4-6: quarters
qc = X.Q_CALIBRATED
fit, vol, seas = X.remit_fit(), X.fx_volume_fit(), X.seasonal_shares()
qcoefs = ([{"eq": "REMQ", "var": v, "coef": round(float(fit["coef"][v]), 2), "se": round(float(fit["se"][v]), 2), "r2": round(fit["r2"], 2),
            "period": fit["period"], "method": "МНК квартальные г/г, без константы, без 2022Q1–2023Q1",
            "note": "Частные переводы г/г: инерция прошлого квартала + рост EUR/USD (деньги идут из еврозоны)" if v == "REM_L" else ""}
           for v in ("REM_L", "EUR")]
          + [{"eq": eq, "var": v, "coef": c, "se": None, "r2": None, "period": "", "method": "калибровка", "note": note}
             for (eq, v), (c, note) in qc.items()]
          + [{"eq": f"FXVOL_{k}", "var": v, "coef": round(float(vol[k]["coef"][v]), 2), "se": round(float(vol[k]["se"][v]), 2),
              "r2": round(float(vol[k]["r2"]), 2), "period": "2016–2025", "method": "МНК квартальные, Newey–West, без 2022Q1–2023Q1",
              "note": ("Реальная девальвация (с лагом 2 кв.) на реальный " + {"EXP": "экспорт", "IMP": "импорт"}[k] +
                       ": незначима — объёмы задают урожай, порты и война; курс меняет гривневую стоимость. Не используется в формулах")
              if v == "RDEP" else ""}
             for k in ("EXP", "IMP") for v in vol[k]["coef"] if v != "const"])
Q_FIRST = 217  # after B1 section 7a (204-216)
qrow = {(r["eq"], r["var"]): Q_FIRST + i for i, r in enumerate(qcoefs)}
QK = lambda eq, v: f"Коэффициенты!$E${qrow[(eq, v)]}"
out[f"Коэффициенты!A{Q_FIRST}:L{Q_FIRST + len(qcoefs) - 1}"] = [
    [f"{r['eq']}_{r['var']}", "B5", r["eq"], r["var"], r["coef"], "" if r["se"] is None else r["se"],
     "" if not r["se"] else round(r["coef"] / r["se"], 1), r["period"], r["method"], "" if r["r2"] is None else r["r2"],
     "2026-10-26", r["note"]] for r in qcoefs]

EUR_SC = SL.EURUSD  # Сценарии: EUR/USD by scenario, active columns L:N
R = QROW
year = lambda i: QS[i][:4]
pc = lambda i, k=1: QC[i - k]
FACT_TRADE, FACT_FX = 5, 6  # last quarter with facts: national accounts 2026Q2; rate and reserves 2026Q3
# quarters whose end-of-quarter reserves are anchored to an estimate from fresh monthly NBU data (since 2026-12-10):
# 2026Q4 = reserves on 1 Dec 2026 (56.41 bn USD, NBU) with December net ~0; other flows close the quarter
RES_EST = {"2026Q4": 56409}
# remittances, FDI and financing received: monthly NBU files (Perekaz_m, BOP_m) run a quarter ahead of the API
bop_m = pd.read_csv(EXT / "bop_fin_m.csv", index_col="month")
bop_q = bop_m.drop(columns="source").groupby(pd.PeriodIndex(bop_m.index, freq="M").asfreq("Q").strftime("%YQ%q")).sum(min_count=3)
FACT_BOP = max(i for i, q in enumerate(QS) if q in bop_q.index and bop_q.loc[q].notna().all())
FACT_REM = max(i for i, q in enumerate(QS) if q in dq.index and pd.notna(dq.loc[q, "REM_TOT"]))
fdi_fact = lambda i: round(float(bop_q.loc[QS[i], "FDI_L"])) if i > FACT_TRADE else round(float(hq.loc[QS[i], "FDI_L_USD"]))
# exports and imports: the last quarter with all three months in the history (BOP_m file runs ahead of the API)
FACT_EXPIMP = max(i for i, ok in enumerate(hq.reindex(QS)[["EXP_USD", "IMP_USD"]].notna().all(axis=1)) if ok)
rem_g = dq["REM_TOT"] / dq["REM_TOT"].shift(4) * 100 - 100
hist_g = rem_g.loc["2019Q1":"2026Q2"].dropna()
off_sh = float(dq.loc["2025Q3":"2026Q2", "REM_OFF"].sum() / dq.loc["2025Q3":"2026Q2", "REM_TOT"].sum())
res_prev = {q: float(hq["RES_USD"].shift().loc[q]) for q in QS[:6]}
flows = lambda q: float(hq.loc[q, "EXP_USD"] - hq.loc[q, "IMP_USD"] + dq.loc[q, "REM_TOT"] + hq.loc[q, "FDI_L_USD"] + hq.loc[q, "FIN_RECEIVED_USD"])
other_hist = {q: round(float(hq.loc[q, "RES_USD"]) - res_prev[q] - flows(q)) for q in QS[:6]}
nm = lambda v, d=2: f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def line(code, name, eq, f, note=""):
    return [code, name, eq] + [f(i, c) for i, c in enumerate(QC)] + [note]


fxdep = hq["FX_AVG"] / hq["FX_AVG"].shift() * 100 - 100
hdr = lambda: ["Код", "Показатель", "Уравнение / единицы"] + QS + ["Комментарий"]
sec = [[] for _ in range(R["NOTE7"] - 42)]
put = lambda code, row: sec.__setitem__(R[code] - 43, row)
put("T4", ["4. Курс по кварталам (UAH/USD и EUR/USD)"])
put("H4", hdr())
put("FXQ_RULE", line("FXQ_RULE", "Девальвация гривны по правилу", "% к прошлому кварталу: ((1 + ИПЦ прошлого года − инфляция еврозоны "
                     "+ 3 × нехватка резервов ниже 5 мес. + 2 × сжатие импорта прошлого года)^(1/4) − 1)",
                     lambda i, c: round(float(fxdep.loc[QS[i]]), 2) if i <= FACT_FX else (
                     f"=((1+({PY[year(i)]}$19-{YC[year(i)]}$18+{C('FX','RES')}*MAX(0;{C('FX','MONTHS')}-{PY[year(i)]}$35)"
                     f"+Коэффициенты!$E${BOP_ROW['FX_CRISIS']}*{PY[year(i)]}$37)/100)^(1/4)-1)*100"),
                     "до 2026Q3 — факт; дальше правило, как в годовом разделе 3: инфляция и резервы с лагом в год"))
put("FXQ_AVG", line("FXQ_AVG", "Курс UAH/USD, средний", "грн за 1 USD; Ключевые_кв строка 12", lambda i, c: f"=Ключевые_кв!{AC[QS[i]]}12",
                    f"прогноз в Ключевые_кв = ориентир Сценарии строка {SL.FX_Q}, иначе прошлый квартал × (1 + правило)"))
put("FXQ_EOP", line("FXQ_EOP", "Курс UAH/USD, конец квартала", "средний × (средний / прошлый средний)^0,5",
                    lambda i, c: f"=Ключевые_кв!{AC[QS[i]]}13" if i <= 7 else f"={c}{R['FXQ_AVG']}*({c}{R['FXQ_AVG']}/{pc(i)}{R['FXQ_AVG']})^0,5",
                    "до 2026Q4 — Ключевые_кв (факт и введённое значение); дальше идёт в Ключевые_кв строка 13"))
put("EURUSD", line("EURUSD", "Курс EUR/USD, средний", f"факт — лист Dollar; прогноз — Сценарии строка {EUR_SC}",
                   lambda i, c: round(float(dq.loc[QS[i], "EURUSD"]), 4) if i <= FACT_FX else f"=Сценарии!{dict(zip('EFG', 'LMN'))[YC[year(i)]]}{EUR_SC}",
                   "месячные курсы НБУ на конец месяца"))
put("EURUSD_G", line("EURUSD_G", "Рост EUR/USD", "% г/г", lambda i, c: "" if i < 4 else f"=({c}{R['EURUSD']}/{pc(i, 4)}{R['EURUSD']}-1)*100"))
put("EURUAH", line("EURUAH", "Курс UAH/EUR, средний", "UAH/USD × EUR/USD", lambda i, c: f"={c}{R['FXQ_AVG']}*{c}{R['EURUSD']}"))
put("T5", ["5. Торговля, переводы и резервы по кварталам, млн USD"])
put("H5", hdr())
# exports by quarter follow the ports inside the year: the 2023–2025 seasonal share tilted by the quarter's port capacity
# over the year's average (Б1_Производство row 116), normalised to sum to 1 over the year (Andrey, 28.10: ports closed in August)
B1Q = lambda i: col(47 + i)  # Б1_Производство: AV = 2025Q1
s_exp = {q: round(float(seas.loc[q, "EXP_USD"]), 3) for q in "1234"}


def seas_exp(i, c):
    if i < 4:
        return s_exp[QS[i][-1]]
    y0 = i - i % 4
    avg = f"AVERAGE(Б1_Производство!{B1Q(y0)}116:{B1Q(y0 + 3)}116)"
    tilt = lambda j: f"{nm(s_exp[QS[j][-1]], 3)}*(1+Коэффициенты!$E${STEEL_FIRST + 2}*(Б1_Производство!{B1Q(j)}116/{avg}-1))"
    return f"={tilt(i)}/({'+'.join(tilt(j) for j in range(y0, y0 + 4))})"


put("SEAS_EXP", line("SEAS_EXP", "Доля квартала в экспорте года", "среднее 2023–2025 × (1 + доля морского экспорта × (порты квартала / "
                     "среднее за год − 1)), сумма за год = 1", seas_exp, "порты: Б1_Производство строка 116"))
put("SEAS_IMP", line("SEAS_IMP", "Доля квартала в импорте года", "среднее 2023–2025", lambda i, c: round(float(seas.loc[QS[i][-1], "IMP_USD"]), 3)))
for code, src, arow, name in (("EXPQ", "EXP_USD", 24, "Экспорт товаров и услуг"), ("IMPQ", "IMP_USD", 26, "Импорт товаров и услуг")):
    sh = R["SEAS_EXP"] if code == "EXPQ" else R["SEAS_IMP"]
    if code == "IMPQ":  # 03.11.2026: the same quarter a year ago × real growth of B2 imports (closing item) × import prices
        put(code, line(code, name, "факт НБУ; дальше тот же квартал год назад × рост реального импорта B2 (строка 36, замыкающая "
                       "статья ВВП по расходам) × рост цен импорта года (строка 25)",
                       lambda i, c: round(float(hq.loc[QS[i], "IMP_USD"])) if i <= FACT_EXPIMP else
                       f"={pc(i, 4)}{R['IMPQ']}*Б2_Спрос!{B2Q[i]}36/Б2_Спрос!{B2Q[i - 4]}36*(1+${YC[year(i)]}$25/100)",
                       "идёт в Ключевые_кв (после сжатия, раздел 7)"))
        continue
    put(code, line(code, name, "факт; дальше год (раздел 2) × доля квартала; 2026 — остаток года после 1 полугодия "
                   "(факт 3 кв. меняет год, 4 кв. остаётся по модели)",
                   lambda i, c, src=src, arow=arow, sh=sh: round(float(hq.loc[QS[i], src])) if i <= FACT_EXPIMP else
                   (f"=($E${arow}-SUM($H${R[code]}:$I${R[code]}))*{c}{sh}/($J${sh}+$K${sh})" if year(i) == "2026" else f"={YC[year(i)]}${arow}*{c}{sh}"),
                   "идёт в Ключевые_кв"))
put("TBQ", line("TBQ", "Сальдо торговли", "экспорт − импорт", lambda i, c: f"={c}{R['EXPQ']}-{c}{R['IMPQ']}"))
put("EXPQ_UAH", line("EXPQ_UAH", "Экспорт в гривне", "млрд грн: USD × средний курс", lambda i, c: f"={c}{R['EXPQ']}*{c}{R['FXQ_AVG']}/1000"))
put("IMPQ_UAH", line("IMPQ_UAH", "Импорт в гривне", "млрд грн: USD × средний курс", lambda i, c: f"={c}{R['IMPQ']}*{c}{R['FXQ_AVG']}/1000",
                     "база НДС и пошлин на импорт"))
put("TB_FX", line("TB_FX", "Курсовой эффект в сальдо", "млрд грн: сальдо в USD × изменение курса за год",
                  lambda i, c: "" if i < 4 else f"={c}{R['TBQ']}*({c}{R['FXQ_AVG']}-{pc(i, 4)}{R['FXQ_AVG']})/1000",
                  "объёмы от курса не зависят (Коэффициенты FXVOL_, t < 1,5): девальвация меняет гривневую стоимость торговли"))
# migration shifts the level once: it is added back to last quarter's growth before the AR term, so it does not compound
mig = lambda c0, c1: f"{QK('REMQ','MIGR')}*SUM(Б4_Труд!{c0}14:{c1}14)/{QK('REMQ','STOCK')}*100"
put("REMQ_G", line("REMQ_G", "Рост частных переводов", f"% г/г: {nm(fit['coef']['REM_L'])} × прошлый квартал + {nm(fit['coef']['EUR'])} × рост EUR/USD "
                   "− возврат мигрантов за 4 квартала / украинцы за границей",
                   lambda i, c: round(float(rem_g.loc[QS[i]]), 1) if i < 4 else (f"=({c}{R['REMQ']}/{pc(i, 4)}{R['REMQ']}-1)*100" if i <= FACT_FX else
                   f"={QK('REMQ','REM_L')}*({pc(i)}{R['REMQ_G']}+{mig(pc(i, 4), pc(i))})+{QK('REMQ','EUR')}*{c}{R['EURUSD_G']}"
                   f"-{mig(pc(i, 3), c)}"),
                   f"R² {nm(fit['r2'])}; миграция — Б4_Труд строка 14 (+ = возврат)"))
put("REMQ", line("REMQ", "Частные переводы в Украину", "оплата труда + трансферты; прошлый год × (1 + рост)",
                 lambda i, c: round(float(dq.loc[QS[i], "REM_TOT"])) if i <= FACT_REM else
                 f"={pc(i, 4)}{R['REMQ']}*(1+{c}{R['REMQ_G']}/100)",
                 f"факт НБУ Perekaz_m по {QS[FACT_REM]} (лист Dollar до 2026-08)"))
put("REMQ_OFF", line("REMQ_OFF", "  через официальные каналы", f"доля 2025Q3–2026Q2: {nm(off_sh * 100, 1)}%",
                     lambda i, c: round(float(dq.loc[QS[i], "REM_OFF"])) if i <= FACT_REM else f"={c}{R['REMQ']}*{nm(off_sh, 3).replace('−', '-')}",
                     "банки и платёжные системы"))
put("REMQ_INF", line("REMQ_INF", "  через неформальные каналы", "переводы − официальные",
                     lambda i, c: round(float(dq.loc[QS[i], "REM_INF"])) if i <= FACT_REM else f"={c}{R['REMQ']}-{c}{R['REMQ_OFF']}",
                     "оценка НБУ (наличные через границу и т. п.)"))
put("FDIQ", line("FDIQ", "Прямые инвестиции (чистые обязательства)", "факт НБУ BOP_m; остаток 2026 — среднее фактических кварталов года; дальше год (раздел 2) / 4",
                 lambda i, c: fdi_fact(i) if i <= FACT_BOP else
                 (f"=AVERAGE($H${R['FDIQ']}:{pc(i)}{R['FDIQ']})" if year(i) == "2026" else f"={YC[year(i)]}$29/4")))
put("OTHERQ", line("OTHERQ", "Прочие потоки", f"Коэффициенты BOP_OTHER / 4 ({nm(-2000 / 4, 0)}, с 10.12.2026; было −2250); факт и 2026Q4 — остаток по изменению резервов (2026Q4: ЗВР на 1.12.2026 = 56,4 млрд, декабрь ≈ 0)",
                   lambda i, c: other_hist[QS[i]] if i <= FACT_TRADE else
                   (f"=({c}{R['RESQ']}-{pc(i)}{R['RESQ']}-{c}{R['RES_REVAL']})-{c}{R['TBQ']}-{c}{R['REMQ']}-{c}{R['FDIQ']}-{c}{R['FINQ']}"
                    if i <= min(FACT_BOP, FACT_FX) or QS[i] in RES_EST else f"={C('BOP','OTHER')}/4"),
                   "факт: остаток по изменению резервов (все потоки и резервы известны)"))
put("FINQ", line("FINQ", "Получено внешнего финансирования", f"Ключевые_кв строка 29 (транши Сценарии строки {SL.FIN_Q}–{SL.FIN_Q + 6})",
                 lambda i, c: f"=Ключевые_кв!{AC[QS[i]]}29"))
put("NEEDQ", line("NEEDQ", "Потребность во внешнем финансировании", "−(сальдо + переводы + ПИИ + прочие)",
                  lambda i, c: f"=-({c}{R['TBQ']}+{c}{R['REMQ']}+{c}{R['FDIQ']}+{c}{R['OTHERQ']})", "идёт в Ключевые_кв строка 28"))
put("GAPQ", line("GAPQ", "Разрыв (потребность − получено)", "> 0: покрывается резервами", lambda i, c: f"={c}{R['NEEDQ']}-{c}{R['FINQ']}"))
put("RES_REVAL", line("RES_REVAL", "Переоценка резервов (евро)", "резервы прошлого квартала × доля евро × изменение EUR/USD",
                      lambda i, c: "" if i == 0 else f"={pc(i)}{R['RESQ']}*{QK('RESQ','EUR_SH')}*({c}{R['EURUSD']}/{pc(i)}{R['EURUSD']}-1)",
                      "Коэффициенты RESQ_EUR_SH — оценка"))
put("RESQ", line("RESQ", "Международные резервы, конец квартала", "до закрытия + доп. финансирование + сжатие импорта",
                 lambda i, c: f"=Ключевые_кв!{AC[QS[i]]}24" if i <= FACT_FX or QS[i] in RES_EST else f"={c}{R['RES_PRE']}+{c}{R['EXTRA_FIN']}+{c}{R['IMP_CUT']}",
                 "до 2026Q3 — факт; дальше раздел 7 (не ниже порога); идёт в Ключевые_кв строка 24"))
put("RESQ_M", line("RESQ_M", "Резервы, месяцев импорта", "резервы / импорт 4 кварталов × 12",
                   lambda i, c: "" if i < 3 else f"={c}{R['RESQ']}/SUM({pc(i, 3)}{R['IMPQ']}:{c}{R['IMPQ']})*12"))
put("RES_CHK", line("RES_CHK", "Проверка: резервы", "не ниже 3 месяцев импорта",
                    lambda i, c: "" if i < FACT_FX else f"=IF({c}{R['RESQ_M']}<3;\"ВНИМАНИЕ: резервы ниже 3 месяцев импорта\";\"OK\")"))
lo, hi = round(float(hist_g.min()), 1), round(float(hist_g.max()), 1)
put("REM_CHK", line("REM_CHK", "Проверка: переводы против истории", f"рост г/г 2019–2026 от {nm(lo, 1)} до {nm(hi, 1)}%",
                    lambda i, c: "" if i <= FACT_FX else f"=IF(OR({c}{R['REMQ_G']}<{nm(lo, 1).replace('−', '-')};{c}{R['REMQ_G']}>{nm(hi, 1)});"
                    f"\"ВНИМАНИЕ: переводы вне истории\";\"OK\")"))
put("T6", ["6. Курсовые переоценки валютного госдолга"])
put("H6", hdr())
B6Y = {"2026": "D", "2027": "E", "2028": "F"}
put("DEBT_START", line("DEBT_START", "Валютный госдолг на начало года", "млрд USD, Б6_Бюджет строка 43 прошлого года",
                       lambda i, c: "" if i < 4 else f"=Б6_Бюджет!{B6Y[year(i)]}43"))
put("DEBT_REVAL_USD", line("DEBT_REVAL_USD", "Переоценка долга в USD (евро)", "млрд USD: долг × доля евро × изменение EUR/USD",
                           lambda i, c: "" if i < 4 else f"={c}{R['DEBT_START']}*{QK('DEBTQ','EUR_SH')}*({c}{R['EURUSD']}/{pc(i)}{R['EURUSD']}-1)",
                           "сумма за год идёт в Б6_Бюджет строка 43"))
put("DEBT_REVAL_UAH", line("DEBT_REVAL_UAH", "Переоценка долга в гривне", "млрд грн: долг × изменение курса конца квартала + евро × курс",
                           lambda i, c: "" if i < 4 else f"={c}{R['DEBT_START']}*({c}{R['FXQ_EOP']}-{pc(i)}{R['FXQ_EOP']})+{c}{R['DEBT_REVAL_USD']}*{c}{R['FXQ_EOP']}",
                           "рост долга без новых займов"))
put("DEBT_REVAL_GDP", line("DEBT_REVAL_GDP", "Переоценка долга, % ВВП года", "переоценка / номинальный ВВП года",
                           lambda i, c: "" if i < 4 else f"={c}{R['DEBT_REVAL_UAH']}*1000/SUM(Ключевые_кв!{AC[year(i) + 'Q1']}8:{AC[year(i) + 'Q4']}8)*100"))
put("NOTE6", ["Как читать: девальвация на 1 грн за доллар увеличивает валютный долг в гривне на величину долга в млрд USD (в млрд грн). Рост евро к доллару "
              "увеличивает долг в долларах (кредиты ЕС в евро) и резервы (часть резервов в евро). Доли евро — оценки Claude в Коэффициенты."])
# Section 7: closing the balance of payments (2026-10-28, Andrey agreed the plan). Reserves cannot fall below the floor
# (Коэффициенты BOP_FLOOR_M months of imports). A shortfall is covered first by extra financing up to what partners are ready
# to give (Сценарии rows XF..XF+3), the rest by a forced cut of imports; the cut devalues the hryvnia next year (section 4).
SC_Q = lambda i: chr(ord("D") + i - 6)  # Сценарии quarterly block: D = 2026Q3
act = lambda i: f"Сценарии!{SC_Q(i)}{XF + 3}"
closing = lambda f: (lambda i, c: "" if i <= FACT_FX else f(i, c))
put("T7", ["7. Закрытие платёжного баланса: резервы не ниже порога"])
put("H7", hdr())
put("RES_PRE", line("RES_PRE", "Резервы до закрытия", "прошлый квартал − разрыв + переоценка",
                    closing(lambda i, c: f"={pc(i)}{R['RESQ']}-{c}{R['GAPQ']}+{c}{R['RES_REVAL']}"), "как считались резервы до 28.10.2026"))
put("RES_FLOOR", line("RES_FLOOR", "Порог резервов", "Коэффициенты BOP_FLOOR_M × импорт 4 кварталов / 12",
                      closing(lambda i, c: f"=Коэффициенты!$E${BOP_ROW['FLOOR_M']}*SUM({pc(i, 3)}{R['IMPQ']}:{c}{R['IMPQ']})/12"),
                      "ниже — НБУ не удержит курс (критерий МВФ: 3 месяца импорта)"))
put("RES_NEED", line("RES_NEED", "Не хватает до порога", "MAX(0; порог − резервы до закрытия)",
                     closing(lambda i, c: f"=MAX(0;{c}{R['RES_FLOOR']}-{c}{R['RES_PRE']})")))
put("EXTRA_AV", line("EXTRA_AV", "Партнёры готовы дать дополнительно", f"млн USD за квартал, Сценарии строки {XF}–{XF + 3}",
                     closing(lambda i, c: f"={act(i)}"), "МВФ (расширение программы), ЕС, двусторонние кредиты"))
put("EXTRA_FIN", line("EXTRA_FIN", "Дополнительное финансирование", "MIN(не хватает; готовы дать)",
                      closing(lambda i, c: f"=MIN({c}{R['RES_NEED']};{c}{R['EXTRA_AV']})")))
put("IMP_CUT", line("IMP_CUT", "Вынужденное сжатие импорта", "не хватает − доп. финансирование, млн USD",
                    closing(lambda i, c: f"={c}{R['RES_NEED']}-{c}{R['EXTRA_FIN']}"),
                    "импорт в Ключевые_кв строка 22 — после сжатия; потребность в финансировании — до"))
put("IMP_CUT_SH", line("IMP_CUT_SH", "Сжатие импорта", "% импорта квартала",
                       closing(lambda i, c: f"={c}{R['IMP_CUT']}/{c}{R['IMPQ']}*100")))
put("BOP_CHK", line("BOP_CHK", "Проверка: платёжный баланс", "OK — резервы держатся сами; иначе чем закрыт разрыв",
                    closing(lambda i, c: f"=IF({c}{R['IMP_CUT']}>0;\"ВНИМАНИЕ: импорт сжат на \"&ROUND({c}{R['IMP_CUT_SH']};1)&\"% — девальвация\";"
                                         f"IF({c}{R['EXTRA_FIN']}>0;\"ВНИМАНИЕ: нужно доп. финансирование \"&ROUND({c}{R['EXTRA_FIN']}/1000;1)&\" млрд USD\";\"OK\"))")))
put("NOTE7", ["Как читать: резервы не уходят ниже порога. Если денег не хватает, сначала берётся дополнительное финансирование (сколько готовы "
              "дать партнёры по сценарию), остальное — сжатие импорта: валюты нет, импортёры не могут купить. Сжатие импорта даёт девальвацию "
              "следующего года (2 п.п. на 1% импорта, оценка Claude по 2014–2015). Обратная связь на потребление и инвестиции в том же году не "
              "считается (иначе круговая ссылка): это узкое место показано проверкой."])
out[f"Б5_Внешний_сектор!A43:T{R['NOTE7']}"] = sec

# EUR/USD by scenario (Сценарии rows EUR_SC - 3 .. EUR_SC): written only without --coefs
EUR = {"Base": [1.15, 1.15, 1.15], "Pess": [1.15, 1.10, 1.08], "Opt": [1.15, 1.18, 1.20]}
# the annual Сценарии rows are typed in the annual table since 2026-10-29 (labels: scenarios_quarterly_payload)

# Ключевые_кв forecast links (columns BB:BK = B5 J:S)
fq = {q: QC[i] for i, q in enumerate(QS)}
out["Ключевые_кв!BD13:BK13"] = [[f"=Б5_Внешний_сектор!{fq[q]}{R['FXQ_EOP']}" for q in QS[8:]]]
out["Ключевые_кв!BB21:BK21"] = [[f"=Б5_Внешний_сектор!{fq[q]}{R['EXPQ']}" for q in QS[6:]]]
out["Ключевые_кв!BB22:BK22"] = [[f"=Б5_Внешний_сектор!{fq[q]}{R['IMPQ']}" + ("" if i <= FACT_FX else f"-Б5_Внешний_сектор!{fq[q]}{R['IMP_CUT']}")
                            for i, q in enumerate(QS) if i >= 6]]
out["Ключевые_кв!BC24:BK24"] = [[RES_EST[q] if q in RES_EST else f"=Б5_Внешний_сектор!{fq[q]}{R['RESQ']}" for q in QS[7:]]]
out["Ключевые_кв!AV28:BK28"] = [[f"=Б5_Внешний_сектор!{fq[q]}{R['NEEDQ']}" for q in QS]]
if "--coefs" in sys.argv:
    out = {k: v for k, v in out.items() if not k.startswith("Сценарии")}

look = lambda c, r: f"INDEX(Б5_Внешний_сектор!$E${r}:$G${r};MATCH({c}$2;Б5_Внешний_сектор!$E$10:$G$10;0))"
gr = lambda c, r: f"INDEX(Б5_Внешний_сектор!$E${r}:$G${r};MATCH({c}$2;Б5_Внешний_сектор!$E$10:$G$10;0))/INDEX(Б5_Внешний_сектор!$D${r}:$F${r};MATCH({c}$2;Б5_Внешний_сектор!$E$10:$G$10;0))"
out["Б3_Цены!F11:G11"] = [["=Б5_Внешний_сектор!F40", "=Б5_Внешний_сектор!G40"]]
out["Б3_Цены!H11"] = [["2026: курс из Ключевые_кв. 2027–2028 — из Б5_Внешний_сектор (инфляционный разрыв и резервы)"]]
out["Проверки!A23:C24"] = [["Резервы, месяцев импорта", "Резервы / импорт × 12; не ниже порога", 3], ["  статус"]]
# the reserves stay at the floor now, so the strain shows here: imports nobody can pay for (section 7)
chk = lambda c, b: (f"=IF({c}40=\"\";\"нет данных\";IF({c}40<=$C$40;IF(Б5_Внешний_сектор!{b}36>0;\"OK: нужно доп. финансирование \"&"
                    f"ROUND(Б5_Внешний_сектор!{b}36/1000;1)&\" млрд USD\";\"OK\");\"ВНИМАНИЕ\"))")
out["Проверки!A40:Q41"] = [
    ["Платёжный баланс: вынужденное сжатие импорта", "% импорта года, который нечем оплатить: резервы на пороге, доп. финансирование "
     "исчерпано (Б5_Внешний_сектор строка 37); не выше порога", 0] + [""] * 11 + [f"=Б5_Внешний_сектор!{b}37" for b in "EFG"],
    ["  статус", "", ""] + [""] * 11 + [chk(c, b) for c, b in zip("OPQ", "EFG")]]
json.dump(out, sys.stdout, ensure_ascii=False)
