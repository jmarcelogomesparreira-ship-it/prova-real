"""Monta os arquivos leves que o site (index.html) lê.

Lê as saídas de cada passo (dados/passoN/) e grava dados/site/passoN.json.
Roda no fim de cada robô, então o site atualiza junto com os dados.
"""
import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
SITE = RAIZ / "dados" / "site"
SITE.mkdir(parents=True, exist_ok=True)


def r(v, casas=2):
    return None if pd.isna(v) else round(float(v), casas)


def salvar(nome, obj):
    (SITE / nome).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("ok", nome, (SITE / nome).stat().st_size, "bytes")


# ---------- Passo 2: cesta x salário x inflação ----------
def passo2():
    p = RAIZ / "dados" / "passo2"
    if not (p / "serie_mensal.csv").exists():
        return
    s = pd.read_csv(p / "serie_mensal.csv")
    s = s[s["data"] >= "1995-01"]
    resumo = json.loads((p / "resumo.json").read_text(encoding="utf-8"))
    anual = s.assign(ano=s["data"].str[:4]).groupby("ano").mean(numeric_only=True).reset_index()
    inf = pd.read_csv(p / "comida_x_inflacao.csv")
    cap = pd.read_csv(p / "capitais_ultimo_mes.csv")
    mand = pd.read_csv(p / "por_mandato.csv")
    salvar("passo2.json", {
        "resumo": resumo,
        "mensal": {
            "data": s["data"].tolist(),
            "salario_minimo": [r(v) for v in s["salario_minimo"]],
            "cesta": [r(v) for v in s["cesta_ref"]],
            "cestas_por_sm": [r(v, 3) for v in s["cestas_por_sm"]],
            "sm_real": [r(v, 0) for v in s["sm_real"]],
            "necessario": [r(v) for v in s["sm_necessario"]],
            "necessario_x": [r(v, 2) for v in s["necessario_sobre_nominal"]],
        },
        "anual": {
            "ano": anual["ano"].tolist(),
            "cestas_por_sm": [r(v, 2) for v in anual["cestas_por_sm"]],
            "sm_real": [r(v, 0) for v in anual["sm_real"]],
            "necessario_x": [r(v, 2) for v in anual["necessario_sobre_nominal"]],
        },
        "comida_x_inflacao": {
            "data": inf["data"].tolist(),
            "comida": [r(v, 1) for v in inf["indice_comida"]],
            "geral": [r(v, 1) for v in inf["indice_geral"]],
        },
        "capitais": {
            "mes": cap["data"].iloc[0],
            "cidade": cap["cidade"].tolist(),
            "cesta": [r(v) for v in cap["cesta"]],
            "cestas_por_sm": [r(v, 2) for v in cap["cestas_por_sm"]],
        },
        "mandatos": mand.round(2).to_dict(orient="records"),
    })


if __name__ == "__main__":
    passo2()
