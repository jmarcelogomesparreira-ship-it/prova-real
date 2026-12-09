"""Passo 6b - O povo está comendo mais e melhor?

- Insegurança alimentar (escala EBIA): IBGE 2004, 2009, 2013 (PNAD), 2018 (POF), 2023-24 (PNAD Contínua)
- Comparação com a pesquisa independente da Rede PENSSAN (2020 e 2022)
- O que as famílias compram para comer em casa: POF 2002-03, 2008-09, 2017-18
- Ultraprocessados: POF (IBGE) e PNS 2019

Gera dados/passo6/*, graficos/passo6_*.png e relatorios/passo6.md
"""
import json
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
COM = RAIZ / "dados" / "brutos" / "comida"
SAIDA = RAIZ / "dados" / "passo6"
GRAF = RAIZ / "graficos"
REL = RAIZ / "relatorios"
for p in (SAIDA, GRAF, REL):
    p.mkdir(parents=True, exist_ok=True)

AZUL, LARANJA, VERMELHO, CINZA, VERDE = "#2563eb", "#ea580c", "#dc2626", "#9ca3af", "#16a34a"
plt.rcParams.update({"text.parse_math": False, "figure.dpi": 130, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25})

# Números publicados (não estão no SIDRA), com a fonte:
# Rede PENSSAN, I e II VIGISAN: insegurança alimentar grave na população
PENSSAN = {2020: 9.0, 2022: 15.5}            # % da população; 2022 = 33,1 milhões de pessoas
# IBGE, POF 2017-2018, "Avaliação nutricional da disponibilidade domiciliar de alimentos" (abr/2020):
ULTRAPROCESSADOS = {2002: 12.6, 2008: 16.0, 2018: 18.4}   # % das calorias compradas para casa
IN_NATURA = {2002: 53.3, 2008: 50.4, 2018: 49.5}


def ler(tab):
    d = pd.DataFrame(json.loads((COM / f"{tab}.json").read_text(encoding="utf-8"))[1:])
    d = d[~d["D2N"].str.startswith("Coeficiente")]
    d = d[pd.to_numeric(d["V"], errors="coerce").notna()].copy()
    d["valor"] = d["V"].astype(float)
    return d


def pct(v, casas=1):
    return f"{v:.{casas}f}%".replace(".", ",")


def num(v, casas=1):
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAF / nome)
    plt.close(fig)


# ---------- 1. série da insegurança alimentar ----------
ods = ler(6665)
ods["ano"] = ods["D3N"].astype(int)
mor = ods[ods["D2N"] == "Moradores em domicílios particulares"].pivot_table(index="ano", columns="D4N", values="valor")
dom = ods[ods["D2N"] == "Domicílios particulares"].pivot_table(index="ano", columns="D4N", values="valor")
rur = ods[ods["D2N"] == "Moradores em domicílios particulares rurais"].pivot_table(index="ano", columns="D4N", values="valor")
G, M, L, I, S = ("Com insegurança alimentar grave", "Com insegurança alimentar moderada",
                 "Com insegurança alimentar leve", "Com insegurança alimentar", "Com segurança alimentar")

# população para transformar % em pessoas
pc = ler(9552)
pc = pc[(pc["D1N"] == "Brasil") & (pc["D4N"] == "Total")]
mor_n = pc[pc["D2N"] == "Moradores em domicílios"].pivot_table(index="D3N", columns="D5N", values="valor")
pop = {}
est = pd.read_csv(RAIZ / "dados" / "brutos" / "municipios" / "6579.csv.gz", dtype=str)
est["V"] = pd.to_numeric(est["V"], errors="coerce")
pop_est = est.groupby("D3C")["V"].sum()
for a in mor.index:
    if str(a) in mor_n.index:
        pop[a] = mor_n.loc[str(a), "Total"] * 1000
    elif str(a) in pop_est.index:
        pop[a] = pop_est[str(a)]
