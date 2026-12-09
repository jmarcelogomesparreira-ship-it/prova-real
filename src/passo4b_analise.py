"""Passo 4b - Quanto cada cidade movimenta e quanto fica no bolso do povo?

Cruza, para todos os municípios:
- PIB e valor adicionado por setor (IBGE, PIB dos Municípios)
- renda por pessoa das famílias (Censo 2010 e 2022)
- pobreza local: moradores com até 1/4 e 1/2 salário mínimo por pessoa (Censo 2022)
- cor ou raça (Censo 2010 e 2022)
- empregos formais e salário médio (Cadastro Central de Empresas)

Gera dados/passo4/*, graficos/passo4_*.png e relatorios/passo4.md
"""
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
MUN = RAIZ / "dados" / "brutos" / "municipios"
SAIDA = RAIZ / "dados" / "passo4"
GRAF = RAIZ / "graficos"
REL = RAIZ / "relatorios"
for p in (SAIDA, GRAF, REL):
    p.mkdir(parents=True, exist_ok=True)

FOCO = 3134400  # Iturama
VIZINHOS = {3114550: "Carneirinho", 3138625: "Limeira do Oeste", 3170438: "União de Minas",
            3161304: "São Francisco de Sales", 3111101: "Campina Verde", 3127107: "Frutal",
            3127008: "Fronteira", 3133402: "Itapagipe"}
AZUL, LARANJA, CINZA, VERDE, VERMELHO = "#2563eb", "#ea580c", "#9ca3af", "#16a34a", "#dc2626"
plt.rcParams.update({"text.parse_math": False, "figure.dpi": 130, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25})


def brl(v, casas=0):
    return f"R$ {v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ler(tab):
    d = pd.read_csv(MUN / f"{tab}.csv.gz", dtype=str)
    d = d[pd.to_numeric(d["V"], errors="coerce").notna()].copy()
    d["V"] = d["V"].astype(float)
    d["cod"] = d["D1C"].astype(int)
    return d


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAF / nome)
    plt.close(fig)


lista = pd.read_csv(MUN / "municipios_lista.csv.gz").set_index("cod")

# ---------- IPCA (para corrigir valores) ----------
ip = pd.DataFrame(json.loads((RAIZ / "dados" / "brutos" / "ibge_ipca_indice.json").read_text())[1:])
ip = ip[pd.to_numeric(ip["V"], errors="coerce").notna()]
ip["ano"] = ip["D3C"].str[:4].astype(int)
ip["mes"] = ip["D3C"].str[4:].astype(int)
ip["v"] = ip["V"].astype(float)
ipca_ano = ip.groupby("ano")["v"].mean()
ipca_jul = ip[ip["mes"] == 7].set_index("ano")["v"]

# ---------- PIB ----------
pib = ler(5938)
VAR_PIB = {"37": "pib", "543": "impostos", "498": "vab", "513": "vab_agro", "517": "vab_industria",
           "6575": "vab_servicos", "525": "vab_adm_publica"}
pib["var"] = pib["D2C"].map(VAR_PIB)
pib["ano"] = pib["D3C"].astype(int)
pib_w = pib.pivot_table(index=["cod", "ano"], columns="var", values="V").reset_index()
for c in VAR_PIB.values():
    pib_w[c] = pib_w[c] * 1000  # tabela vem em mil reais
ANO_PIB = int(pib_w["ano"].max())
ANO_VAB = int(pib_w.dropna(subset=["vab_industria"])["ano"].max())

# ---------- população ----------
pop_est = ler(6579)
pop_est["ano"] = pop_est["D3C"].astype(int)
cor = ler(9605)
cor["ano"] = cor["D3C"].astype(int)
pop_censo = cor[cor["D4C"] == "95251"].pivot_table(index="cod", columns="ano", values="V")
pop = pop_est.pivot_table(index="cod", columns="ano", values="V")
for a in (2010, 2022):
    pop[a] = pop_censo[a]
pop = pop.reindex(columns=range(2001, ANO_PIB + 1)).T.interpolate(limit_direction="both").T

pib_w["pop"] = [pop.at[c, a] if c in pop.index else np.nan for c, a in zip(pib_w["cod"], pib_w["ano"])]
pib_w["pib_pc"] = pib_w["pib"] / pib_w["pop"]
pib_w["pib_pc_real"] = pib_w["pib_pc"] * ipca_ano[ANO_PIB] / pib_w["ano"].map(ipca_ano)
pib_w.to_csv(SAIDA / "pib_municipios_serie.csv.gz", index=False)

