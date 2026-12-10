"""FINANCING sheet: external financing 2026Q4-2028Q4 by source, status and scenario, and the SCENARIOS links to it.

Since 2026-12-10 (Andrey: «обновить данные модели данными этого анализа в разрезе финансирования»):
SCENARIOS rows 83-85 (budget financing, B6) and 140-142 (partners' defence money through the balance of payments)
are formulas over the «Итого» rows of this sheet; amounts by source are typed here.

Output: JSON {range: 2D list}, formulas in ru_RU syntax (";" separators). Labels, statuses, notes and formulas only;
`--seed` adds the starting amounts of 10.12.2026 (typed inputs, write them once, never over Andrey's edits).
"""
import json
import sys

from macromodel import financing_layout as FL
from macromodel import scenario_layout as SL

Q = FL.QCOLS          # C..L = 2026Q3..2028Q4
FC = Q[1:]            # D..L: 2026Q4..2028Q4 are typed here; 2026Q3 is the BoP fact in SCENARIOS C83:C85

# source: (label, status, what it depends on)
SRC = {
    "Q4_2026": ("2026Q4: факт октября + оценка ноября–декабря (все источники)", "факт",
                "Октябрь 8,5 млрд (ПБ НБУ), ноябрь ~13,4 (€12,8 млрд ЕС, ВБ 0,45; резервы +7,3), декабрь ~6,0 — оценка. "
                "Включает оборонные деньги, поэтому оборона за 2026 ниже пустая."),
    "EU_USL_B": ("ЕС: Ukraine Support Loan, бюджетная часть (€20 млрд на 2027)", "вероятно",
                 "Решение ЕС по €45 млрд на 2027 отложено на вторую половину января 2027: Германия связывает с бюджетом ЕС "
                 "2028–2034, против Венгрия, Словакия, Чехия. €1 = 1,12 USD."),
    "UF": ("ЕС: Ukraine Facility", "подписано",
           "€2,52 млрд в 2027, последний платёж в 2028; транши после выполнения шагов Ukraine Plan."),
    "IMF": ("МВФ: программа EFF ($8,1 млрд до 2029)", "вероятно",
            "Соглашение на уровне персонала 6.12.2026 по 2–3 пересмотру (~1,6 млрд). Совет директоров ждёт гарантий, что "
            "дыра 2027 закрыта (МВФ: 32–34 млрд в 2027, ~17 в 2028)."),
    "WB": ("Всемирный банк + Япония", "вероятно",
           "Программа SPUR-2 до $6 млрд; японские деньги идут через ВБ; объём зависит от доноров-гарантов."),
    "ERA": ("ERA (кредиты G7 под доходы от активов РФ), остаток", "подписано",
            "Деньги распределены, остаток выплат в 2027. В таблице Андрея MacroStat (Help) ERA 2027 = 5,0 млрд, в модели 3,0."),
    "BILAT": ("Двусторонние доноры (Норвегия, Великобритания, Канада и др.), бюджет", "обещано",
              "Норвегия ~$9 млрд на 2027 (в основном оборона), Великобритания £7 млрд на 3 года, Канада. Подписанных "
              "соглашений на бюджет 2027 нет. В Оптимистичном здесь закрытие дыры силами G7."),
    "EU_NEW": ("ЕС: новый инструмент на 2028 (Ukraine Reserve в бюджете ЕС 2028–2034)", "нет договорённости",
               "Только предложение Еврокомиссии, до €100 млрд на 7 лет; нужно единогласие. Без него бюджет 2028 закрыт "
               "лишь на ~40%."),
    "EU_USL_D": ("ЕС: Ukraine Support Loan, оборонная часть, доля через ПБ (~75%)", "вероятно",
                 "То же решение ЕС (конец января 2027). База: €25 млрд × 1,12 × 0,75 ≈ 21 млрд; Песс: €15 млрд со 2 полугодия."),
    "DEF_OTHER": ("Прочие оборонные деньги партнёров через ПБ", "обещано",
                  "Норвегия, Великобритания, Германия: закупки у украинских заводов (датская модель). На 2028 договорённостей нет."),
}
SCEN_NOTE = {
    0: "База: решение ЕС в январе, деньги ЕС с февраля 2027; в 2028 нужен новый инструмент ЕС.",
    1: "Пессимистичный: решение ЕС только летом и в урезанном виде, МВФ задерживает транш, двусторонние на бюджет — ноль; "
       "в 2028 нового инструмента ЕС нет, приходит остаток USL.",
    2: "Оптимистичный: ЕС с января, G7 и двусторонние закрывают всю потребность Минфина 52,6 млрд; в 2028 новый инструмент ЕС.",
}