serie = mor.copy()
serie["pop"] = pd.Series(pop)
serie["pessoas_grave_mi"] = serie[G] * serie["pop"] / 100 / 1e6
serie["pessoas_mod_grave_mi"] = (serie[G] + serie[M]) * serie["pop"] / 100 / 1e6
serie.to_csv(SAIDA / "inseguranca_alimentar_brasil.csv")
A0, A1 = int(serie.index.min()), int(serie.index.max())

# ---------- 2. quem passa mais fome (PNAD Contínua) ----------
# taxa = domicílios do grupo em cada situação ÷ total de domicílios do grupo
cor = ler(9554)
cor = cor[cor["D2N"] == "Domicílios"].pivot_table(index=["D3N", "D5N"], columns="D4N", values="valor")
cor = cor.div(cor["Total"], axis=0) * 100
renda = ler(9558)
renda = renda[(renda["D2N"] == "Domicílios") & (renda["D6N"] == "Total")]
renda = renda.pivot_table(index=["D3N", "D5N"], columns="D4N", values="valor")
renda = renda.div(renda["Total"], axis=0) * 100
ORDEM_RENDA = ["Até ¼ salário mínimo", "Mais de 1/4 a 1/2 do salário mínimo", "Mais de 1/2 a 1 salário mínimo",
               "Mais de 1 a 2 salários mínimos", "Mais de 2 salários mínimos", "Total"]
uf = pc_all = ler(9552)
uf = uf[(uf["D2N"] == "Distribuição percentual dos moradores em domicílios") & (uf["D4N"] == "Total") & (uf["D3N"] == str(A1))]
uf = uf.pivot_table(index="D1N", columns="D5N", values="valor")
uf["mod_grave"] = uf[G] + uf[M]
uf.round(1).to_csv(SAIDA / f"inseguranca_por_estado_{A1}.csv")
cor.round(1).to_csv(SAIDA / "inseguranca_por_cor.csv")
renda.round(1).to_csv(SAIDA / "inseguranca_por_renda.csv")

# ---------- 3. o que se compra para comer (POF) ----------
pof = ler(2393)
pof = pof[pof["D1N"] == "Brasil"].pivot_table(index="D4N", columns="D3N", values="valor")
pof.to_csv(SAIDA / "pof_aquisicao_kg_por_pessoa.csv")
ITENS = {
    "Arroz": "1.1.2 Arroz polido", "Feijão (todos)": "1.2 Leguminosas", "Carne bovina": None,
    "Frango": "10.1 Aves", "Ovos": "10.2 Ovos", "Leite": "11.1 Leite e creme de leite",
    "Frutas": "3. Frutas", "Hortaliças": "2. Hortaliças", "Pão francês": "6.1.7 Pão francês",
    "Açúcar": "12.1 Açúcares", "Refrigerantes": None, "Cerveja": "15.1.3 Cerveja",
    "Alimentos preparados": "16.1 Alimentos preparados",
}
linhas = []
for nome, cod in ITENS.items():
    if nome == "Carne bovina":
        v = pof.loc[["7.1 Carnes bovinas de primeira", "7.2 Carnes bovinas de segunda", "7.3 Carnes bovinas outras"]].sum()
    elif nome == "Refrigerantes":
        v = pof.loc[[i for i in pof.index if i.startswith("15.2.") and "Refrigerante" in i]].sum()
    else:
        v = pof.loc[cod]
    linhas.append({"alimento": nome, "2002-03": v["2002"], "2008-09": v["2008"], "2017-18": v["2018"],
                   "var_pct": (v["2018"] / v["2002"] - 1) * 100})
itens = pd.DataFrame(linhas)
itens.to_csv(SAIDA / "pof_itens_principais.csv", index=False)

# ---------- 4. ultraprocessados (PNS 2019) ----------
pns = ler(7710)
pns_pct = pns[(pns["D1N"] == "Brasil") & pns["D2N"].str.startswith("Percentual") & (pns["D4N"] == "Total") & (pns["D5N"] == "Total")]
pns_br = float(pns_pct["valor"].iloc[0]) if len(pns_pct) else None
pns_r = ler(7715)
pns_r = pns_r[(pns_r["D1N"] == "Brasil") & pns_r["D2N"].str.startswith("Percentual")]
col_faixa = [c for c in pns_r.columns if c.startswith("D") and c.endswith("N") and c not in ("D1N", "D2N", "D3N")]

