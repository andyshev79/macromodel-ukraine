"""Текущий_квартал sheet (04.11.2026): the current quarter from Gosstat monthly indices, fading into the model equations.

1. Monthly indices as Gosstat prints them (% of the same month a year ago); an empty cell = not out yet,
   a month can be typed in by hand and the sheet picks it up.
2. Quarterly index, % y/y: mean of the months; months of the current quarter not out yet are estimated in section 1
   (level of the last month x normal seasonality, grey italic), an empty month = the last month (PPI: the last month
   of the quarter, as Ключевые_кв keeps it).
3. Bridges sector GVA y/y = a + b x index (OLS 2016-2025 without 2022) and the backtest with 1, 2, 3 months.
4. By sector: nowcast, model equation (annual growth + quarter correction of B1 section 8), level deviation
   (fades by rho a quarter), add-factor that Б1_Производство section 3 adds to the quarter growth, result in B1.
5. Gosstat flash GDP as a top-down check (ВНИМАНИЕ above 1 pp).
6. PPI by quarter for Ключевые_кв row 11: fact of the quarter, then the B3 annual growth + deviation x rho.

Output: JSON {range: 2D list}; --coefs is accepted (scripts/recalc.py) and changes nothing.
"""
import json
import sys

import pandas as pd

from macromodel import nowcast as N
from sheet.nowcast_layout import (AF_ROW, B1_ANNUAL, B1_CORR, B1_ROW, B_HDR, B_ROW, COEF_ROW, F_HDR, F_ROW, FC, FIRST_FC,
                                  INDS, M_HDR, M_ROW, MCOL, MONTHS, N_HDR, N_ROW, P_HDR, P_ROW, Q_HDR, Q_ROW, QCOL,
                                  PLATEAU, QUARTERS, SECTORS, col)

TODAY = "2026-11-04"
FLASH = {"2026Q3": -0.8}       # Gosstat estimate of real GDP, % y/y (flash -0.7 in 2026-11; preliminary -0.8 on 2026-12-10)
YEAR_GAP = 5   # pp: annual equation vs fact + nowcast of the year so far
PEACE_FLAG_ROW = 53   # Б2_Спрос PEACE_Q: 1 from the ceasefire quarter of the active scenario (sheet/b2_payload.py FLAG)
SECTOR_NAME = {"A": "Сельское хозяйство", "B": "Добыча", "C": "Переработка", "D": "Энергетика", "F": "Строительство",
               "G": "Торговля", "H": "Транспорт"}
SRC = {"AGRO": "Госстат, индекс сельхозпродукции", "IND_B": "Госстат, индекс промпроизводства",
       "IND_C": "Госстат, индекс промпроизводства", "IND_D": "Госстат, индекс промпроизводства",
       "IND_BCD": "Госстат, индекс промпроизводства (проверка)", "CONSTR": "Госстат, индекс строительной продукции",
       "RETAIL": "Госстат, оборот розничной торговли", "FREIGHT": "Госстат, грузооборот (наш расчёт г/г)",
       "PPI": "Госстат, ИЦП промышленности"}

Q0 = pd.Period("2015Q1", freq="Q")
b1c = lambda q: col(7 + (pd.Period(q, freq="Q") - Q0).n)       # Б1_Производство / Ключевые_кв: H = 2015Q1
q4 = lambda q: str(pd.Period(q, freq="Q") - 4)
qprev = lambda q: str(pd.Period(q, freq="Q") - 1)
E = lambda key: f"Коэффициенты!$E${COEF_ROW[key]}"
num = lambda x: f"{x:.2f}".replace(".", ",").replace("-", "−")

br = N.bridges()
bt = N.backtest()
rho_ppi = N.ppi_rho()
mt = N.monthly_table(MONTHS[0], MONTHS[-1])