# ---------- renda (Censo) ----------
r22 = ler(10295)
renda22 = r22[(r22["D5C"] == "95251")].pivot_table(index="cod", columns="D2C", values="V")
renda22.columns = ["renda_pc_media_2022" if c == "13431" else "renda_pc_mediana_2022" for c in renda22.columns]
renda_cor = r22[(r22["D2C"] == "13431")].pivot_table(index="cod", columns="D5C", values="V")
r10 = ler(3578)
renda10 = r10[r10["D5C"] == "9680"].pivot_table(index="cod", columns="D2C", values="V")
renda10 = renda10.rename(columns={"2012": "renda_pc_media_2010", "2013": "renda_pc_mediana_2010"})
renda10 = renda10[["renda_pc_media_2010", "renda_pc_mediana_2010"]]
faixa10 = r10[r10["D2C"] == "2035"].pivot_table(index="cod", columns="D5C", values="V")
mor10 = faixa10["9680"]
pobres10_14 = (faixa10["12009"] + faixa10["12010"]) / mor10 * 100
pobres10_12 = (faixa10["12009"] + faixa10["12010"] + faixa10["9682"]) / mor10 * 100

faixa = ler(10296).pivot_table(index="cod", columns="D6C", values="V")
moradores = faixa["9680"]
pobres_14 = faixa["9681"] / moradores * 100
pobres_12 = (faixa["9681"] + faixa["9682"]) / moradores * 100

# ---------- cor ou raça ----------
cor22 = cor[cor["ano"] == 2022].pivot_table(index="cod", columns="D4C", values="V")
pct_negros_22 = (cor22["2777"] + cor22["2779"]) / cor22["95251"] * 100

# ---------- empregos formais ----------
emp = ler(1685)
emp["ano"] = emp["D3C"].astype(int)
emp_w = emp.pivot_table(index=["cod", "ano"], columns="D2C", values="V").reset_index()
emp_w = emp_w.rename(columns={"367": "empresas", "707": "pessoal_total", "708": "assalariados",
                              "1606": "salario_medio_sm", "10143": "salario_medio_reais"})
ANO_EMP = int(emp_w["ano"].max())
ANO_EMP_INI = int(emp_w["ano"].min())
emp_w["salario_real"] = emp_w["salario_medio_reais"] * ipca_ano[ANO_EMP] / emp_w["ano"].map(ipca_ano)
emp_w["pop"] = [pop.at[c, a] if c in pop.index else np.nan for c, a in zip(emp_w["cod"], emp_w["ano"])]
emp_w["assalariados_por_100"] = emp_w["assalariados"] / emp_w["pop"] * 100
emp_w.to_csv(SAIDA / "empregos_formais_serie.csv.gz", index=False)

# ---------- tabela única por município ----------
p22 = pib_w[pib_w["ano"] == 2022].set_index("cod")
pvab = pib_w[pib_w["ano"] == ANO_VAB].set_index("cod")
pfim = pib_w[pib_w["ano"] == ANO_PIB].set_index("cod")
pini = pib_w[pib_w["ano"] == 2002].set_index("cod")
e_fim = emp_w[emp_w["ano"] == ANO_EMP].set_index("cod")
e_ini = emp_w[emp_w["ano"] == ANO_EMP_INI].set_index("cod")
fator_censo = ipca_jul[2022] / ipca_jul[2010]

t = lista.copy()
t["populacao_2022"] = pop_censo[2022]
t["populacao_2010"] = pop_censo[2010]
t[f"pib_{ANO_PIB}"] = pfim["pib"]
t[f"pib_pc_{ANO_PIB}"] = pfim["pib_pc"]
t["pib_pc_2022"] = p22["pib_pc"]
t[f"pib_pc_real_var_2002_{ANO_PIB}_pct"] = (pfim["pib_pc_real"] / pini["pib_pc_real"] - 1) * 100
for s in ("agro", "industria", "servicos", "adm_publica"):
    t[f"pct_{s}_{ANO_VAB}"] = pvab[f"vab_{s}"] / pvab["vab"] * 100
