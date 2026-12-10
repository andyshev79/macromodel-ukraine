"""Gosstat GDP estimate for a quarter enters the model as a fact (10.12.2026)."""
import json
import subprocess
import sys


def payload(name):
    out = subprocess.run([sys.executable, f"sheet/{name}.py"], capture_output=True, text=True, check=True,
                         env={"PYTHONPATH": ".", "PATH": ""}).stdout
    return json.loads(out)


def test_scenarios_q3_estimate():
    from macromodel import scenario_layout as SL
    d = payload("scenarios_q_payload")
    rows = d[f"Сценарии!A{SL.Q_FIN}:L{SL.NOM_Q}"]
    assert rows[SL.GDP_Q - SL.Q_FIN][2] == -0.8
    assert rows[SL.NOM_Q - SL.Q_FIN][2] == 2670.7


def test_anchors_nominal_and_b1_closure():
    b3 = payload("b3_payload")["Ключевые_кв!BB8:BK8"][0]
    assert len(b3) == 10 and "Сценарии!$C$93:$L$93" in b3[0] and "BB9/AX9" in b3[1]
    b1 = payload("b1_payload")["Б1_Производство!A32:BK47"]
    ot = [r for r in b1 if r and r[0] == "GVA_OT_MKT"][0]
    assert "AY47*(1+INDEX(Сценарии!$C$89:$L$89" in ot[54] and "-SUM(BC35:BC44)-SUM(BC46:BC46)" in ot[54]


def test_q3_sector_facts_from_gosstat():
    b1 = payload("b1_payload")["Б1_Производство!A32:BK47"]
    row = {r[0]: r for r in b1 if r}
    assert row["GVA_D"][53] == "=AX38*(1+(-12,5)/100)"
    assert "AX47*(1+INDEX(Сценарии!$C$89:$L$89" in row["GVA_OT_TAX"][53]
    assert row["GVA_OT_MKT"][54].startswith("=IF(IFERROR(INDEX(Сценарии!$C$89")  # no detail for 2026Q4: market services close