out = {}
# Коэффициенты
coefs = []
for s in SECTORS:
    r = br[s]
    for v, val, note in (("a", r["a"], "константа моста"), ("b", r["b"], f"наклон моста к индексу {r['ind']}"),
                         ("rho", r["rho"], "затухание отклонения от уравнения за квартал: AR(1) роста г/г отрасли, "
                                           "пары кварталов без 2022, в пределах 0,3–0,9")):
        coefs.append([f"NC_{s}_{v}", "Текущий_квартал", f"GVA_{s}", v, round(val, 3), "", "", r["sample"] if v != "rho" else "2016–2025",
                      "МНК, квартальные г/г" if v != "rho" else "AR(1)", round(r["r2"], 2) if v != "rho" else "", TODAY,
                      f"Наукаст: {note}"])
coefs.append(["NC_PPI_rho", "Текущий_квартал", "PPI_YOY", "rho", round(rho_ppi, 3), "", "", "2016–2025", "AR(1)", "", TODAY,
              "Затухание отклонения ИЦП г/г от годового прогноза B3 за квартал: AR(1) ИЦП г/г (конец квартала), без 2022"])
SEAS = N.seasonal("B")
for k in range(1, 5):
    coefs.append([f"NC_B_s{k}", "Текущий_квартал", "GVA_B", f"s{k}", round(SEAS[k], 3), "", "", "2015–2025, без 2022", "средняя", "", TODAY,
                  f"Сезонность добычи: уровень {k}-го квартала / средний уровень года (реальная ВДС). Плато войны: "
                  "уровень прошлого квартала × s(квартал) / s(прошлый квартал)"])
out[f"Коэффициенты!A{COEF_ROW[('A', 'a')]}:L{COEF_ROW[('B', 's4')]}"] = coefs

# title
out["Текущий_квартал!A1:B2"] = [["Текущий_квартал — текущий квартал по месячным данным Госстата", ""],
                        ["Квартал без ВВП Госстата берёт отрасли из месячных индексов (мосты, раздел 3); отклонение от уравнения "
                         "модели затухает с ρ за квартал (раздел 4) и идёт в Б1_Производство поправкой роста. Новые месяцы: команда "
                         "«обнови месячные» или вписать индекс вручную в раздел 1. Флеш-оценка ВВП — проверка сверху (раздел 5).", ""]]

# 1. monthly
last = len(MONTHS) + 3
EST = {}   # indicator -> months filled by the estimate (grey italic on the sheet, nowcast_format.py)
sec1 = [["1. Месячные индексы, % к тому же месяцу прошлого года (как публикует Госстат; пустая клетка — месяц не вышел, "
         "можно вписать вручную). Серым курсивом — оценка месяцев текущего квартала, что ещё не вышли: уровень последнего "
         "месяца × обычная сезонность (медиана м/м 2016–2025 без 2022); заменяется фактом при обновлении"],
        ["Код", "Показатель", "Источник"] + [m.replace("-", " · ") for m in MONTHS] + ["Последний месяц"]]
for n in INDS:
    r = M_ROW[n]
    fill = N.quarter_fill(n)
    vals = ["" if pd.isna(v) else round(float(v) + 100, 1) for v in mt.loc[n]]
    for m, v in fill.items():
        vals[MONTHS.index(str(m))] = round(float(v) + 100, 1)
    pub = mt.loc[n].dropna().index[-1]
    sec1.append([n, N.NAMES[n].replace(", % г/г", ""), SRC[n]] + vals + [str(pub).replace("-", " · ")])
    if len(fill):
        EST[n] = [str(m) for m in fill.index]
out[f"Текущий_квартал!A{M_HDR - 1}:{col(last)}{M_HDR + len(INDS)}"] = sec1

# 2. quarterly
sec2 = [["2. Квартальный индекс, % г/г: среднее месяцев квартала (с оценкой не вышедших месяцев из раздела 1; если клетка "
         "пуста — последний вышедший месяц; ИЦП — последний месяц квартала, как в Ключевые_кв)"], ["Код", "Показатель", ""] + QUARTERS]
