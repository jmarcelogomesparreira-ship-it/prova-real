"""Passo 7b - Como o Brasil fica em cada régua de pobreza?

Aplica à renda por pessoa da PNAD Contínua (IBGE) as linhas de pobreza de:
- Banco Mundial: US$ 3,00 / 4,20 / 8,30 por dia (PPP 2021)
- União Europeia: 60% da renda mediana do próprio país (pobreza relativa)
- EUA: linha oficial convertida por PPP, e a lógica original "custo da comida × 3"
- Brasil: linha do Bolsa Família (R$ 218) e ¼ / ½ salário mínimo

O IBGE publica os limites de renda de cada faixa da população (5%, 10%, 20%...
99% mais pobres). A % abaixo de uma linha é obtida interpolando entre esses
limites. A conta é conferida contra a pobreza oficial que o Banco Mundial
calcula para o Brasil.

Gera dados/passo7/*, graficos/passo7_*.png e relatorios/passo7.md
"""
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
BRU = RAIZ / "dados" / "brutos"
SAIDA = RAIZ / "dados" / "passo7"
GRAF = RAIZ / "graficos"
REL = RAIZ / "relatorios"
for p in (SAIDA, GRAF, REL):
    p.mkdir(parents=True, exist_ok=True)

AZUL, LARANJA, VERMELHO, CINZA, VERDE, ROXO = "#2563eb", "#ea580c", "#dc2626", "#9ca3af", "#16a34a", "#7c3aed"
plt.rcParams.update({"text.parse_math": False, "figure.dpi": 130, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25})

DIAS_MES = 365 / 12
# Linhas fixas (fontes no relatório)
EUA_FAMILIA_4 = 33000          # HHS Poverty Guidelines 2026, família de 4 pessoas, US$ por ano
BOLSA_FAMILIA = 218            # linha de pobreza do Bolsa Família desde 2023, R$ por pessoa por mês
SM_2025 = 1518


def brl(v, casas=0):
    return f"R$ {v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(v, casas=1):
    return f"{v:.{casas}f}%".replace(".", ",")


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAF / nome)
    plt.close(fig)


# ---------- distribuição da renda (PNAD, reais do último ano) ----------
lim = pd.DataFrame(json.loads((BRU / "pnad" / "7526.json").read_text(encoding="utf-8"))[1:])
lim = lim[~lim["D2N"].str.startswith("Coeficiente") & pd.to_numeric(lim["V"], errors="coerce").notna()]
lim = lim[lim["D4N"].str.match(r"^P\d+$")].copy()
lim["p"] = lim["D4N"].str[1:].astype(int)
lim["v"] = lim["V"].astype(float)
lim["ano"] = lim["D3N"].astype(int)
ANO_FIM = int(lim["ano"].max())
mediana = lim[lim["p"] == 50].set_index(["D1N", "ano"])["v"]


def abaixo(local, ano, linha):
    """% da população com renda por pessoa abaixo da linha (interpolação entre percentis)."""
    d = lim[(lim["D1N"] == local) & (lim["ano"] == ano)].sort_values("p")
    ps = np.r_[0, d["p"].values]
    vs = np.r_[0, d["v"].values]
    if linha >= vs[-1]:
        return float(ps[-1])  # acima do limite dos 99%: "99% ou mais"
    return float(np.interp(linha, vs, ps))


# ---------- converter as linhas para reais do último ano ----------
ip = pd.DataFrame(json.loads((BRU / "ibge_ipca_indice.json").read_text())[1:])
ip = ip[pd.to_numeric(ip["V"], errors="coerce").notna()]
ip["ano"] = ip["D3C"].str[:4].astype(int)
ipca_ano = ip.assign(v=ip["V"].astype(float)).groupby("ano")["v"].mean()

ppp = {int(x["date"]): x["value"] for x in json.loads((BRU / "pobreza" / "ppp_consumo_privado.json").read_text())[1] if x["value"]}
PPP_2021 = ppp[2021]
PPP_ULT = ppp[max(ppp)]
fator_21 = ipca_ano[ANO_FIM] / ipca_ano[2021]


def bm(usd_dia):
    return usd_dia * PPP_2021 * fator_21 * DIAS_MES


# cesta básica média das capitais no último ano (passo 2), para a lógica americana "comida × 3"
cestas = pd.read_csv(RAIZ / "dados" / "passo2" / "cestas_por_capital.csv")
cesta_media = cestas[cestas["data"].str[:4] == str(ANO_FIM)]["cesta"].mean()