# starting amounts of 10.12.2026, mln USD, columns D..L (2026Q4, 2027Q1..Q4, 2028Q1..Q4); the sums equal
# the SCENARIOS inputs of PR #93 (budget rows 83-85, defence rows 140-142)
Z4 = [0] * 4
SEED = [
    {"Q4_2026": [27900] + Z4 + Z4,
     "EU_USL_B": [0, 3000, 6300, 6500, 6600] + Z4,
     "UF": [0, 0, 1600, 0, 1300, 0, 1700, 0, 0],
     "IMF": [0, 1600, 0, 700, 700] + [350] * 4,
     "WB": [0] + [1000] * 8,
     "ERA": [0] + [750] * 4 + Z4,
     "BILAT": [0, 750, 750, 750, 650] + [1000] * 4,
     "EU_NEW": [0] + Z4 + [4650, 2950, 4650, 4650],
     "EU_USL_D": [0, 3000, 6000, 6000, 6000] + Z4,
     "DEF_OTHER": [0] + Z4 + [1000] * 4},
    {"Q4_2026": [27900] + Z4 + Z4,
     "EU_USL_B": [0, 0, 0, 5600, 4100, 3000, 1300, 3000, 3000],
     "UF": [0, 0, 1400, 0, 1500, 0, 1700, 0, 0],
     "IMF": [0, 0, 0, 1600, 0] + Z4,
     "WB": [0] + [1000] * 8,
     "ERA": [0] + [750] * 4 + Z4,
     "BILAT": [0] + Z4 + [1000] * 4,
     "EU_NEW": [0] * 9,
     "EU_USL_D": [0, 0, 0, 6300, 6300] + [2000] * 4,
     "DEF_OTHER": [0] * 9},
    {"Q4_2026": [27900] + Z4 + Z4,
     "EU_USL_B": [0] + [5600] * 4 + Z4,
     "UF": [0, 0, 1500, 0, 1400, 0, 1700, 0, 0],
     "IMF": [0, 1600, 0, 700, 700] + [350] * 4,
     "WB": [0] + [1000] * 8,
     "ERA": [0] + [750] * 4 + Z4,
     "BILAT": [0, 2050, 5050, 5850, 4350] + Z4,
     "EU_NEW": [0] + Z4 + [5150, 3450, 5150, 5150],
     "EU_USL_D": [0] + [4200] * 4 + Z4,
     "DEF_OTHER": [0] * 9},
]
NEED_2027 = 52600  # Minfin 15.10.2026: budget need for external financing in 2027