# ---------- gráficos ----------
fig, ax = plt.subplots(figsize=(9, 4))
anos = list(serie.index)
# uma barra por pesquisa; PENSSAN entra em barras separadas, em cinza, porque é outra pesquisa
pos = {2004: 0, 2009: 1, 2013: 2, 2018: 3, 2020: 4, 2022: 5, 2023: 6, 2024: 7}
x_ibge = [pos[a] for a in anos]
ax.bar(x_ibge, serie[L], color="#fde68a", label="Leve (preocupação, comida de pior qualidade)")
ax.bar(x_ibge, serie[M], bottom=serie[L], color=LARANJA, label="Moderada (adultos comendo menos)")
ax.bar(x_ibge, serie[G], bottom=serie[L] + serie[M], color=VERMELHO, label="Grave (fome)")
for a in anos:
    ax.text(pos[a], serie.loc[a, I] + .8, pct(serie.loc[a, I], 0), ha="center", fontsize=7)
    ax.text(pos[a], serie.loc[a, L] + serie.loc[a, M] + serie.loc[a, G] / 2, pct(serie.loc[a, G]),
            ha="center", va="center", fontsize=6.5, color="white", fontweight="bold")
ax.bar([pos[a] for a in PENSSAN], list(PENSSAN.values()), color=CINZA, hatch="//", edgecolor="white",
       label="Fome segundo a Rede PENSSAN (outra pesquisa, sem os outros níveis)")
for a, v in PENSSAN.items():
    ax.text(pos[a], v + .8, pct(v), ha="center", fontsize=7)
ax.set_xticks(list(pos.values()), [str(k) for k in pos])
ax.set_ylabel("% dos moradores")
ax.set_ylim(0, 50)
ax.set_title("Insegurança alimentar no Brasil (escala EBIA)", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7, loc="upper right", ncol=2)
salvar(fig, "passo6_inseguranca_serie.png")

fig, ax = plt.subplots(figsize=(9, 4.4))
it = itens.sort_values("var_pct")
cores = [VERDE if v >= 0 else VERMELHO for v in it["var_pct"]]
ax.barh(it["alimento"], it["var_pct"], color=cores)
for i, (v, a, b) in enumerate(zip(it["var_pct"], it["2002-03"], it["2017-18"])):
    ax.text(v + (1.5 if v >= 0 else -1.5), i, f"{v:+.0f}%  ({num(a)} → {num(b)} kg)", va="center",
            ha="left" if v >= 0 else "right", fontsize=7)
ax.set_xlim(it["var_pct"].min() - 45, it["var_pct"].max() + 45)
ax.axvline(0, color="#000", lw=.6)
ax.set_title("Comida comprada para casa, kg por pessoa por ano: 2002-03 → 2017-18 (POF)", loc="left", fontsize=10)
salvar(fig, "passo6_pof_itens.png")

fig, ax = plt.subplots(figsize=(9, 3.4))
xs = list(ULTRAPROCESSADOS)
ax.plot(xs, list(IN_NATURA.values()), color=VERDE, lw=2.2, marker="o", label="In natura ou minimamente processados")
ax.plot(xs, list(ULTRAPROCESSADOS.values()), color=VERMELHO, lw=2.2, marker="o", label="Ultraprocessados")
for x in xs:
    ax.text(x, IN_NATURA[x] + 1.5, pct(IN_NATURA[x]), ha="center", fontsize=7, color=VERDE)
    ax.text(x, ULTRAPROCESSADOS[x] + 1.5, pct(ULTRAPROCESSADOS[x]), ha="center", fontsize=7, color=VERMELHO)