LINHAS = {
    "bm_300": ("Banco Mundial US$ 3,00/dia (extrema pobreza, países pobres)", bm(3.00)),
    "bm_420": ("Banco Mundial US$ 4,20/dia (países de renda média-baixa)", bm(4.20)),
    "bm_830": ("Banco Mundial US$ 8,30/dia (países de renda média-alta, como o Brasil)", bm(8.30)),
    "bf": (f"Bolsa Família (R$ {BOLSA_FAMILIA} por pessoa)", BOLSA_FAMILIA),
    "sm_14": ("¼ de salário mínimo por pessoa", SM_2025 / 4),
    "sm_12": ("½ salário mínimo por pessoa (baixa renda no CadÚnico)", SM_2025 / 2),
    "eua_comida": ("Lógica original dos EUA: comida × 3 (cesta DIEESE)", cesta_media * 3 * 3 / 4),
    "eua_oficial": ("Linha oficial dos EUA convertida por PPP", EUA_FAMILIA_4 / 4 / 12 * PPP_ULT),
}

# ---------- % abaixo de cada linha, Brasil, todos os anos ----------
anos = sorted(lim["ano"].unique())
res = pd.DataFrame(index=anos)
for k, (_, v) in LINHAS.items():
    res[k] = [abaixo("Brasil", a, v) for a in anos]
res["ue_60"] = [abaixo("Brasil", a, 0.6 * mediana[("Brasil", a)]) for a in anos]
res["linha_ue_reais"] = [0.6 * mediana[("Brasil", a)] for a in anos]
res.round(2).to_csv(SAIDA / "pobreza_brasil_por_linha.csv")
(SAIDA / "linhas.json").write_text(json.dumps({
    "ano": int(ANO_FIM),
    "linhas": {k: {"nome": n, "valor": round(float(v), 2)} for k, (n, v) in LINHAS.items()},
    "ue_60_valor": round(float(res.loc[ANO_FIM, "linha_ue_reais"]), 2),
    "ppp_2021": PPP_2021, "ppp_ultimo": PPP_ULT, "cesta_media": round(float(cesta_media), 2),
    "eua_familia_4": EUA_FAMILIA_4,
}, ensure_ascii=False, indent=1), encoding="utf-8")

# população (para transformar % em pessoas): moradores em domicílios, PNAD Contínua (passo 6)
_m = pd.DataFrame(json.loads((BRU / "comida" / "9552.json").read_text(encoding="utf-8"))[1:])
_m = _m[(_m["D1N"] == "Brasil") & (_m["D2N"] == "Moradores em domicílios") & (_m["D4N"] == "Total") & (_m["D5N"] == "Total")]
POP_ULT = float(_m.sort_values("D3N")["V"].astype(float).iloc[-1]) * 1000
ANO_POP = _m.sort_values("D3N")["D3N"].iloc[-1]

# ---------- prova real: nossa conta × Banco Mundial ----------
pip = {}
for k, arq in (("bm_300", "3"), ("bm_420", "4.2"), ("bm_830", "8.3")):
    d = json.loads((BRU / "pobreza" / f"pip_bra_{arq}.json").read_text())
    pip[k] = {x["reporting_year"]: x["headcount"] * 100 for x in d if x["reporting_level"] == "national"}
comp = pd.DataFrame({k: pd.Series(v) for k, v in pip.items()}).reindex(anos)
comp.columns = [f"{c}_bancomundial" for c in comp.columns]
comp = res[["bm_300", "bm_420", "bm_830"]].join(comp)
comp.round(2).to_csv(SAIDA / "prova_real_banco_mundial.csv")
anos_comuns = comp.dropna().index
# mediana do Banco Mundial (US$ PPP/dia) × mediana do IBGE convertida para a mesma unidade
d83 = json.loads((BRU / "pobreza" / "pip_bra_8.3.json").read_text())
med_bm = pd.Series({x["reporting_year"]: x["median"] for x in d83 if x["reporting_level"] == "national"})
med_ibge = pd.Series({a: mediana[("Brasil", a)] / fator_21 / PPP_2021 / DIAS_MES for a in anos})
comp["mediana_ibge_usd_dia"] = med_ibge
comp["mediana_bm_usd_dia"] = med_bm.reindex(anos)
comp["razao_medianas"] = comp["mediana_bm_usd_dia"] / comp["mediana_ibge_usd_dia"]
comp.round(3).to_csv(SAIDA / "prova_real_banco_mundial.csv")
razao_min, razao_max = comp["razao_medianas"].min(), comp["razao_medianas"].max()
ANO_BM = int(max(anos_comuns))
dif_max = max(abs(comp.loc[anos_comuns, k] - comp.loc[anos_comuns, f"{k}_bancomundial"]).max()
              for k in ("bm_300", "bm_420", "bm_830")) if len(anos_comuns) else None