t = t.join(renda22).join(renda10)
t["renda_pc_real_var_2010_2022_pct"] = (t["renda_pc_media_2022"] / (t["renda_pc_media_2010"] * fator_censo) - 1) * 100
t["mediana_real_var_2010_2022_pct"] = (t["renda_pc_mediana_2022"] / (t["renda_pc_mediana_2010"] * fator_censo) - 1) * 100
# Quanto do PIB vira renda das famílias que moram na cidade (aproximado):
# renda por pessoa x 12 meses x moradores / PIB do ano
t["renda_familias_sobre_pib_pct"] = t["renda_pc_media_2022"] * 12 * moradores / p22["pib"] * 100
t["pct_ate_1_4_sm_2022"] = pobres_14
t["pct_ate_1_2_sm_2022"] = pobres_12
t["pct_ate_1_4_sm_2010"] = pobres10_14
t["pct_ate_1_2_sm_2010"] = pobres10_12
t["pct_pretos_pardos_2022"] = pct_negros_22
t["renda_pc_branca_2022"] = renda_cor.get("2776")
t["renda_pc_preta_2022"] = renda_cor.get("2777")
t["renda_pc_parda_2022"] = renda_cor.get("2779")
t[f"assalariados_{ANO_EMP}"] = e_fim["assalariados"]
t[f"assalariados_{ANO_EMP_INI}"] = e_ini["assalariados"]
t[f"assalariados_por_100_hab_{ANO_EMP}"] = e_fim["assalariados_por_100"]
t[f"salario_medio_{ANO_EMP}"] = e_fim["salario_medio_reais"]
t[f"salario_real_var_{ANO_EMP_INI}_{ANO_EMP}_pct"] = (e_fim["salario_real"] / e_ini["salario_real"] - 1) * 100
t = t[t["populacao_2022"].notna()]
t.round(2).to_csv(SAIDA / "municipios.csv")

# ---------- Brasil (somando os municípios) ----------
tot_renda = (t["renda_pc_media_2022"] * 12 * moradores.reindex(t.index)).sum()
tot_pib = p22["pib"].reindex(t.index).sum()
br_ratio = tot_renda / tot_pib * 100
pop_tot = t["populacao_2022"].sum()


def ponderado(col):
    m = t[col].notna()
    return float((t.loc[m, col] * t.loc[m, "populacao_2022"]).sum() / t.loc[m, "populacao_2022"].sum())


pct_pop_renda_subiu = float(t.loc[t["renda_pc_real_var_2010_2022_pct"] > 0, "populacao_2022"].sum() / pop_tot * 100)
n_renda_subiu = int((t["renda_pc_real_var_2010_2022_pct"] > 0).sum())
br_pobres14 = float(faixa["9681"].sum() / moradores.sum() * 100)
br_pobres12 = float((faixa["9681"] + faixa["9682"]).sum() / moradores.sum() * 100)
br10_14 = float((faixa10["12009"] + faixa10["12010"]).sum() / mor10.sum() * 100)
br10_12 = float((faixa10["12009"] + faixa10["12010"] + faixa10["9682"]).sum() / mor10.sum() * 100)
br_renda10 = float((t["renda_pc_media_2010"] * mor10.reindex(t.index)).sum() / mor10.reindex(t.index)[t["renda_pc_media_2010"].notna()].sum())
br_renda22 = float((t["renda_pc_media_2022"] * moradores.reindex(t.index)).sum() / moradores.reindex(t.index)[t["renda_pc_media_2022"].notna()].sum())
br_renda_var = (br_renda22 / (br_renda10 * fator_censo) - 1) * 100

# ---------- foco: Iturama e vizinhos ----------
grupo = [FOCO] + list(VIZINHOS)
viz = t.loc[[c for c in grupo if c in t.index]].copy()
viz.round(1).to_csv(SAIDA / "iturama_e_vizinhos.csv")
it = t.loc[FOCO]
it_pib = pib_w[pib_w["cod"] == FOCO].set_index("ano")
it_emp = emp_w[emp_w["cod"] == FOCO].set_index("ano")
mg = t[t["uf"] == "MG"]
rank_mg_renda = int((mg["renda_pc_media_2022"] > it["renda_pc_media_2022"]).sum() + 1)
rank_mg_pib = int((mg["pib_pc_2022"] > it["pib_pc_2022"]).sum() + 1)

# ---------- gráficos ----------
fig, ax = plt.subplots(figsize=(9, 5))
v = t.dropna(subset=["pib_pc_2022", "renda_pc_media_2022"])
ax.scatter(v["pib_pc_2022"] / 12, v["renda_pc_media_2022"], s=4, color=CINZA, alpha=.35, lw=0, label="outros municípios")
vv = v.loc[v.index.intersection(list(VIZINHOS))]
ax.scatter(vv["pib_pc_2022"] / 12, vv["renda_pc_media_2022"], s=25, color=AZUL, label="vizinhos (ver gráfico abaixo)")
ax.scatter([it["pib_pc_2022"] / 12], [it["renda_pc_media_2022"]], s=70, color=LARANJA, zorder=5, label="Iturama")
ax.annotate("Iturama", (it["pib_pc_2022"] / 12, it["renda_pc_media_2022"]), xytext=(6, -10),
            textcoords="offset points", color=LARANJA, fontweight="bold")