for n in INDS:
    r, line = M_ROW[n], [n, N.NAMES[n], ""]
    # one formula for every quarter (copies right): the quarter's three months sit 3 columns apart in section 1
    m = lambda j: f"OFFSET($D{r};0;3*(COLUMN()-4)+{j})"
    for q in QUARTERS:
        if n == "PPI":
            line.append(f'=LET(mon_a;{m(0)};mon_b;{m(1)};mon_c;{m(2)};IF(mon_a="";"";IF(mon_c<>"";mon_c;IF(mon_b<>"";mon_b;mon_a))-100))')
        else:
            line.append(f'=LET(mon_a;{m(0)};mon_b;{m(1)};mon_c;{m(2)};IF(mon_a="";"";AVERAGE(mon_a;IF(mon_b="";mon_a;mon_b);IF(mon_c="";IF(mon_b="";mon_a;mon_b);mon_c))-100))')
    sec2.append(line)
out[f"Текущий_квартал!A{Q_HDR - 1}:{QCOL[QUARTERS[-1]]}{Q_HDR + len(INDS)}"] = sec2

# 3. bridges and backtest
sec3 = [["3. Мосты: рост ВДС отрасли, % г/г = a + b × квартальный индекс; бэктест — ошибка (RMSE, п.п.) при 1, 2, 3 вышедших "
         "месяцах против наивного прогноза (рост прошлого квартала)"],
        ["Код", "Отрасль", "Индекс", "a", "b", "R²", "n", "Период", "RMSE 1 мес.", "RMSE 2 мес.", "RMSE 3 мес.",
         "RMSE наивный", "ρ"]]
for s in SECTORS:
    r, t = br[s], bt.loc[s]
    sec3.append([f"GVA_{s}", SECTOR_NAME[s], N.NAMES[r["ind"]], f"={E((s, 'a'))}", f"={E((s, 'b'))}", round(r["r2"], 2), r["n"],
                 r["sample"], round(t["m1"], 1), round(t["m2"], 1), round(t["m3"], 1), round(t["naive"], 1), f"={E((s, 'rho'))}"])
sec3.append(["Как читать: уже 1 месяц квартала даёт ошибку меньше наивного прогноза во всех отраслях; 3 месяца — лучшее, что "
             "есть до ВВП Госстата. Слабые мосты: сельское хозяйство (месячный индекс почти не видит урожай до осени) и "
             "транспорт (т·км ж/д и авто не покрывают трубопроводы, склады, почту, пассажиров)."])
out[f"Текущий_квартал!A{B_HDR - 1}:M{B_HDR + len(SECTORS) + 1}"] = sec3

# 4. nowcast and fade
fc0 = QCOL[FC[0]]
sec4 = [["4. Наукаст и затухание: квартал с месячными данными растёт как наукаст; дальше отклонение роста от уравнения × ρ за квартал. "
         "Поправка идёт в Б1_Производство раздел 3 (рост квартала = годовой рост + поправка квартала + поправка наукаста)"],
        ["Код", "Показатель", "Единицы"] + QUARTERS + ["Проверка года"]]