# ---------- estados no último ano ----------
REGIOES = ["Brasil", "Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"]
ufs = [u for u in lim["D1N"].unique() if u not in REGIOES]
est = pd.DataFrame(index=ufs)
for k in ("bm_300", "bm_830", "sm_12", "eua_oficial"):
    est[k] = [abaixo(u, ANO_FIM, LINHAS[k][1]) for u in ufs]
est["ue_60"] = [abaixo(u, ANO_FIM, 0.6 * mediana[("Brasil", ANO_FIM)]) for u in ufs]
est = est.sort_values("bm_830", ascending=False)
est.round(1).to_csv(SAIDA / f"pobreza_estados_{ANO_FIM}.csv")

# ---------- gráficos ----------
fig, ax = plt.subplots(figsize=(9, 4.4))
ult = res.loc[ANO_FIM]
ordem = ["eua_oficial", "eua_comida", "sm_12", "bm_830", "ue_60", "sm_14", "bm_420", "bm_300", "bf"]
rotulos = {**{k: v[0] for k, v in LINHAS.items()}, "ue_60": "União Europeia: 60% da mediana do país"}
valores_linha = {**{k: v[1] for k, v in LINHAS.items()}, "ue_60": res.loc[ANO_FIM, "linha_ue_reais"]}
cores = {"bm_300": VERMELHO, "bm_420": VERMELHO, "bm_830": VERMELHO, "ue_60": AZUL, "eua_oficial": ROXO,
         "eua_comida": ROXO, "bf": VERDE, "sm_14": VERDE, "sm_12": VERDE}
ordem = sorted(ordem, key=lambda k: -valores_linha[k])
ys = range(len(ordem))
ax.barh(list(ys), [ult[k] for k in ordem], color=[cores[k] for k in ordem])
for i, k in enumerate(ordem):
    ax.text(ult[k] + 1, i, f"{pct(ult[k])}  (linha: {brl(valores_linha[k])}/mês)", va="center", fontsize=7)
ax.set_yticks(list(ys), [rotulos[k] for k in ordem], fontsize=7.5)
ax.invert_yaxis()
ax.set_xlim(0, 115)
ax.set_xlabel("% da população abaixo da linha")
fig.suptitle(f"Quantos brasileiros são pobres? Depende da régua ({ANO_FIM})", x=0.02, ha="left", fontsize=10)
salvar(fig, "passo7_reguas.png")

fig, ax = plt.subplots(figsize=(9, 3.8))
for k, cor, nome in (("bm_830", VERMELHO, "Banco Mundial US$ 8,30"), ("ue_60", AZUL, "UE: 60% da mediana"),
                     ("bm_300", "#991b1b", "Banco Mundial US$ 3,00"), ("bf", VERDE, "Linha do Bolsa Família")):
    ax.plot(res.index, res[k], color=cor, lw=2.2, marker="o", ms=3, label=nome)
for k in ("bm_830", "bm_300"):
    ax.scatter(comp.index, comp[f"{k}_bancomundial"], color="#000", s=12, marker="x", zorder=5)
ax.scatter([], [], color="#000", marker="x", s=12, label="número oficial do Banco Mundial")
ax.set_ylabel("% da população")
ax.set_title(f"Pobreza no Brasil em várias réguas, {anos[0]}–{ANO_FIM}", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7, ncol=2)
salvar(fig, "passo7_serie.png")

fig, ax = plt.subplots(figsize=(9, 6))
e = est.sort_values("bm_830")
ax.barh(e.index, e["bm_830"], color=[LARANJA if i == "Minas Gerais" else VERMELHO for i in e.index])
for i, v in enumerate(e["bm_830"]):
    ax.text(v + .4, i, pct(v), va="center", fontsize=7)
ax.set_title(f"Abaixo da linha de US$ 8,30/dia do Banco Mundial, por estado ({ANO_FIM})", loc="left", fontsize=10)
salvar(fig, "passo7_estados.png")