ax.set_xticks(xs, ["2002-03", "2008-09", "2017-18"])
ax.set_ylim(0, 65)
ax.set_title("% das calorias compradas para casa (IBGE, POF)", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7)
salvar(fig, "passo6_ultraprocessados.png")

fig, ax = plt.subplots(figsize=(9, 6))
u = uf.drop(index=[i for i in uf.index if i in ("Brasil", "Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste")]).sort_values("mod_grave")
ax.barh(u.index, u[G], color=VERMELHO, label="Grave")
ax.barh(u.index, u[M], left=u[G], color=LARANJA, label="Moderada")
for i, v in enumerate(u["mod_grave"]):
    ax.text(v + .2, i, pct(v), va="center", fontsize=7)
ax.get_yticklabels()
for lbl in ax.get_yticklabels():
    if lbl.get_text() == "Minas Gerais":
        lbl.set_color(LARANJA)
        lbl.set_fontweight("bold")
ax.set_title(f"Moradores em insegurança alimentar moderada ou grave, por estado ({A1})", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7, loc="lower right")
salvar(fig, "passo6_estados.png")

# ---------- relatório ----------
tab_serie = ["| Ano | Fonte | Com insegurança (qualquer nível) | Moderada | Grave (fome) | Pessoas com fome |", "|---|---|---|---|---|---|"]
FONTE = {2004: "PNAD", 2009: "PNAD", 2013: "PNAD", 2018: "POF 2017-18", 2023: "PNAD Contínua", 2024: "PNAD Contínua"}
for a in anos:
    r = serie.loc[a]
    tab_serie.append(f"| {a} | {FONTE.get(a, '')} | {pct(r[I])} | {pct(r[M])} | {pct(r[G])} | {num(r['pessoas_grave_mi'])} milhões |")

ult = str(A1)
tab_cor = ["| Cor ou raça do responsável | Domicílios com insegurança | Moderada | Grave |", "|---|---|---|---|"]
for c in ("Branca", "Parda", "Preta", "Total"):
    r = cor.loc[(ult, c)]
    tab_cor.append(f"| {c} | {pct(r[I])} | {pct(r[M])} | {pct(r[G])} |")
tab_renda = ["| Renda por pessoa | Domicílios com insegurança | Moderada ou grave |", "|---|---|---|"]
for c in [o for o in ORDEM_RENDA if o in renda.loc[ult].index]:
    r = renda.loc[(ult, c)]
    tab_renda.append(f"| {c} | {pct(r[I])} | {pct(r['Com insegurança alimentar moderada ou grave'])} |")

tab_itens = ["| Alimento | 2002-03 | 2008-09 | 2017-18 | Variação |", "|---|---|---|---|---|"]
for _, r in itens.iterrows():
    tab_itens.append(f"| {r['alimento']} | {num(r['2002-03'])} kg | {num(r['2008-09'])} kg | {num(r['2017-18'])} kg | {r['var_pct']:+.0f}% |")

mg = uf.loc["Minas Gerais"]
pos_mg = list(uf.drop(index=["Brasil", "Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"]).sort_values("mod_grave", ascending=False).index).index("Minas Gerais") + 1
r13, r18, r24 = serie.loc[2013], serie.loc[2018], serie.loc[A1]

