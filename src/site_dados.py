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


# ---------- Passo 3: renda real (PNAD) ----------
def passo3():
    p = RAIZ / "dados" / "passo3"
    if not (p / "brasil_por_ano.csv").exists():
        return
    b = pd.read_csv(p / "brasil_por_ano.csv")
    cres = pd.read_csv(p / "crescimento_por_faixa.csv")
    gov = pd.read_csv(p / "por_governo.csv")
    cor = pd.read_csv(p / "renda_trabalho_cor.csv")
    ins = pd.read_csv(p / "renda_trabalho_instrucao.csv")
    sexo = pd.read_csv(p / "renda_trabalho_sexo.csv")
    prog = pd.read_csv(p / "programas_pct_domicilios.csv")
    est = pd.read_csv(p / "estados.csv")
    prova = pd.read_csv(p / "prova_real_deflator.csv")
    resumo = json.loads((p / "resumo.json").read_text(encoding="utf-8"))
    # limites das faixas de renda por pessoa (último ano), para "em qual faixa você está?"
    lim = pd.DataFrame(json.loads((RAIZ / "dados" / "brutos" / "pnad" / "7526.json").read_text(encoding="utf-8"))[1:])
    lim = lim[~lim["D2N"].str.startswith("Coeficiente") & lim["D4N"].str.match(r"^P\d+$")]
    lim = lim[pd.to_numeric(lim["V"], errors="coerce").notna()]
    ano_fim = lim["D3N"].max()
    lim = lim[lim["D3N"] == ano_fim]
    limites = {}
    for local, g in lim.groupby("D1N"):
        g = g.assign(p=g["D4N"].str[1:].astype(int)).sort_values("p")
        limites[local] = {"p": g["p"].tolist(), "v": g["V"].astype(float).tolist()}
    ORDEM = ["Sem instrução", "Ensino fundamental incompleto ou equivalente", "Ensino fundamental completo ou equivalente",
             "Ensino médio incompleto ou equivalente", "Ensino médio completo ou equivalente",
             "Ensino superior incompleto ou equivalente", "Superior completo"]
    BF = "Recebe Bolsa Família"
    ALGUM = "Recebe programa social (Bolsa Família, BPC-LOAS ou outros programas sociais)"
    salvar("passo3.json", {
        "resumo": resumo,
        "ano_limites": ano_fim,
        "brasil": {"ano": b["ano"].tolist(), "media": b["renda_media_pc"].tolist(), "mediana": b["renda_mediana_pc"].tolist(),
                   "gini": b["gini"].tolist()},
        "faixas": {"faixa": cres["faixa"].tolist(), "ini": cres.iloc[:, 1].tolist(), "fim": cres.iloc[:, 2].tolist(),
                   "var": [r(v, 1) for v in cres["var_pct"]], "anos": [cres.columns[1][-4:], cres.columns[2][-4:]]},
        "governos": gov.round(3).to_dict(orient="records"),
        "cor": {"ano": cor["ano"].tolist(), **{c: cor[c].tolist() for c in ("Branca", "Parda", "Preta", "Total")}},
        "instrucao": {"nivel": ["Sem instrução", "Fund. incompleto", "Fund. completo", "Médio incompleto",
                            "Médio completo", "Superior incompleto", "Superior completo"],
                      "ini": [r(ins[o].iloc[0], 0) for o in ORDEM], "fim": [r(ins[o].iloc[-1], 0) for o in ORDEM],
                      "anos": [int(ins["ano"].iloc[0]), int(ins["ano"].iloc[-1])]},
        "sexo": {"ano": sexo["ano"].tolist(), "Homens": sexo["Homens"].tolist(), "Mulheres": sexo["Mulheres"].tolist()},
        "programas": {"ano": prog["ano"].tolist(), "bf": prog[BF].tolist(), "algum": prog[ALGUM].tolist()},
        "estados": {"uf": est["local"].tolist(), "mediana": est.iloc[:, 2].tolist(), "media": est.iloc[:, 1].tolist(),
                    "var": [r(v, 1) for v in est["mediana_var_pct"]]},
        "prova": {"ano": prova["ano"].tolist(), "dif": [r(v, 2) for v in prova["dif_pct"]]},
        "limites": limites,
    })