def payload(seed: bool = False) -> dict:
    out = {}
    out["FINANCING!A1:A3"] = [
        ["Внешнее финансирование по источникам и статусам, млн USD (обновлено 10.12.2026)"],
        [f"Строки «Итого» идут в SCENARIOS: бюджет → строки {SL.FIN_Q}–{SL.FIN_Q + 2} (B6: гранты, займы, долг), оборона через "
         f"платёжный баланс → строки {SL.DEF_FIN_ROWS[0]}–{SL.DEF_FIN_ROWS[-1]} (только ПБ и резервы, вне бюджета). Суммы "
         f"меняются здесь, не в SCENARIOS. 2026Q3 — факт ПБ в SCENARIOS C{SL.FIN_Q}:C{SL.FIN_Q + 2}. Разбор — справка "
         "«Внешнее финансирование 2027–2028»."],
        ["Статусы: подписано — соглашение есть, деньги выделены; вероятно — решение готовится, остался последний шаг (Совет ЕС, "
         "совет МВФ); обещано — политическое обещание без соглашения; нет договорённости — только идея или предложение."]]
    out[f"FINANCING!A{FL.HEAD}:{FL.DEP}{FL.HEAD}"] = [["Источник", "Статус"] + FL.QUARTERS + ["2027", "2028", "От чего зависит"]]
    for s, b in enumerate(FL.BLOCKS):
        src_rows = [b[k] for k in FL.BUDGET + FL.DEFENCE]
        out[f"FINANCING!A{b['TITLE']}"] = [[f"{FL.SCEN[s]} — бюджет (→ SCENARIOS строка {SL.FIN_Q + s}). {SCEN_NOTE[s]}"]]
        out[f"FINANCING!A{b['DEF_TITLE']}"] = [[f"{FL.SCEN[s]} — оборона через платёжный баланс, вне бюджета "
                                                f"(→ SCENARIOS строка {SL.DEF_FIN_ROWS[s]})"]]
        for k in FL.BUDGET + FL.DEFENCE:
            r = b[k]
            lab, st, dep = SRC[k]
            out[f"FINANCING!A{r}:B{r}"] = [[lab, st]]
            out[f"FINANCING!{FL.Y2027}{r}:{FL.DEP}{r}"] = [[f"=SUM(E{r}:H{r})", f"=SUM(I{r}:L{r})", dep]]
            if seed:
                out[f"FINANCING!D{r}:L{r}"] = [SEED[s][k]]
        for key, keys, lab in (("BUDGET_SUM", FL.BUDGET, "Итого бюджет"), ("DEF_SUM", FL.DEFENCE, "Итого оборона через ПБ")):
            r, r0, r1 = b[key], b[keys[0]], b[keys[-1]]
            out[f"FINANCING!A{r}:{FL.Y2028}{r}"] = [[f"{lab} — {FL.SCEN[s]}", "", ""] + [f"=SUM({c}{r0}:{c}{r1})" for c in FC]
                                                   + [f"=SUM(E{r}:H{r})", f"=SUM(I{r}:L{r})"]]
        r0, r1 = min(src_rows), max(src_rows)
        for st, r in b["STAT"].items():
            out[f"FINANCING!A{r}:{FL.Y2028}{r}"] = [["По статусу (бюджет + оборона)", st] + [""] * 10
                                                   + [f"=SUMIFS({c}${r0}:{c}${r1};$B${r0}:$B${r1};$B{r})" for c in (FL.Y2027, FL.Y2028)]]
        n, g = b["NEED"], b["GAP"]
        out[f"FINANCING!A{n}:B{n}"] = [["Потребность бюджета во внешнем финансировании (Минфин 15.10.2026; 2028 — нет оценки)", ""]]
        if seed:
            out[f"FINANCING!{FL.Y2027}{n}"] = [[NEED_2027]]
        out[f"FINANCING!A{g}:{FL.DEP}{g}"] = [["Не покрыто источниками бюджета", ""] + [""] * 10 + [
            f"=IF({c}{n}=\"\";\"\";{c}{n}-{c}{b['BUDGET_SUM']})" for c in (FL.Y2027, FL.Y2028)] + [
            "В модели не покрытая часть закрывается резервами НБУ, а ниже порога — доп. помощью (SCENARIOS 74–77) и сжатием импорта (B5 раздел 7)."]]
    # SCENARIOS: budget and defence rows are sums of this sheet (2026Q3 budget stays the typed BoP fact)
    out[f"SCENARIOS!D{SL.FIN_Q}:L{SL.FIN_Q + 2}"] = [[f"=FINANCING!{c}{b['BUDGET_SUM']}" for c in FC] for b in FL.BLOCKS]
    r0 = SL.DEF_FIN_ROWS[0]
    out[f"SCENARIOS!E{r0}:L{SL.DEF_FIN_ROWS[-1]}"] = [[f"=FINANCING!{c}{b['DEF_SUM']}" for c in FC[1:]] for b in FL.BLOCKS]
    return out


if __name__ == "__main__":
    json.dump(payload(seed="--seed" in sys.argv), sys.stdout, ensure_ascii=False)