rel = f"""# Passo 6 · O povo está comendo mais e melhor?

*Gerado automaticamente. Insegurança alimentar medida pela Escala Brasileira de Insegurança Alimentar (EBIA), a mesma régua em todas as pesquisas do IBGE de {A0} a {A1}.*

## Resposta curta

- **Fome (insegurança grave):** {pct(serie.loc[A0, G])} dos brasileiros em {A0} → {pct(r13[G])} em 2013 (menor nível da série) → {pct(r18[G])} em 2018 → **{pct(r24[G])} em {A1}**, cerca de **{num(r24['pessoas_grave_mi'])} milhões de pessoas**.
- **Qualquer nível de insegurança:** {pct(serie.loc[A0, I])} em {A0} → {pct(r13[I])} em 2013 → **{pct(r18[I])} em 2018** (pior que 2009) → **{pct(r24[I])} em {A1}**.
- **Comida de pior qualidade:** os ultraprocessados subiram de 12,6% para 18,4% das calorias compradas para casa entre 2002-03 e 2017-18. Os alimentos in natura caíram de 53,3% para 49,5%.
- **Compra-se menos comida básica para casa:** arroz, feijão, carne bovina, leite, farinha e açúcar caíram muito em kg por pessoa. Parte disso é gente comendo mais fora de casa (veja os cuidados no fim).

![Série](../graficos/passo6_inseguranca_serie.png)

{chr(10).join(tab_serie)}

### E entre 2018 e 2023?

O IBGE não mediu a fome nesse período. Quem mediu foi a **Rede PENSSAN**, uma rede de pesquisadores de universidades, com a mesma escala EBIA: **9,0% da população com fome no fim de 2020** e **15,5% (33,1 milhões de pessoas) entre o fim de 2021 e o começo de 2022**.

Esses números são bem mais altos que os do IBGE antes e depois. A pesquisa é outra, com amostra e época diferentes (o auge da pandemia), então não dá para colar as duas séries numa linha só. As duas pesquisas concordam na direção: a fome subiu de 2013 para 2018, disparou na pandemia e voltou a cair em 2023-24.

## Quem passa mais fome ({A1})

{chr(10).join(tab_cor)}

{chr(10).join(tab_renda)}

- Na área rural a situação é pior: {pct(rur.loc[A1, I])} dos moradores do campo têm algum nível de insegurança, e {pct(rur.loc[A1, G])} passam fome.
- **Minas Gerais:** {pct(mg['mod_grave'])} dos moradores em insegurança moderada ou grave ({pos_mg}º pior de 27); {pct(mg[G])} em insegurança grave.

![Estados](../graficos/passo6_estados.png)

## O que o brasileiro compra para comer em casa

![POF](../graficos/passo6_pof_itens.png)

{chr(10).join(tab_itens)}

## Qualidade: ultraprocessados

![Ultraprocessados](../graficos/passo6_ultraprocessados.png)

- Ultraprocessados são produtos de fábrica com muitos aditivos: refrigerante, salgadinho, biscoito recheado, macarrão instantâneo, embutidos, nuggets.
- Pesquisa Nacional de Saúde 2019: **{pct(pns_br) if pns_br else 's/d'} dos adultos** comeram 5 ou mais tipos de ultraprocessados no dia anterior à entrevista.

## Cuidados

- **POF = comida comprada para casa.** Não entra o que se come fora (restaurante, marmita, lanche, refeitório da empresa), que ganhou espaço nesses 15 anos. Comprar menos arroz e feijão para casa não quer dizer necessariamente comer menos.
- A POF mais recente é de 2017-18. A próxima vai mostrar o que aconteceu depois da pandemia e da inflação de alimentos de 2020-22.
- 2018 vem da POF e os outros anos da PNAD. O IBGE considera as duas comparáveis, porque usam a mesma escala, mas a pesquisa é diferente.

## Fontes

- IBGE/SIDRA: tabela 6665 (série ODS 2.1.2), 9552, 9554 e 9558 (PNAD Contínua), 2393 (POF, aquisição per capita), 7710 (PNS 2019); população: tabela 6579.
- IBGE, POF 2017-2018: Avaliação nutricional da disponibilidade domiciliar de alimentos (abril/2020), percentuais de ultraprocessados e in natura.
- Rede PENSSAN: I e II Inquérito Nacional sobre Insegurança Alimentar no Contexto da Pandemia da Covid-19 (VIGISAN), 2021 e 2022.
"""
(REL / "passo6.md").write_text(rel, encoding="utf-8")
print(serie[[I, M, G, "pop", "pessoas_grave_mi"]].round(2).to_string())
print(itens.round(1).to_string())
print("pns", pns_br, "MG", mg["mod_grave"], pos_mg)
print(cor.loc[ult].round(1).to_string())
print(renda.loc[ult].round(1).to_string())