# ---------- Passo 4: cidades ----------
def passo4():
    p = RAIZ / "dados" / "passo4"
    if not (p / "municipios.csv").exists():
        return
    t = pd.read_csv(p / "municipios.csv")
    resumo = json.loads((p / "resumo.json").read_text(encoding="utf-8"))
    fora = ("microrregiao", "populacao_2010", "renda_pc_media_2010", "renda_pc_mediana_2010", "assalariados_2006")
    cols = [c for c in t.columns if c not in fora]
    casas = {c: (1 if ("pct" in c or "por_100" in c) else 0) for c in cols}
    tab = {"colunas": cols, "linhas": []}
    for _, row in t[cols].iterrows():
        tab["linhas"].append([row[c] if isinstance(row[c], str) else r(row[c], casas[c]) for c in cols])
    salvar("passo4.json", {"resumo": resumo, "tabela": tab})
    # séries por município, um arquivo por estado (carrega só quando a cidade é escolhida)
    pib = pd.read_csv(p / "pib_municipios_serie.csv.gz")
    emp = pd.read_csv(p / "empregos_formais_serie.csv.gz")
    uf_de = t.set_index("cod")["uf"].to_dict()
    pasta = SITE / "municipios"
    pasta.mkdir(exist_ok=True)
    pib["uf"] = pib["cod"].map(uf_de)
    emp["uf"] = emp["cod"].map(uf_de)
    for uf, g in pib.groupby("uf"):
        saida = {}
        for cod, gg in g.groupby("cod"):
            saida[int(cod)] = {"pib_ano": gg["ano"].tolist(), "pib_pc_real": [r(v, 0) for v in gg["pib_pc_real"]],
                               "agro": [r(v, 0) for v in gg["vab_agro"] / 1e6], "industria": [r(v, 0) for v in gg["vab_industria"] / 1e6],
                               "servicos": [r(v, 0) for v in gg["vab_servicos"] / 1e6], "adm": [r(v, 0) for v in gg["vab_adm_publica"] / 1e6]}
        for cod, gg in emp[emp["uf"] == uf].groupby("cod"):
            saida.setdefault(int(cod), {}).update({"emp_ano": gg["ano"].tolist(), "assalariados": [r(v, 0) for v in gg["assalariados"]],
                                                   "salario_real": [r(v, 0) for v in gg["salario_real"]]})
        (pasta / f"{uf}.json").write_text(json.dumps(saida, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("ok municipios/", len(list(pasta.glob("*.json"))), "estados")


# ---------- Passo 5: benefícios ----------
def passo5():
    p = RAIZ / "dados" / "passo5"
    if not (p / "municipios_beneficios.csv").exists():
        return
    br = pd.read_csv(p / "brasil_por_mes.csv", dtype={"mes": str})
    est = pd.read_csv(p / "estados.csv")
    t = pd.read_csv(p / "municipios_beneficios.csv")
    serie = pd.read_csv(p / "beneficios_por_municipio.csv.gz", dtype={"mes": str})
    meses = sorted(br["mes"].unique())
    bf_serie = serie[serie["programa"] == "Bolsa Família"].pivot_table(index="cod", columns="mes", values="beneficiarios")
    bf_serie = bf_serie.reindex(columns=meses)
    tot_renda = t["renda_familias_mes"].sum()
    resumo = {
        "mes_fim": meses[-1],
        "pct_beneficio_na_renda": r(t["valor_mensal_total"].sum() / tot_renda * 100, 1),
        "familias_bf_por_100": r(t["beneficiarios_bf"].sum() / t["populacao_2022"].sum() * 100, 1),
        "municipios_mais_10": int((t["pct_beneficio_na_renda"] >= 10).sum()),
        "pop_mais_10_pct": r(t.loc[t["pct_beneficio_na_renda"] >= 10, "populacao_2022"].sum() / t["populacao_2022"].sum() * 100, 0),
    }
    # PNAD: domicílios com Bolsa Família (para comparar com o Portal)
    pn = pd.DataFrame(json.loads((RAIZ / "dados" / "brutos" / "pnad" / "7457.json").read_text(encoding="utf-8"))[1:])
    pn = pn[(pn["D1N"] == "Brasil") & (pn["D2N"] == "Domicílios") & pd.to_numeric(pn["V"], errors="coerce").notna()]
    pnad = {"ano": sorted(pn["D3N"].unique().tolist())}
    pnad["bf"] = [r(float(pn[(pn["D3N"] == a) & (pn["D4N"] == "Recebe Bolsa Família")]["V"].iloc[0]) * 1000, 0) for a in pnad["ano"]]
    cols = ["cod", "municipio", "uf", "populacao_2022", "renda_pc_media_2022", "beneficiarios_bf", "beneficiarios_bpc",
            "valor_bf", "valor_bpc", "valor_mensal_total", "familias_bf_por_100_hab", "pct_beneficio_na_renda", "pct_bf_na_renda"]
    linhas = []
    for _, row in t[cols].iterrows():
        cod = int(row["cod"])
        s_bf = [None if pd.isna(v) else int(v) for v in bf_serie.loc[cod]] if cod in bf_serie.index else []
        linhas.append([row[c] if isinstance(row[c], str) else r(row[c], 1 if "pct" in c or "por_100" in c else 0) for c in cols] + [s_bf])
    salvar("passo5.json", {
        "resumo": resumo,
        "brasil": {prog: {"mes": g["mes"].tolist(), "beneficiarios": g["beneficiarios"].tolist(),
                          "valor": [r(v, 0) for v in g["valor"]], "media_real": [r(v, 0) for v in g["media_real"]]}
                   for prog, g in br.groupby("programa")},
        "estados": est.round(2).to_dict(orient="list"),
        "pnad": pnad,
        "tabela": {"colunas": cols + ["serie_bf"], "meses": meses, "linhas": linhas},
    })


# ---------- Passo 6: comida ----------
def passo6():
    p = RAIZ / "dados" / "passo6"
    if not (p / "inseguranca_alimentar_brasil.csv").exists():
        return
    s = pd.read_csv(p / "inseguranca_alimentar_brasil.csv")
    G, M, L, I = ("Com insegurança alimentar grave", "Com insegurança alimentar moderada",
                  "Com insegurança alimentar leve", "Com insegurança alimentar")
    cor = pd.read_csv(p / "inseguranca_por_cor.csv")
    ren = pd.read_csv(p / "inseguranca_por_renda.csv")
    est = [f for f in p.glob("inseguranca_por_estado_*.csv")][0]
    ano_est = est.stem[-4:]
    est = pd.read_csv(est).rename(columns={"D1N": "uf"})
    est = est[~est["uf"].isin(["Brasil", "Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"])]
    itens = pd.read_csv(p / "pof_itens_principais.csv")
    ult = cor["D3N"].max()
    cu, ru = cor[cor["D3N"] == ult], ren[ren["D3N"] == ult]
    ORD_R = ["Até ¼ salário mínimo", "Mais de 1/4 a 1/2 do salário mínimo", "Mais de 1/2 a 1 salário mínimo",
             "Mais de 1 a 2 salários mínimos", "Mais de 2 salários mínimos"]
    ru = ru.set_index("D5N").reindex(ORD_R)
    salvar("passo6.json", {
        "serie": {"ano": s["ano"].tolist(), "leve": s[L].tolist(), "moderada": s[M].tolist(), "grave": s[G].tolist(),
                  "total": s[I].tolist(), "pessoas_grave_mi": [r(v, 1) for v in s["pessoas_grave_mi"]]},
        # Rede PENSSAN (VIGISAN): % da população com fome; 2022 = 33,1 milhões de pessoas
        "penssan": {"ano": [2020, 2022], "grave": [9.0, 15.5]},
        # IBGE, POF 2017-18, avaliação nutricional da disponibilidade domiciliar (abr/2020)
        "ultraprocessados": {"periodo": ["2002-03", "2008-09", "2017-18"], "ultra": [12.6, 16.0, 18.4], "in_natura": [53.3, 50.4, 49.5]},
        "cor": {"ano": int(ult), "grupo": cu["D5N"].tolist(), "inseg": [r(v, 1) for v in cu[I]], "grave": [r(v, 1) for v in cu[G]]},
        "renda": {"faixa": ["Até ¼ SM", "¼ a ½ SM", "½ a 1 SM", "1 a 2 SM", "Mais de 2 SM"],
                  "inseg": [r(v, 1) for v in ru[I]], "mod_grave": [r(v, 1) for v in ru["Com insegurança alimentar moderada ou grave"]]},
        "estados": {"ano": ano_est, "uf": est["uf"].tolist(), "grave": [r(v, 1) for v in est[G]], "moderada": [r(v, 1) for v in est[M]],
                    "mod_grave": [r(v, 1) for v in est["mod_grave"]]},
        "pof": {"alimento": itens["alimento"].tolist(), "a2002": [r(v, 1) for v in itens["2002-03"]], "a2008": [r(v, 1) for v in itens["2008-09"]],
                "a2018": [r(v, 1) for v in itens["2017-18"]], "var": [r(v, 0) for v in itens["var_pct"]]},
        "pns_ultra_5mais": 14.3,  # PNS 2019 (IBGE, tabela 7710): % adultos com 5+ grupos de ultraprocessados no dia anterior
    })


# ---------- Passo 7: linhas de pobreza ----------
def passo7():
    p = RAIZ / "dados" / "passo7"
    if not (p / "linhas.json").exists():
        return
    res = pd.read_csv(p / "pobreza_brasil_por_linha.csv").rename(columns={"Unnamed: 0": "ano"})
    comp = pd.read_csv(p / "prova_real_banco_mundial.csv").rename(columns={"Unnamed: 0": "ano"})
    est = [f for f in p.glob("pobreza_estados_*.csv")][0]
    e = pd.read_csv(est).rename(columns={"Unnamed: 0": "uf"})
    lin = json.loads((p / "linhas.json").read_text(encoding="utf-8"))
    salvar("passo7.json", {
        "linhas": lin,
        "serie": {c: [r(v, 2) for v in res[c]] if c != "ano" else res[c].tolist() for c in res.columns},
        "bm": {c: [r(v, 2) for v in comp[c]] if c != "ano" else comp[c].tolist() for c in comp.columns},
        "estados": {"ano": est.stem[-4:], **{c: e[c].tolist() if c == "uf" else [r(v, 1) for v in e[c]] for c in e.columns}},
    })


# ---------- Passo 8: quem trabalha, quem paga, quem recebe ----------
def passo8():
    p = RAIZ / "dados" / "passo8"
    if not (p / "resumo.json").exists():
        return
    resumo = json.loads((p / "resumo.json").read_text(encoding="utf-8"))
    a = pd.read_csv(p / "beneficios_x_trabalho_anual.csv").rename(columns={"D3N": "ano"})
    a = a.rename(columns={a.columns[0]: "ano"})
    salvar("passo8.json", {
        "resumo": resumo,
        "anual": {c: (a[c].tolist() if c == "ano" else [r(v, 0) for v in a[c]]) for c in a.columns},
    })


if __name__ == "__main__":
    passo2()
    passo3()
    passo4()
    passo5()
    passo6()
    passo7()
    passo8()