x = np.logspace(2.3, 5, 50)
for frac, txt in ((1, "renda = PIB"), (.25, "25% do PIB")):
    ax.plot(x, x * frac, color="#000", lw=.6, ls="--", alpha=.4)
    ax.text(x[-12], x[-12] * frac * 1.08, txt, fontsize=7, color="#555", rotation=28)
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("PIB por habitante, por mês (2022)")
ax.set_ylabel("Renda das famílias por pessoa, por mês (Censo 2022)")
ax.xaxis.set_major_formatter(lambda v_, _: brl(v_))
ax.yaxis.set_major_formatter(lambda v_, _: brl(v_))
ax.set_title("A riqueza que a cidade produz × a renda que chega nas casas (5.570 municípios)", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7, loc="upper left")
salvar(fig, "passo4_pib_x_renda.png")

fig, ax = plt.subplots(figsize=(9, 4))
vz = viz.sort_values("pib_pc_2022", ascending=False)
xs = np.arange(len(vz))
ax.bar(xs - .2, vz["pib_pc_2022"] / 12, .4, color=CINZA, label="PIB por habitante/mês")
ax.bar(xs + .2, vz["renda_pc_media_2022"], .4, color=[LARANJA if c == FOCO else AZUL for c in vz.index],
       label="Renda das famílias por pessoa/mês")
for i, (a, b) in enumerate(zip(vz["pib_pc_2022"] / 12, vz["renda_pc_media_2022"])):
    ax.text(i + .2, b, f"{b / a * 100:.0f}%", ha="center", va="bottom", fontsize=7)
ax.set_xticks(xs, vz["municipio"], rotation=20, ha="right")
ax.yaxis.set_major_formatter(lambda v_, _: brl(v_))
ax.set_title("Iturama e vizinhos: PIB × renda que chega nas casas (2022). % = quanto do PIB vira renda",
             loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7)
salvar(fig, "passo4_iturama_vizinhos.png")

fig, ax1 = plt.subplots(figsize=(9, 3.8))
ax1.plot(it_pib.index, it_pib["pib_pc_real"] / 12, color=CINZA, lw=2, marker="o", ms=3, label="PIB por habitante/mês (real)")
ax1.yaxis.set_major_formatter(lambda v_, _: brl(v_))
ax2 = ax1.twinx()
ax2.plot(it_emp.index, it_emp["assalariados"], color=AZUL, lw=2, marker="o", ms=3, label="Empregados com carteira/assalariados")
ax2.spines["right"].set_visible(True)
ax2.grid(False)
ax1.set_title(f"Iturama: PIB por habitante (reais de {ANO_PIB}) e empregos formais", loc="left", fontsize=10)
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, frameon=False, fontsize=7, loc="upper left")
salvar(fig, "passo4_iturama_serie.png")

fig, ax = plt.subplots(figsize=(9, 3.6))
g = t["renda_pc_real_var_2010_2022_pct"].dropna().clip(-60, 120)
ax.hist(g, bins=60, color=AZUL, alpha=.8)
ax.axvline(0, color="#000", lw=.8)
ax.axvline(it["renda_pc_real_var_2010_2022_pct"], color=LARANJA, lw=2)
ax.text(it["renda_pc_real_var_2010_2022_pct"], ax.get_ylim()[1] * .9, " Iturama", color=LARANJA, fontsize=8)
ax.set_title("Variação real da renda por pessoa entre os Censos 2010 e 2022, por município", loc="left", fontsize=10)
ax.set_xlabel("% (já descontada a inflação)")
salvar(fig, "passo4_renda_2010_2022.png")

# ---------- relatório ----------
def linha_viz(c, r):
    return (f"| {'**' + r['municipio'] + '**' if c == FOCO else r['municipio']} | {r['populacao_2022']:,.0f} | "
            f"{brl(r['pib_pc_2022'] / 12)} | {brl(r['renda_pc_media_2022'])} | {r['renda_familias_sobre_pib_pct']:.0f}% | "
            f"{r['renda_pc_real_var_2010_2022_pct']:+.0f}% | {r['pct_ate_1_2_sm_2022']:.1f}% | "
            f"{r[f'pct_industria_{ANO_VAB}']:.0f}% |").replace(",", ".")