# ---------- relatório ----------
tab = ["| Régua | Linha (R$ por pessoa/mês) | % abaixo | Pessoas (aprox.) |", "|---|---|---|---|"]
for k in sorted(ordem, key=lambda k: valores_linha[k]):
    tab.append(f"| {rotulos[k]} | {brl(valores_linha[k])} | {pct(ult[k])} | {ult[k] / 100 * POP_ULT / 1e6:.0f} milhões |")

tab_s = ["| Ano | US$ 3,00 | US$ 8,30 | UE 60% mediana | Linha Bolsa Família | ½ salário mínimo |", "|---|---|---|---|---|---|"]
for a in anos:
    r = res.loc[a]
    tab_s.append(f"| {a} | {pct(r['bm_300'])} | {pct(r['bm_830'])} | {pct(r['ue_60'])} | {pct(r['bf'])} | {pct(r['sm_12'])} |")

tab_c = ["| Ano | US$ 3,00: renda IBGE | US$ 3,00: Banco Mundial | US$ 8,30: renda IBGE | US$ 8,30: Banco Mundial | Mediana BM ÷ mediana IBGE |",
         "|---|---|---|---|---|---|"]
for a in anos_comuns:
    r = comp.loc[a]
    tab_c.append(f"| {a} | {pct(r['bm_300'])} | {pct(r['bm_300_bancomundial'])} | {pct(r['bm_830'])} | {pct(r['bm_830_bancomundial'])} | "
                 f"{r['razao_medianas']:.2f} |".replace(".", ","))

mg = est.loc["Minas Gerais"]
pos_mg = list(est.index).index("Minas Gerais") + 1
r0, r1 = res.iloc[0], res.loc[ANO_FIM]
pior = res["bm_830"].idxmax()