ytd_q = [q for q in QUARTERS if q[:4] == FIRST_FC[:4] and q <= FIRST_FC]
for s in SECTORS:
    R, ind = N_ROW[s], br[s]["ind"]
    nc = [f"NC_{s}", f"{SECTOR_NAME[s]}: наукаст по мосту", "% г/г"]
    eq = [f"EQ_{s}", f"{SECTOR_NAME[s]}: уравнение модели (год + поправка квартала)", "% г/г"]
    dv = [f"DEV_{s}", f"{SECTOR_NAME[s]}: доля отклонения, что ещё осталась (×ρ за квартал)", "доля"]
    af = [f"AF_{s}", f"{SECTOR_NAME[s]}: поправка наукаста в Б1_Производство", "п.п. к росту г/г"]
    rs = [f"RES_{s}", f"{SECTOR_NAME[s]}: итог в Б1_Производство", "% г/г"]
    for q in QUARTERS:
        c = QCOL[q]
        rs.append(f"=Б1_Производство!{b1c(q)}{B1_ROW[s]}/Б1_Производство!{b1c(q4(q))}{B1_ROW[s]}*100-100")
        if q < FIRST_FC:
            nc.append(""), eq.append(""), dv.append(""), af.append("")
            continue
        nc.append(f'=IF({c}{Q_ROW[ind]}="";"";{E((s, "a"))}+{E((s, "b"))}*{c}{Q_ROW[ind]})')
        corr = f"+Б1_Производство!{b1c(q)}{B1_CORR[s]}" if s in B1_CORR else ""
        eq.append(f"=INDEX(Б1_Производство!$E${B1_ANNUAL[s]}:$G${B1_ANNUAL[s]};MATCH(VALUE(LEFT({c}${N_HDR};4));Б1_Производство!$E$18:$G$18;0)){corr}")
        # growth gap fades: the equation sets growth rates, the fact sets the level of the nowcast quarter
        nc_, af_ = f"{c}{R['NC']}", f"{c}{R['AF']}"
        if q == FIRST_FC:
            dv.append(f'=IF({nc_}<>"";1;0)')
            af.append(f'=IF({nc_}<>"";{nc_}-{c}{R["EQ"]};0)')
        elif s in PLATEAU:
            # war plateau (Andrey 04.11.2026): while the war lasts (Б2_Спрос PEACE_Q = 0) the level stays at the previous
            # quarter's and moves only with the seasonality, so the y/y fall stops once the base effect is gone; after the
            # ceasefire the gap to the equation fades by rho. Mining is not split (energy and non-energy extraction mixed)
            p, war = QCOL[qprev(q)], f"Б2_Спрос!{b1c(q)}{PEACE_FLAG_ROW}=0"
            sk = lambda cc: f"INDEX({E((s, 's1'))}:$E${COEF_ROW[(s, 's4')]};VALUE(RIGHT({cc}${N_HDR};1)))"
            plateau = (f"Б1_Производство!{b1c(qprev(q))}{B1_ROW[s]}*{sk(c)}/{sk(p)}/Б1_Производство!{b1c(q4(q))}{B1_ROW[s]}*100-100")
            dv.append(f'=IF({nc_}<>"";1;IF({war};{p}{R["DEV"]};{p}{R["DEV"]}*{E((s, "rho"))}))')
            af.append(f'=IF({nc_}<>"";{nc_}-{c}{R["EQ"]};IF({war};{plateau}-{c}{R["EQ"]};{p}{R["AF"]}*{E((s, "rho"))}))')
        else:
            p = QCOL[qprev(q)]
            dv.append(f'=IF({nc_}<>"";1;{p}{R["DEV"]}*{E((s, "rho"))})')
            af.append(f'=IF({nc_}<>"";{nc_}-{c}{R["EQ"]};{p}{R["AF"]}*{E((s, "rho"))})')
    ytd = (f"(SUM(Б1_Производство!{b1c(ytd_q[0])}{B1_ROW[s]}:{b1c(ytd_q[-1])}{B1_ROW[s]})/"
           f"SUM(Б1_Производство!{b1c(q4(ytd_q[0]))}{B1_ROW[s]}:{b1c(q4(ytd_q[-1]))}{B1_ROW[s]})*100-100)")
    eqy = f"Б1_Производство!E{B1_ANNUAL[s]}"
    nc.append(f'=IF(ABS({ytd}-{eqy})>{YEAR_GAP};"ВНИМАНИЕ: уравнение {FIRST_FC[:4]} "&FIXED({eqy};1)&"%, факт и наукаст '
              f'{len(ytd_q) * 3} мес. "&FIXED({ytd};1)&"%: годовой драйвер расходится с данными";"OK: уравнение {FIRST_FC[:4]} '
              f'"&FIXED({eqy};1)&"%, факт и наукаст {len(ytd_q) * 3} мес. "&FIXED({ytd};1)&"%")')
    sec4 += [nc, eq, dv, af, rs, [""]]