tab_viz = ["| Cidade | População | PIB/hab/mês | Renda/pessoa/mês | Renda ÷ PIB | Renda real 2010→22 | Até ½ SM | Indústria no PIB |",
           "|---|---|---|---|---|---|---|---|"] + [linha_viz(c, r) for c, r in viz.sort_values("populacao_2022", ascending=False).iterrows()]

menor = t[t["populacao_2022"] >= 10000].nsmallest(10, "renda_familias_sobre_pib_pct")
tab_menor = ["| Cidade | UF | PIB/hab/mês | Renda/pessoa/mês | Renda ÷ PIB | Maior setor |", "|---|---|---|---|---|---|"]
for c, r in menor.iterrows():
    setores = {s: r[f"pct_{s}_{ANO_VAB}"] for s in ("agro", "industria", "servicos", "adm_publica")}
    maior = max(setores, key=lambda k: setores[k] if pd.notna(setores[k]) else -1)
    tab_menor.append(f"| {r['municipio']} | {r['uf']} | {brl(r['pib_pc_2022'] / 12)} | {brl(r['renda_pc_media_2022'])} | "
                     f"{r['renda_familias_sobre_pib_pct']:.0f}% | {maior.replace('_', ' ')} ({setores[maior]:.0f}%) |")

e0, e1 = it_emp.loc[ANO_EMP_INI], it_emp.loc[ANO_EMP]
resumo = {
    "brasil": {"renda_sobre_pib_pct": round(br_ratio, 1), "pct_pop_cidades_renda_subiu": round(pct_pop_renda_subiu, 1),
               "municipios_renda_subiu": n_renda_subiu, "pct_ate_1_4_sm": round(br_pobres14, 1),
               "pct_ate_1_2_sm": round(br_pobres12, 1), "pct_ate_1_4_sm_2010": round(br10_14, 1),
               "pct_ate_1_2_sm_2010": round(br10_12, 1), "renda_pc_2010": round(br_renda10), "renda_pc_2022": round(br_renda22),
               "renda_pc_real_var_pct": round(br_renda_var, 1)},
    "iturama": {k: (None if pd.isna(v_) else (round(float(v_), 2) if isinstance(v_, (int, float, np.floating)) else v_))
                for k, v_ in it.items()},
    "iturama_rank_mg": {"renda_pc": rank_mg_renda, "pib_pc": rank_mg_pib, "de": int(len(mg))},
}
(SAIDA / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")

rel = f"""# Passo 4 · Quanto cada cidade movimenta, e quanto fica no bolso do povo?

*Gerado automaticamente. PIB dos Municípios (IBGE, 2002–{ANO_PIB}), Censos 2010 e 2022, Cadastro Central de Empresas ({ANO_EMP_INI}–{ANO_EMP}). A tabela completa dos 5.570 municípios está em [`dados/passo4/municipios.csv`](../dados/passo4/municipios.csv).*

## Resposta curta

- No Brasil todo, a renda que as famílias declararam no Censo 2022 equivale a **{br_ratio:.0f}% do PIB**. O resto é lucro de empresas, impostos, depreciação e renda que sai da cidade.
- Entre os Censos de 2010 e 2022, a renda real por pessoa **subiu em {n_renda_subiu:,} de {len(t):,} municípios**, onde moram **{pct_pop_renda_subiu:.0f}%** dos brasileiros.
- Renda média por pessoa no Brasil (Censo): {brl(br_renda10)} em 2010 → {brl(br_renda22)} em 2022, ou **{br_renda_var:+.0f}% acima da inflação**.
- Moradores com até ¼ de salário mínimo por pessoa: **{br10_14:.1f}% em 2010 → {br_pobres14:.1f}% em 2022**. Até ½ salário mínimo: **{br10_12:.1f}% → {br_pobres12:.1f}%**. Cuidado: o salário mínimo também subiu acima da inflação no período, então a régua ficou mais alta.

![PIB x renda](../graficos/passo4_pib_x_renda.png)

## Iturama

- **PIB {ANO_PIB}: {brl(it[f'pib_{ANO_PIB}'] / 1e9, 2)} bilhões**, ou **{brl(it[f'pib_pc_{ANO_PIB}'] / 12)} por habitante por mês**.
- Mas a **renda das famílias por pessoa (Censo 2022) foi de {brl(it['renda_pc_media_2022'])}/mês** (mediana {brl(it['renda_pc_mediana_2022'])}). Cerca de **{it['renda_familias_sobre_pib_pct']:.0f}%** do PIB vira renda de quem mora na cidade (Brasil: {br_ratio:.0f}%).
- A indústria respondia por **{it[f'pct_industria_{ANO_VAB}']:.0f}%** do valor adicionado em {ANO_VAB}. É o efeito usina: a produção é contada onde a usina está, mas parte do valor vira lucro da empresa, impostos e compras de fora. Em Iturama o efeito existe, mas é moderado: a cidade fica um pouco abaixo da média do país, bem longe dos casos extremos lá embaixo.
- Ranking em Minas ({len(mg)} cidades): **{rank_mg_pib}º em PIB por habitante**, mas **{rank_mg_renda}º em renda das famílias por pessoa**.
- Renda real por pessoa entre 2010 e 2022: **{it['renda_pc_real_var_2010_2022_pct']:+.0f}%** (mediana: {it['mediana_real_var_2010_2022_pct']:+.0f}%). Moradores com até ½ salário mínimo por pessoa: **{it['pct_ate_1_2_sm_2010']:.1f}% em 2010 → {it['pct_ate_1_2_sm_2022']:.1f}% em 2022**.
- PIB por habitante real: chegou a {brl(it_pib['pib_pc_real'].max() / 12)}/mês em {int(it_pib['pib_pc_real'].idxmax())} e está em {brl(it_pib['pib_pc_real'].iloc[-1] / 12)} em {ANO_PIB} (corrigido pelo IPCA; preço do açúcar e do etanol mexe muito nesse número).
- Empregos formais (assalariados): **{e0['assalariados']:,.0f}** em {ANO_EMP_INI} → **{e1['assalariados']:,.0f}** em {ANO_EMP}. Salário médio real: **{(e1['salario_real'] / e0['salario_real'] - 1) * 100:+.0f}%** no período.
- Pretos e pardos: **{it['pct_pretos_pardos_2022']:.0f}%** da população. Renda por pessoa em 2022: brancos {brl(it['renda_pc_branca_2022'])}, pardos {brl(it['renda_pc_parda_2022'])}, pretos {brl(it['renda_pc_preta_2022'])}.

![Iturama e vizinhos](../graficos/passo4_iturama_vizinhos.png)

{chr(10).join(tab_viz)}

![Iturama série](../graficos/passo4_iturama_serie.png)

## Onde o PIB menos vira renda (cidades com 10 mil habitantes ou mais)

São cidades de mineração, petróleo, hidrelétrica ou grande indústria: produzem muito, mas o dinheiro não fica nas casas.

{chr(10).join(tab_menor)}

## A renda melhorou entre os Censos?

![Renda 2010-2022](../graficos/passo4_renda_2010_2022.png)

## Cuidados

- "Renda ÷ PIB" é aproximado: o Censo pergunta a renda de um mês típico (sem 13º, por exemplo) e o PIB é anual. Serve para comparar cidades entre si, não como número exato.
- O PIB por município de {ANO_PIB} já saiu, mas a divisão por setor só vai até {ANO_VAB}.
- O Cadastro Central de Empresas conta empregos de empresas sediadas na cidade; não inclui informal nem MEI sem empregado.

## Fontes

IBGE/SIDRA: PIB dos Municípios (tabela 5938), Estimativas de População (6579), Censo 2010 (3578) e 2022 (10295, 10296, 9605), Cadastro Central de Empresas (1685). IPCA: tabela 1737.
"""
import re as _re  # noqa: E402
rel = _re.sub(r"(?<=\d),(?=\d{3}\b)", "\u0000", rel)     # 6,037 -> 6.037
rel = _re.sub(r"(?<=\d)\.(?=\d%)", ",", rel)             # 16.8% -> 16,8%
rel = rel.replace("\u0000", ".")
(REL / "passo4.md").write_text(rel, encoding="utf-8")
print(json.dumps(resumo["brasil"], indent=2))
print(viz[["municipio", "pib_pc_2022", "renda_pc_media_2022", "renda_familias_sobre_pib_pct",
           "renda_pc_real_var_2010_2022_pct", "pct_ate_1_2_sm_2022", f"pct_industria_{ANO_VAB}"]].round(1).to_string())
print("rank MG", rank_mg_pib, rank_mg_renda, len(mg))
print(menor[["municipio", "uf", "renda_familias_sobre_pib_pct"]].to_string())