rel = f"""# Passo 7 · Quantos brasileiros são pobres? Depende da régua

*Gerado automaticamente. Renda por pessoa de toda a casa (trabalho, aposentadoria, benefícios...), PNAD Contínua anual do IBGE, {anos[0]}–{ANO_FIM}, em reais de {ANO_FIM}.*

## Resposta curta

- Não existe "a" linha de pobreza. Dependendo da régua, o Brasil de {ANO_FIM} tem de **{pct(ult['bf'])}** a **{pct(ult['eua_oficial'])}** de pobres.
- **Número oficial do Banco Mundial ({ANO_BM}):** **{pct(comp.loc[ANO_BM, 'bm_830_bancomundial'])}** dos brasileiros abaixo de **US$ 8,30 por dia** (a linha para países de renda média-alta, como o Brasil) e **{pct(comp.loc[ANO_BM, 'bm_300_bancomundial'])}** na extrema pobreza (**US$ 3,00 por dia**). Em {anos[0]} eram {pct(comp.loc[anos[0], 'bm_830_bancomundial'])} e {pct(comp.loc[anos[0], 'bm_300_bancomundial'])}.
- **Com a renda do IBGE ({ANO_FIM}):** {pct(ult['bm_830'])} abaixo de US$ 8,30 ({brl(LINHAS['bm_830'][1])}/mês) e {pct(ult['bm_300'])} abaixo de US$ 3,00 ({brl(LINHAS['bm_300'][1])}/mês). O número é maior porque o Banco Mundial mede a renda de um jeito mais amplo (veja a prova real).
- Em todas as réguas de valor fixo, a pobreza de {ANO_FIM} é a menor desde {anos[0]}, e o pior ano foi {pior}. A exceção é a régua europeia (relativa): ela fica parada em torno de {pct(res['ue_60'].mean(), 0)}, porque a desigualdade mudou pouco. Todo mundo subiu junto, e quem estava embaixo continua longe do meio.
- Se o Brasil usasse a **régua dos EUA** (convertida pelo poder de compra), **{pct(ult['eua_oficial'])}** da população seria pobre.

![Réguas](../graficos/passo7_reguas.png)

{chr(10).join(tab)}

*Pessoas: % aplicado aos moradores em domicílios da PNAD Contínua de {ANO_POP}.*

## Como cada país mede

- **Banco Mundial:** linhas fixas em dólar de paridade de poder de compra (PPP), o mesmo dólar para todos os países, corrigido pelo custo de vida local. US$ 3,00 é a linha de extrema pobreza global; US$ 4,20 e US$ 8,30 são as linhas típicas de países de renda média-baixa e média-alta. O Brasil é de renda média-alta.
- **União Europeia:** pobreza **relativa**. É pobre quem ganha menos de 60% da renda mediana do próprio país. Mede desigualdade, não fome: se todo mundo dobrar de renda, a pobreza relativa não muda. (A UE usa renda "equivalente", que dá peso menor a crianças; aqui uso renda por pessoa, que é o que o IBGE publica.)
- **EUA:** a linha oficial nasceu em 1963, com a economista Mollie Orshansky: custo de uma dieta mínima × 3, porque as famílias gastavam cerca de um terço da renda com comida. Desde então é corrigida pela inflação. Em 2026, para uma família de 4 pessoas, é de US$ {EUA_FAMILIA_4:,} por ano. Convertida pelo poder de compra, dá **{brl(LINHAS['eua_oficial'][1])} por pessoa por mês**. Aplicando a mesma lógica com a cesta básica do DIEESE (média das capitais em {ANO_FIM}: {brl(cesta_media)}), com 3 cestas para uma família de 4 e ×3 para o resto das despesas, a linha fica em {brl(LINHAS['eua_comida'][1])} por pessoa. As duas contas chegam perto.
- **Brasil:** não tem linha oficial de pobreza. Os programas usam as suas: o Bolsa Família atende famílias com até **R$ {BOLSA_FAMILIA} por pessoa**, e o CadÚnico considera baixa renda até **½ salário mínimo por pessoa**.

## Ao longo do tempo

![Série](../graficos/passo7_serie.png)

{chr(10).join(tab_s)}

Cuidado com 2020: o Auxílio Emergencial derrubou a pobreza artificialmente naquele ano, e ela voltou a subir em 2021 quando o auxílio diminuiu.

## Estados

Minas Gerais: **{pct(mg['bm_830'])}** abaixo de US$ 8,30/dia ({pos_mg}º mais pobre de 27) e **{pct(mg['bm_300'])}** abaixo de US$ 3,00/dia.

![Estados](../graficos/passo7_estados.png)

## Prova real: a conta bate com a do Banco Mundial?

**Não bate exatamente, e o motivo é a definição de renda.** O Banco Mundial usa os mesmos microdados da PNAD, mas harmoniza a renda do seu jeito (base SEDLAC, comum a toda a América Latina). Entre outros ajustes, costuma somar um aluguel estimado para quem mora em casa própria, e usa deflatores próprios. Resultado: a renda mediana dele fica **{(razao_min - 1) * 100:.0f}% a {(razao_max - 1) * 100:.0f}% maior que a do IBGE** na mesma unidade. Com renda maior, menos gente fica abaixo da linha.

{chr(10).join(tab_c)}

As duas séries andam juntas: sobem e descem nos mesmos anos. Exceção: 2020-21, quando o Banco Mundial usa outra entrevista da PNAD (a 5ª visita), que capta melhor o Auxílio Emergencial. Lição: **o número de pobres muda vários pontos só de mudar a definição de renda**, sem ninguém ganhar ou perder um real. Por isso todo número de pobreza tem que vir com a régua e a definição junto.

Neste relatório, as linhas do Banco Mundial aparecem nas duas versões; as outras réguas usam a renda do IBGE, que é a mesma que o governo usa para o Bolsa Família e o CadÚnico.

## Fontes

- IBGE: PNAD Contínua anual, tabela 7526 (limites das faixas de renda por pessoa); IPCA, tabela 1737
- Banco Mundial: Poverty and Inequality Platform (pobreza oficial do Brasil) e fator PPP de consumo privado (indicador PA.NUS.PRVT.PP); linhas de US$ 3,00, 4,20 e 8,30 atualizadas em junho/2025
- EUA: HHS Poverty Guidelines 2026 (Federal Register, 15/01/2026)
- União Europeia: Eurostat, taxa de risco de pobreza (60% da mediana)
- Cesta básica: DIEESE (passo 2)
"""
(REL / "passo7.md").write_text(rel.replace("US$ 33,000", "US$ 33.000"), encoding="utf-8")
print({k: round(v[1]) for k, v in LINHAS.items()}, "UE", round(res.loc[ANO_FIM, "linha_ue_reais"]))
print(res.round(1).to_string())
print(comp.round(1).to_string())
print("razao", razao_min, razao_max, "MG", mg.round(1).to_dict(), pos_mg)