sec4.pop()
out[f"Текущий_квартал!A{N_HDR - 1}:T{N_ROW[SECTORS[-1]]['RES']}"] = sec4

# 5. flash GDP
mdl = ["GDP_REAL_P", "ВВП модели (Б1_Производство, по производству)", "% г/г"]
fl = ["GDP_FLASH", "Оценка Госстата (экспресс, затем предварительная)", "% г/г, ввод"]
df = ["GDP_DIFF", "Модель − оценка Госстата", "п.п."]
fg = ["GDP_FLAG", "Проверка: разница не больше 1 п.п.", ""]
for q in QUARTERS:
    c = QCOL[q]
    mdl.append(f"=Б1_Производство!{b1c(q)}47/Б1_Производство!{b1c(q4(q))}47*100-100")
    fl.append(FLASH.get(q, ""))
    df.append(f'=IF({c}{F_ROW["FLASH"]}="";"";{c}{F_ROW["MODEL"]}-{c}{F_ROW["FLASH"]})')
    fg.append(f'=IF({c}{F_ROW["FLASH"]}="";"";IF(ABS({c}{F_ROW["DIFF"]})>1;"ВНИМАНИЕ";"OK"))')
out[f"Текущий_квартал!A{F_HDR - 1}:{QCOL[QUARTERS[-1]]}{F_ROW['FLAG']}"] = [
    ["5. Оценка ВВП Госстата — проверка сверху. Когда вышла предварительная оценка, она вводится в Сценарии строку 89 и идёт в модель (Б1_Производство сходится к ней через рыночные услуги), разница тогда 0; 2026Q3: экспресс −0,7, предварительная −0,8 (10.12.2026)"],
    ["Код", "Показатель", "Единицы"] + QUARTERS, mdl, fl, df, fg]

# 6. PPI by quarter
fa = ["PPI_FACT", "ИЦП, факт (последний вышедший месяц квартала)", "% г/г"]
b3 = ["PPI_B3", "ИЦП, годовой прогноз Б3_Цены", "% г/г"]
us = ["PPI_YOY", "ИЦП в Ключевые_кв строка 11", "% г/г"]
for q in QUARTERS:
    c = QCOL[q]
    fa.append(f"={c}{Q_ROW['PPI']}")
    if q < FIRST_FC:
        b3.append(""), us.append(f"=Ключевые_кв!{b1c(q)}11")
        continue
    b3.append(f"=INDEX(Б3_Цены!$E$21:$G$21;MATCH(VALUE(LEFT({c}${P_HDR};4));Б3_Цены!$E$10:$G$10;0))")
    p = QCOL[qprev(q)]
    base = f"{p}{P_ROW['USED']}" if q == FIRST_FC else f"({p}{P_ROW['USED']}-{p}{P_ROW['B3']})"
    dev = f"({base}-{c}{P_ROW['B3']})" if q == FIRST_FC else base
    us.append(f'=IF({c}{P_ROW["FACT"]}<>"";{c}{P_ROW["FACT"]};{c}{P_ROW["B3"]}+{dev}*{E(("PPI", "rho"))})')
out[f"Текущий_квартал!A{P_HDR - 1}:{QCOL[QUARTERS[-1]]}{P_ROW['USED']}"] = [
    ["6. ИЦП по кварталам: факт квартала, дальше годовой прогноз B3 + отклонение × ρ за квартал"],
    ["Код", "Показатель", "Единицы"] + QUARTERS, fa, b3, us]
out[f"Ключевые_кв!{b1c(FC[0])}11:{b1c(FC[-1])}11"] = [[f"=Текущий_квартал!{QCOL[q]}{P_ROW['USED']}" for q in FC]]

if __name__ == "__main__":
    json.dump(out, sys.stdout, ensure_ascii=False)
