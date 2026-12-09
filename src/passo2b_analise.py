"""Passo 2b - Cesta básica x salário mínimo x inflação.

Lê os dados brutos do passo 2a e gera:
- dados/passo2/*.csv          tabelas tratadas
- dados/passo2/resumo.json    números principais
- graficos/passo2_*.png       gráficos
- relatorios/passo2.md        relatório com as conclusões
"""
import html
import json
import re
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
SAIDA = RAIZ / "dados" / "passo2"
GRAF = RAIZ / "graficos"
REL = RAIZ / "relatorios"
for p in (SAIDA, GRAF, REL):
    p.mkdir(parents=True, exist_ok=True)

MESES = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6,
         "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}
MESES_EXT = {"janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4, "maio": 5, "junho": 6,
             "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}
NOMES = {
    "aracaju": "Aracaju", "belem": "Belém", "belohorizonte": "Belo Horizonte",
    "boavista": "Boa Vista", "brasilia": "Brasília", "campogrande": "Campo Grande",
    "cuiaba": "Cuiabá", "curitiba": "Curitiba", "florianopolis": "Florianópolis",
    "fortaleza": "Fortaleza", "goiana": "Goiânia", "joaopessoa": "João Pessoa",
    "macapa": "Macapá", "maceio": "Maceió", "manaus": "Manaus", "natal": "Natal",
    "palmas": "Palmas", "portoalegre": "Porto Alegre", "portovelho": "Porto Velho",
    "recife": "Recife", "riobranco": "Rio Branco", "riodejaneiro": "Rio de Janeiro",
    "salvador": "Salvador", "saoluis": "São Luís", "saopaulo": "São Paulo",
    "teresina": "Teresina", "vitoria": "Vitória",
}
# Mandatos: (nome, mês de referência no início, mês de referência no fim)
# Início = dezembro anterior à posse (o que o governo "herdou").
MANDATOS = [
    ("FHC 1 (1995-98)", "1994-12", "1998-12"),
    ("FHC 2 (1999-02)", "1998-12", "2002-12"),
    ("Lula 1 (2003-06)", "2002-12", "2006-12"),
    ("Lula 2 (2007-10)", "2006-12", "2010-12"),
    ("Dilma 1 (2011-14)", "2010-12", "2014-12"),
    ("Dilma 2 (2015-ago/16)", "2014-12", "2016-08"),
    ("Temer (set/16-18)", "2016-08", "2018-12"),
    ("Bolsonaro (2019-22)", "2018-12", "2022-12"),
    ("Lula 3 (2023-hoje)", "2022-12", None),
]


def num(txt):
    txt = txt.replace("R$", "").replace(".", "").replace(",", ".").strip()
    try:
        return float(txt)
    except ValueError:
        return None


def celulas(linha):
    return [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
            for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", linha, re.S | re.I)]


def horas(txt):
    m = re.match(r"(\d+):(\d+)", txt or "")
    return int(m.group(1)) + int(m.group(2)) / 60 if m else None


# ---------- 1. Cesta básica por capital ----------
regs = []
for arq in sorted((BRUTOS / "cestas").glob("*.htm")):
    texto = arq.read_bytes().decode("utf-8", errors="replace")
    for linha in re.findall(r"<tr[^>]*>(.*?)</tr>", texto, re.S | re.I):
        c = celulas(linha)
        if len(c) >= 7 and re.match(r"^[A-Za-z]{3}/\d{2}$", c[5]):
            mes, aa = c[5].split("/")
            ano = int(aa) + (1900 if int(aa) > 90 else 2000)
            valor = num(c[0])
            if valor:
                regs.append({"cidade": NOMES[arq.stem], "data": f"{ano}-{MESES[mes.lower()]:02d}",
                             "cesta": valor, "horas_dieese": horas(c[6])})
cestas = (pd.DataFrame(regs).drop_duplicates(["cidade", "data"])
          .sort_values(["cidade", "data"]).reset_index(drop=True))
cestas.to_csv(SAIDA / "cestas_por_capital.csv", index=False)

# ---------- 2. Salário mínimo nominal x necessário (DIEESE) ----------
texto = (BRUTOS / "dieese_salario_minimo.html").read_bytes().decode("latin-1")
ano, smn = None, []
for linha in re.findall(r"<tr[^>]*>(.*?)</tr>", texto, re.S | re.I):
    c = celulas(linha)
    if len(c) == 1 and re.fullmatch(r"\d{4}", c[0]):
        ano = int(c[0])
    elif len(c) == 3 and ano and c[0].lower() in MESES_EXT:
        smn.append({"data": f"{ano}-{MESES_EXT[c[0].lower()]:02d}",
                    "sm_nominal_dieese": num(c[1]), "sm_necessario": num(c[2])})
smn = pd.DataFrame(smn).drop_duplicates("data").sort_values("data")

# ---------- 3. Salário mínimo (BCB) e inflação ----------
def sgs(arquivo, nome):
    d = pd.DataFrame(json.loads((BRUTOS / arquivo).read_text()))
    d["data"] = pd.to_datetime(d["data"], dayfirst=True).dt.strftime("%Y-%m")
    return d.assign(**{nome: d["valor"].astype(float)})[["data", nome]]


def sidra(arquivo, nome):
    d = pd.DataFrame(json.loads((BRUTOS / arquivo).read_text())[1:])
    d = d[pd.to_numeric(d["V"], errors="coerce").notna()]
    d["data"] = d["D3C"].str[:4] + "-" + d["D3C"].str[4:]
    return d.assign(**{nome: d["V"].astype(float)})[["data", nome]]


sm = sgs("bcb_salario_minimo.json", "salario_minimo")
ipca = sidra("ibge_ipca_indice.json", "ipca_indice")
alim = pd.concat([sidra("ibge_ipca_alimentacao_2012_2019.json", "ipca_alim_mes"),
                  sidra("ibge_ipca_alimentacao.json", "ipca_alim_mes")]).drop_duplicates("data")
ipca_mes = sgs("bcb_ipca_mensal.json", "ipca_mes")

base = (pd.DataFrame({"data": pd.period_range("1994-07", ipca["data"].max(), freq="M").astype(str)})
        .merge(sm, how="left").merge(ipca, how="left").merge(smn, how="left"))
base["salario_minimo"] = base["salario_minimo"].ffill()
ultimo_ipca = base["ipca_indice"].dropna().iloc[-1]
mes_ref = base.loc[base["ipca_indice"].notna(), "data"].iloc[-1]
base["fator_hoje"] = ultimo_ipca / base["ipca_indice"]
base["sm_real"] = base["salario_minimo"] * base["fator_hoje"]

sp = cestas[cestas["cidade"] == "São Paulo"][["data", "cesta"]].rename(columns={"cesta": "cesta_sp"})
mais_cara = (cestas.groupby("data")["cesta"].max().rename("cesta_mais_cara").reset_index())
base = base.merge(sp, how="left").merge(mais_cara, how="left")
# O DIEESE calcula o necessário = cesta mais cara x 3 / 0,3571.
# Então dá para recuperar a cesta mais cara dos meses que o espelho ainda não tem.
base["cesta_implicita_dieese"] = base["sm_necessario"] * 0.3571 / 3
base["cesta_ref"] = base["cesta_mais_cara"].fillna(base["cesta_implicita_dieese"])
base["cestas_por_sm"] = base["salario_minimo"] / base["cesta_ref"]
base["cestas_por_sm_sp"] = base["salario_minimo"] / base["cesta_sp"]
base["cesta_ref_real"] = base["cesta_ref"] * base["fator_hoje"]
base["necessario_sobre_nominal"] = base["sm_necessario"] / base["salario_minimo"]
base.to_csv(SAIDA / "serie_mensal.csv", index=False)

# ---------- 4. Prova real: as duas tabelas do DIEESE batem? ----------
chk = base.dropna(subset=["cesta_mais_cara", "sm_necessario"]).copy()
chk["dif"] = (chk["cesta_mais_cara"] * 3 / 0.3571 - chk["sm_necessario"]).abs()
recente = chk[chk["data"] >= "2010-01"]
prova = {
    "meses_comparados": int(len(recente)),
    "batem_ate_1_real": int((recente["dif"] <= 1).sum()),
    "pct_batem": round(100 * (recente["dif"] <= 1).mean(), 1),
}
chk_sm = base.dropna(subset=["sm_nominal_dieese"])
prova["sm_dieese_igual_bcb_pct"] = round(
    100 * (abs(chk_sm["sm_nominal_dieese"] - chk_sm["salario_minimo"]) < 0.01).mean(), 1)

# ---------- 5. Comida x inflação geral (desde 2012) ----------
inf = ipca_mes.merge(alim, how="inner").sort_values("data")
inf["indice_geral"] = 100 * (1 + inf["ipca_mes"] / 100).cumprod()
inf["indice_comida"] = 100 * (1 + inf["ipca_alim_mes"] / 100).cumprod()
inf.to_csv(SAIDA / "comida_x_inflacao.csv", index=False)

# ---------- 6. Por mandato ----------
def linha(d):
    r = base[base["data"] == d]
    return r.iloc[0] if len(r) else None


ultimo_cesta = base.dropna(subset=["cesta_ref"])["data"].iloc[-1]
mand = []
for nome, ini, fim in MANDATOS:
    fim = fim or ultimo_cesta
    a, b = linha(ini), linha(fim)
    mand.append({
        "mandato": nome, "de": ini, "ate": fim,
        "sm_real_inicio": round(a["sm_real"]), "sm_real_fim": round(b["sm_real"]),
        "sm_real_var_pct": round(100 * (b["sm_real"] / a["sm_real"] - 1), 1),
        "cestas_inicio": round(a["cestas_por_sm"], 2), "cestas_fim": round(b["cestas_por_sm"], 2),
        "cestas_var_pct": round(100 * (b["cestas_por_sm"] / a["cestas_por_sm"] - 1), 1),
        "cesta_real_var_pct": round(100 * (b["cesta_ref_real"] / a["cesta_ref_real"] - 1), 1),
    })
mand = pd.DataFrame(mand)
mand.to_csv(SAIDA / "por_mandato.csv", index=False)

# ---------- 7. Capitais no último mês com dado ----------
ult_cap = cestas["data"].max()
cap = cestas[cestas["data"] == ult_cap].copy()
sm_ult = base.loc[base["data"] == ult_cap, "salario_minimo"].iloc[0]
cap["cestas_por_sm"] = sm_ult / cap["cesta"]
cap = cap.sort_values("cesta", ascending=False)
cap.to_csv(SAIDA / "capitais_ultimo_mes.csv", index=False)

# ---------- 8. Gráficos ----------
plt.rcParams.update({"text.parse_math": False, "figure.dpi": 130, "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25})
AZUL, LARANJA, CINZA = "#2563eb", "#ea580c", "#6b7280"
anual = base.assign(ano=base["data"].str[:4]).groupby("ano").mean(numeric_only=True).reset_index()
anual = anual[anual["ano"] >= "1995"]


def faixas(ax):
    for i, (nome, ini, fim) in enumerate(MANDATOS):
        x0, x1 = int(ini[:4]) + 0.5, int((fim or ultimo_cesta)[:4]) + 0.5
        if i % 2 == 0:
            ax.axvspan(x0, x1, color="#000", alpha=.04, lw=0)
        ax.text((x0 + x1) / 2, 1.01, nome.split(" (")[0], transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=7, color=CINZA)


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAF / nome)
    plt.close(fig)


x = anual["ano"].astype(int)
fig, ax = plt.subplots(figsize=(9, 3.8))
ax.plot(x, anual["cestas_por_sm"], color=AZUL, lw=2.2, marker="o", ms=3)
faixas(ax)
ax.set_title("Quantas cestas básicas o salário mínimo compra (média do ano, cesta mais cara do país)",
             loc="left", pad=18, fontsize=10)
ax.set_ylabel("cestas")
salvar(fig, "passo2_cestas_por_salario.png")

fig, ax = plt.subplots(figsize=(9, 3.8))
ax.plot(x, anual["sm_real"], color=AZUL, lw=2.2, marker="o", ms=3)
faixas(ax)
ax.set_title(f"Salário mínimo real, em reais de hoje (corrigido pelo IPCA até {mes_ref})",
             loc="left", pad=18, fontsize=10)
ax.yaxis.set_major_formatter(lambda v, _: f"R$ {v:,.0f}".replace(",", "."))
salvar(fig, "passo2_salario_real.png")

fig, ax = plt.subplots(figsize=(9, 3.8))
ax.plot(x, anual["necessario_sobre_nominal"], color=LARANJA, lw=2.2, marker="o", ms=3)
faixas(ax)
ax.set_title("Salário necessário (DIEESE) ÷ salário mínimo: quantos mínimos uma família de 4 precisaria",
             loc="left", pad=18, fontsize=10)
ax.set_ylabel("vezes o mínimo")
salvar(fig, "passo2_necessario.png")

fig, ax = plt.subplots(figsize=(9, 3.8))
d = pd.to_datetime(inf["data"])
ax.plot(d, inf["indice_comida"], color=LARANJA, lw=2, label="Alimentação e bebidas (IPCA)")
ax.plot(d, inf["indice_geral"], color=AZUL, lw=2, label="IPCA geral")
ax.set_title("Comida × inflação geral (dez/2011 = 100)", loc="left", fontsize=10)
ax.legend(frameon=False)
salvar(fig, "passo2_comida_x_inflacao.png")

fig, ax = plt.subplots(figsize=(9, 5.5))
ax.barh(cap["cidade"], cap["cesta"], color=AZUL)
for i, (v, q) in enumerate(zip(cap["cesta"], cap["cestas_por_sm"])):
    ax.text(v + 5, i, f"R$ {v:,.0f}  ·  {q:.2f} cestas/mínimo".replace(",", "."), va="center", fontsize=7)
ax.invert_yaxis()
ax.set_xlim(0, cap["cesta"].max() * 1.35)
ax.set_title(f"Custo da cesta básica por capital ({ult_cap})", loc="left", fontsize=10)
salvar(fig, "passo2_capitais.png")

# ---------- 9. Resumo e relatório ----------
def em(d, col):
    r = linha(d)
    return None if r is None or pd.isna(r[col]) else float(r[col])


ini12, fim12 = inf.iloc[0], inf.iloc[-1]
melhor = anual.loc[anual["cestas_por_sm"].idxmax()]
pior = anual.loc[anual["cestas_por_sm"].idxmin()]
resumo = {
    "mes_ultimo_ipca": mes_ref,
    "mes_ultima_cesta_capitais": ult_cap,
    "mes_ultimo_dieese": smn["data"].max(),
    "salario_minimo_hoje": float(base["salario_minimo"].iloc[-1]),
    "cestas_por_sm_1995": round(float(anual.iloc[0]["cestas_por_sm"]), 2),
    "cestas_por_sm_ultimo_ano": round(float(anual.iloc[-1]["cestas_por_sm"]), 2),
    "melhor_ano": {"ano": melhor["ano"], "cestas": round(float(melhor["cestas_por_sm"]), 2)},
    "pior_ano": {"ano": pior["ano"], "cestas": round(float(pior["cestas_por_sm"]), 2)},
    "sm_real_1995": round(float(anual.iloc[0]["sm_real"])),
    "sm_real_ultimo_ano": round(float(anual.iloc[-1]["sm_real"])),
    "comida_desde_2012_pct": round(float(fim12["indice_comida"] - 100), 1),
    "inflacao_desde_2012_pct": round(float(fim12["indice_geral"] - 100), 1),
    "necessario_ultimo": float(smn["sm_necessario"].iloc[-1]),
    "sm_nominal_ultimo_dieese": float(smn["sm_nominal_dieese"].iloc[-1]),
    "prova_real": prova,
}
(SAIDA / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")


def brl(v):
    return f"R$ {v:,.0f}".replace(",", ".")


tab = ["| Mandato | Período | Mínimo real (início → fim) | Var. | Cestas por mínimo (início → fim) | Var. | Cesta real |",
       "|---|---|---|---|---|---|---|"]
for _, r in mand.iterrows():
    tab.append(f"| {r['mandato']} | {r['de']} → {r['ate']} | {brl(r['sm_real_inicio'])} → {brl(r['sm_real_fim'])} "
               f"| {r['sm_real_var_pct']:+.1f}% | {r['cestas_inicio']:.2f} → {r['cestas_fim']:.2f} "
               f"| {r['cestas_var_pct']:+.1f}% | {r['cesta_real_var_pct']:+.1f}% |")

rel = f"""# Passo 2 · O salário compra mais ou menos comida?

*Gerado automaticamente. Dados até: IPCA {mes_ref} · cestas por capital {ult_cap} · DIEESE {smn['data'].max()}.*

## Resposta curta

- Em **1995** o salário mínimo comprava, em média, **{resumo['cestas_por_sm_1995']:.2f} cestas básicas** (a mais cara do país). Em **{anual.iloc[-1]['ano']}**, compra **{resumo['cestas_por_sm_ultimo_ano']:.2f}**.
- Melhor ano da série: **{melhor['ano']}** ({melhor['cestas_por_sm']:.2f} cestas). Pior: **{pior['ano']}** ({pior['cestas_por_sm']:.2f}).
- Em reais de hoje, o mínimo saiu de **{brl(resumo['sm_real_1995'])}** (média de 1995) para **{brl(resumo['sm_real_ultimo_ano'])}** (média de {anual.iloc[-1]['ano']}).
- Desde 2012, a **comida subiu {resumo['comida_desde_2012_pct']:.0f}%** e a **inflação geral {resumo['inflacao_desde_2012_pct']:.0f}%**.

![Cestas por salário](../graficos/passo2_cestas_por_salario.png)

![Salário real](../graficos/passo2_salario_real.png)

## Por governo

Comparação do dezembro anterior à posse (o que o governo herdou) com o fim do mandato. Cesta real = quanto a cesta encareceu **acima** da inflação (positivo = comida pesou mais no bolso).

{chr(10).join(tab)}

Cuidado ao ler: o preço da comida depende também de safra, clima, dólar e preço internacional, que nenhum governo controla sozinho. O salário mínimo, esse sim, é decisão do governo.

## Comida × inflação geral

![Comida x inflação](../graficos/passo2_comida_x_inflacao.png)

## Salário necessário (DIEESE)

O DIEESE calcula quanto uma família de 2 adultos e 2 crianças precisaria para cobrir comida, moradia, saúde, educação, transporte etc. Último dado: **{brl(resumo['necessario_ultimo'])}**, ou **{resumo['necessario_ultimo'] / resumo['sm_nominal_ultimo_dieese']:.1f} salários mínimos**.

![Necessário](../graficos/passo2_necessario.png)

## Cesta por capital

![Capitais](../graficos/passo2_capitais.png)

## Prova real dos próprios dados

- O salário necessário do DIEESE é a cesta mais cara × 3 ÷ 0,3571. Conferido mês a mês desde 2010: **{prova['batem_ate_1_real']} de {prova['meses_comparados']} meses batem ({prova['pct_batem']}%)** com a tabela de cestas.
- O salário mínimo da tabela do DIEESE é igual ao do Banco Central em **{prova['sm_dieese_igual_bcb_pct']}%** dos meses.

## Fontes

- Salário mínimo, IPCA mensal: Banco Central (SGS 1619 e 433)
- IPCA número-índice e Alimentação e bebidas: IBGE/SIDRA (tabelas 1737, 1419 e 7060)
- Cesta básica por capital: DIEESE/Conab (Pesquisa Nacional da Cesta Básica), via tabelas republicadas em portaldefinancas.com
- Salário mínimo necessário: DIEESE
"""
(REL / "passo2.md").write_text(rel, encoding="utf-8")
print(json.dumps(resumo, ensure_ascii=False, indent=2))
print(mand.to_string())
