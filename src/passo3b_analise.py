"""Passo 3b - A renda real do brasileiro está subindo? (PNAD Contínua anual)

Gera dados/passo3/*, graficos/passo3_*.png e relatorios/passo3.md
"""
import json
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PNAD = RAIZ / "dados" / "brutos" / "pnad"
SAIDA = RAIZ / "dados" / "passo3"
GRAF = RAIZ / "graficos"
REL = RAIZ / "relatorios"
for p in (SAIDA, GRAF, REL):
    p.mkdir(parents=True, exist_ok=True)

AZUL, LARANJA, VERDE, CINZA, VERMELHO = "#2563eb", "#ea580c", "#16a34a", "#6b7280", "#dc2626"
plt.rcParams.update({"text.parse_math": False, "figure.dpi": 130, "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25})

# Períodos por governo. A PNAD é anual e começa em 2012, então os cortes são por ano.
PERIODOS = [
    ("Dilma 1 (2012→2014)*", 2012, 2014),
    ("Dilma 2 / impeachment (2014→2016)", 2014, 2016),
    ("Temer (2016→2018)", 2016, 2018),
    ("Bolsonaro (2018→2022)", 2018, 2022),
    ("Lula 3 (2022→{fim})", 2022, None),
]


def ler(tab, var_inicio=None, var_contem=None):
    d = pd.DataFrame(json.loads((PNAD / f"{tab}.json").read_text(encoding="utf-8"))[1:])
    d = d[~d["D2N"].str.startswith("Coeficiente")]
    if var_inicio:
        d = d[d["D2N"].str.startswith(var_inicio)]
    if var_contem:
        d = d[d["D2N"].str.contains(var_contem, regex=False)]
    d = d[pd.to_numeric(d["V"], errors="coerce").notna()].copy()
    d["valor"] = d["V"].astype(float)
    d["ano"] = d["D3N"].astype(int)
    d = d.rename(columns={"D1N": "local", "D1C": "cod", "D2N": "variavel"})
    if "D4N" in d:
        d = d.rename(columns={"D4N": "categoria"})
    return d


def brl(v):
    return f"R$ {v:,.0f}".replace(",", ".")


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAF / nome)
    plt.close(fig)


# ---------- dados ----------
faixas = ler(7533)
limites = ler(7526)
limites_nom = ler(7438)
gini = ler(7435)
cor = ler(7441, var_contem="habitualmente")
instr = ler(7443, var_contem="habitualmente")
sexo = ler(7444, var_contem="habitualmente")
tipo = ler(7437, var_contem="último ano")
progr = ler(7457, var_inicio="Distribuição percentual")
progr_renda = ler(7458)

ANO_FIM = int(faixas["ano"].max())
ANO_INI = int(faixas["ano"].min())
BR = "Brasil"

media = faixas[(faixas["local"] == BR) & (faixas["categoria"] == "Total")].set_index("ano")["valor"]
mediana = limites[(limites["local"] == BR) & (limites["categoria"] == "P50")].set_index("ano")["valor"]
g = gini[gini["local"] == BR].set_index("ano")["valor"]

serie = pd.DataFrame({"renda_media_pc": media, "renda_mediana_pc": mediana, "gini": g})
serie.to_csv(SAIDA / "brasil_por_ano.csv")

# ---------- quem ganhou mais: crescimento por faixa ----------
GRUPOS = [
    ("5% mais pobres", "Até o P5"), ("5% a 10%", "Maior que o P5 até o P10"),
    ("10% a 20%", "Maior que o P10 até o P20"), ("20% a 30%", "Maior que o P20 até o P30"),
    ("30% a 40%", "Maior que o P30 até o P40"), ("40% a 50%", "Maior que o P40 até o P50"),
    ("50% a 60%", "Maior que o P50 até o P60"), ("60% a 70%", "Maior que o P60 até o P70"),
    ("70% a 80%", "Maior que o P70 até o P80"), ("80% a 90%", "Maior que o P80 até o P90"),
    ("90% a 95%", "Maior que o P90 até o P95"), ("95% a 99%", "Maior que o P95 até o P99"),
    ("1% mais rico", "Maior que o P99"),
]
fb = faixas[faixas["local"] == BR].pivot_table(index="ano", columns="categoria", values="valor")
cres = pd.DataFrame({
    "faixa": [n for n, _ in GRUPOS],
    f"renda_{ANO_INI}": [fb.loc[ANO_INI, c] for _, c in GRUPOS],
    f"renda_{ANO_FIM}": [fb.loc[ANO_FIM, c] for _, c in GRUPOS],
})
cres["var_pct"] = 100 * (cres[f"renda_{ANO_FIM}"] / cres[f"renda_{ANO_INI}"] - 1)
cres.to_csv(SAIDA / "crescimento_por_faixa.csv", index=False)

# ---------- por governo ----------
linhas = []
for nome, a, b in PERIODOS:
    b = b or ANO_FIM
    nome = nome.format(fim=ANO_FIM)
    linhas.append({
        "periodo": nome, "de": a, "ate": b,
        "media_var_pct": 100 * (media[b] / media[a] - 1),
        "mediana_var_pct": 100 * (mediana[b] / mediana[a] - 1),
        "pobres_5_var_pct": 100 * (fb.loc[b, "Até o P5"] / fb.loc[a, "Até o P5"] - 1),
        "metade_de_baixo": None,
        "rico_1_var_pct": 100 * (fb.loc[b, "Maior que o P99"] / fb.loc[a, "Maior que o P99"] - 1),
        "gini_ini": g[a], "gini_fim": g[b],
    })
gov = pd.DataFrame(linhas).drop(columns="metade_de_baixo")
gov.to_csv(SAIDA / "por_governo.csv", index=False)

# ---------- cor/raça, instrução, sexo ----------
def pivo(d, local=BR):
    return d[d["local"] == local].pivot_table(index="ano", columns="categoria", values="valor")


pc, pi, ps = pivo(cor), pivo(instr), pivo(sexo)
pc.to_csv(SAIDA / "renda_trabalho_cor.csv")
pi.to_csv(SAIDA / "renda_trabalho_instrucao.csv")
ps.to_csv(SAIDA / "renda_trabalho_sexo.csv")

# ---------- programas sociais ----------
pp = pivo(progr)
pr = pivo(progr_renda)
pt = pivo(tipo)
BF = "Recebe Bolsa Família"
ALGUM = "Recebe programa social (Bolsa Família, BPC-LOAS ou outros programas sociais)"
pp.to_csv(SAIDA / "programas_pct_domicilios.csv")

# ---------- estados ----------
uf = faixas[(faixas["categoria"] == "Total") & (faixas["cod"].astype(int) > 10)]
uf = uf.pivot_table(index="local", columns="ano", values="valor")
uf_med = limites[(limites["categoria"] == "P50") & (limites["cod"].astype(int) > 10)]
uf_med = uf_med.pivot_table(index="local", columns="ano", values="valor")
estados = pd.DataFrame({
    f"media_{ANO_FIM}": uf[ANO_FIM], f"mediana_{ANO_FIM}": uf_med[ANO_FIM],
    "media_var_pct": 100 * (uf[ANO_FIM] / uf[ANO_INI] - 1),
    "mediana_var_pct": 100 * (uf_med[ANO_FIM] / uf_med[ANO_INI] - 1),
}).sort_values(f"mediana_{ANO_FIM}", ascending=False)
estados.to_csv(SAIDA / "estados.csv")

# ---------- prova real: deflacionando nós mesmos ----------
# Tabela 7438 = mediana em reais de cada ano (nominal). Corrigindo com o IPCA
# (média anual do índice) tem que dar a tabela 7526 (reais do último ano).
prova = None
ipca_arq = RAIZ / "dados" / "brutos" / "ibge_ipca_indice.json"
if ipca_arq.exists():
    ip = pd.DataFrame(json.loads(ipca_arq.read_text())[1:])
    ip = ip[pd.to_numeric(ip["V"], errors="coerce").notna()]
    ip["ano"] = ip["D3C"].str[:4].astype(int)
    ip["v"] = ip["V"].astype(float)
    anual = ip.groupby("ano")["v"].mean()
    med_nom = limites_nom[(limites_nom["local"] == BR) & (limites_nom["categoria"] == "P50")].set_index("ano")["valor"]
    if ANO_FIM in anual.index:
        nossa = med_nom * anual[ANO_FIM] / anual.reindex(med_nom.index)
        comp = pd.DataFrame({"nominal": med_nom, "nossa_correcao": nossa, "ibge": mediana}).dropna()
        comp["dif_pct"] = 100 * (comp["nossa_correcao"] / comp["ibge"] - 1)
        comp.to_csv(SAIDA / "prova_real_deflator.csv")
        prova = {"anos": len(comp), "maior_dif_pct": round(float(comp["dif_pct"].abs().max()), 1)}

# ---------- gráficos ----------
anos = serie.index
fig, ax = plt.subplots(figsize=(9, 3.8))
ax.plot(anos, serie["renda_media_pc"], color=AZUL, lw=2.2, marker="o", ms=3, label="Média")
ax.plot(anos, serie["renda_mediana_pc"], color=LARANJA, lw=2.2, marker="o", ms=3, label="Mediana (o brasileiro do meio)")
ax.axvspan(2019.5, 2021.5, color=CINZA, alpha=.1, lw=0)
ax.text(2020.5, .02, "pandemia", transform=ax.get_xaxis_transform(), ha="center", fontsize=7, color=CINZA)
ax.set_title(f"Renda por pessoa da família, todas as fontes (reais de {ANO_FIM})", loc="left", fontsize=10)
ax.yaxis.set_major_formatter(lambda v, _: brl(v))
ax.legend(frameon=False)
salvar(fig, "passo3_renda_media_mediana.png")

fig, ax = plt.subplots(figsize=(9, 4.6))
cores = [VERDE if v >= 0 else VERMELHO for v in cres["var_pct"]]
ax.barh(cres["faixa"], cres["var_pct"], color=cores)
for i, (v, a, b) in enumerate(zip(cres["var_pct"], cres[f"renda_{ANO_INI}"], cres[f"renda_{ANO_FIM}"])):
    ax.text(v + (1 if v >= 0 else -1), i, f"{v:+.0f}%  ({brl(a)} → {brl(b)})", va="center",
            ha="left" if v >= 0 else "right", fontsize=7)
ax.invert_yaxis()
ax.set_xlim(min(0, cres["var_pct"].min() - 30), cres["var_pct"].max() + 45)
ax.set_title(f"Quem ganhou mais: variação da renda real por faixa, {ANO_INI} → {ANO_FIM}", loc="left", fontsize=10)
salvar(fig, "passo3_crescimento_faixas.png")

fig, ax = plt.subplots(figsize=(9, 3.8))
for c, cor_ in (("Branca", AZUL), ("Parda", LARANJA), ("Preta", VERMELHO)):
    ax.plot(pc.index, pc[c], color=cor_, lw=2.2, marker="o", ms=3, label=c)
ax.set_title(f"Renda do trabalho por cor ou raça (reais de {ANO_FIM})", loc="left", fontsize=10)
ax.yaxis.set_major_formatter(lambda v, _: brl(v))
ax.legend(frameon=False)
salvar(fig, "passo3_cor_raca.png")

fig, ax = plt.subplots(figsize=(9, 3.4))
ax.plot(g.index, g.values, color=AZUL, lw=2.2, marker="o", ms=3)
ax.set_title("Índice de Gini (0 = todos ganham igual, 1 = um só tem tudo)", loc="left", fontsize=10)
salvar(fig, "passo3_gini.png")

fig, ax = plt.subplots(figsize=(9, 3.4))
ax.plot(pp.index, pp[BF], color=LARANJA, lw=2.2, marker="o", ms=3, label="Bolsa Família")
ax.plot(pp.index, pp[ALGUM], color=AZUL, lw=2.2, marker="o", ms=3, label="Algum programa (BF, BPC ou outros)")
ax.set_title("% dos domicílios que recebem programa social", loc="left", fontsize=10)
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
ax.legend(frameon=False)
salvar(fig, "passo3_programas.png")

fig, ax = plt.subplots(figsize=(9, 6.5))
e = estados.sort_values(f"mediana_{ANO_FIM}")
cores = [LARANJA if i == "Minas Gerais" else AZUL for i in e.index]
ax.barh(e.index, e[f"mediana_{ANO_FIM}"], color=cores)
for i, (v, var) in enumerate(zip(e[f"mediana_{ANO_FIM}"], e["mediana_var_pct"])):
    ax.text(v + 15, i, f"{brl(v)}  ({var:+.0f}% desde {ANO_INI})", va="center", fontsize=7)
ax.set_xlim(0, e[f"mediana_{ANO_FIM}"].max() * 1.4)
ax.set_title(f"Renda mediana por pessoa, por estado ({ANO_FIM})", loc="left", fontsize=10)
salvar(fig, "passo3_estados.png")

# ---------- resumo + relatório ----------
p5i, p5f = fb.loc[ANO_INI, "Até o P5"], fb.loc[ANO_FIM, "Até o P5"]
r1i, r1f = fb.loc[ANO_INI, "Maior que o P99"], fb.loc[ANO_FIM, "Maior que o P99"]
pico_pre = serie.loc[:2019, "renda_mediana_pc"].max()
ano_pico = int(serie.loc[:2019, "renda_mediana_pc"].idxmax())
resumo = {
    "anos": [ANO_INI, ANO_FIM],
    "media_ini": media[ANO_INI], "media_fim": media[ANO_FIM],
    "mediana_ini": mediana[ANO_INI], "mediana_fim": mediana[ANO_FIM],
    "mediana_minimo": {"ano": int(mediana.idxmin()), "valor": float(mediana.min())},
    "gini_ini": g[ANO_INI], "gini_fim": g[ANO_FIM],
    "gini_menor": {"ano": int(g.idxmin()), "valor": float(g.min())},
    "bf_pct_ini": pp.loc[ANO_INI, BF], "bf_pct_fim": pp.loc[ANO_FIM, BF],
    "algum_programa_pct_fim": pp.loc[ANO_FIM, ALGUM],
    "prova_real": prova,
}
(SAIDA / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2, default=float), encoding="utf-8")

tab_gov = ["| Período | Média | Mediana | 5% mais pobres | 1% mais rico | Gini |", "|---|---|---|---|---|---|"]
for _, r in gov.iterrows():
    tab_gov.append(f"| {r['periodo']} | {r['media_var_pct']:+.1f}% | {r['mediana_var_pct']:+.1f}% | "
                   f"{r['pobres_5_var_pct']:+.1f}% | {r['rico_1_var_pct']:+.1f}% | {r['gini_ini']:.3f} → {r['gini_fim']:.3f} |")

tab_cor = ["| Cor ou raça | " + f"{ANO_INI} | {ANO_FIM} | Variação | % da renda dos brancos ({ANO_FIM}) |", "|---|---|---|---|---|"]
for c in ("Branca", "Parda", "Preta", "Total"):
    tab_cor.append(f"| {c} | {brl(pc.loc[ANO_INI, c])} | {brl(pc.loc[ANO_FIM, c])} | "
                   f"{100 * (pc.loc[ANO_FIM, c] / pc.loc[ANO_INI, c] - 1):+.1f}% | {100 * pc.loc[ANO_FIM, c] / pc.loc[ANO_FIM, 'Branca']:.0f}% |")

tab_ins = ["| Instrução | " + f"{ANO_INI} | {ANO_FIM} | Variação |", "|---|---|---|---|"]
ORDEM = ["Sem instrução", "Ensino fundamental incompleto ou equivalente", "Ensino fundamental completo ou equivalente",
         "Ensino médio incompleto ou equivalente", "Ensino médio completo ou equivalente",
         "Ensino superior incompleto ou equivalente", "Superior completo"]
for c in [o for o in ORDEM if o in pi.columns]:
    tab_ins.append(f"| {c} | {brl(pi.loc[ANO_INI, c])} | {brl(pi.loc[ANO_FIM, c])} | {100 * (pi.loc[ANO_FIM, c] / pi.loc[ANO_INI, c] - 1):+.1f}% |")

mg = estados.loc["Minas Gerais"]
pos_mg = list(estados.index).index("Minas Gerais") + 1
renda_prog = pt.loc[ANO_FIM, "Programas sociais do governo"]

rel = f"""# Passo 3 · A renda real do brasileiro está subindo?

*Gerado automaticamente com a PNAD Contínua anual do IBGE ({ANO_INI}–{ANO_FIM}). Valores em reais de {ANO_FIM}, já descontada a inflação. "Renda por pessoa" = toda a renda da casa (trabalho, aposentadoria, aluguel, benefícios) dividida pelos moradores.*

## Resposta curta

- **Média por pessoa:** {brl(media[ANO_INI])} em {ANO_INI} → **{brl(media[ANO_FIM])}** em {ANO_FIM} ({100 * (media[ANO_FIM] / media[ANO_INI] - 1):+.0f}%).
- **Mediana (o brasileiro do meio):** {brl(mediana[ANO_INI])} → **{brl(mediana[ANO_FIM])}** ({100 * (mediana[ANO_FIM] / mediana[ANO_INI] - 1):+.0f}%). Metade do país vive com menos que isso por pessoa.
- O ponto mais baixo foi **{resumo['mediana_minimo']['ano']}** ({brl(resumo['mediana_minimo']['valor'])}). Em 2022 a mediana ({brl(mediana[2022])}) ainda estava abaixo do pico de {ano_pico} ({brl(pico_pre)}); o salto veio de 2023 em diante.
- **5% mais pobres:** {brl(p5i)} → {brl(p5f)} por pessoa ({100 * (p5f / p5i - 1):+.0f}%). **1% mais rico:** {brl(r1i)} → {brl(r1f)} ({100 * (r1f / r1i - 1):+.0f}%).
- **Desigualdade (Gini):** {g[ANO_INI]:.3f} → {g[ANO_FIM]:.3f}. Menor valor da série: {resumo['gini_menor']['valor']:.3f} em {resumo['gini_menor']['ano']}.

![Renda média e mediana](../graficos/passo3_renda_media_mediana.png)

## Quem ganhou mais

![Crescimento por faixa](../graficos/passo3_crescimento_faixas.png)

## Por governo

\\* A PNAD Contínua começa em 2012, então o primeiro período pega só parte do governo Dilma 1. Os cortes são anuais (média do ano).

{chr(10).join(tab_gov)}

Cuidado ao ler: 2020 e 2021 têm a pandemia e o Auxílio Emergencial, que mexeram muito com a renda dos mais pobres. Renda de benefício conta como renda na PNAD.

## Cor ou raça (renda do trabalho)

![Cor ou raça](../graficos/passo3_cor_raca.png)

{chr(10).join(tab_cor)}

## Escolaridade (renda do trabalho)

{chr(10).join(tab_ins)}

## Programas sociais

- Domicílios com **Bolsa Família**: {pp.loc[ANO_INI, BF]:.1f}% em {ANO_INI} → **{pp.loc[ANO_FIM, BF]:.1f}%** em {ANO_FIM}.
- Com **algum programa** (Bolsa Família, BPC ou outros): **{pp.loc[ANO_FIM, ALGUM]:.1f}%** em {ANO_FIM}.
- Renda por pessoa em {ANO_FIM}: **{brl(pr.loc[ANO_FIM, BF])}** em casas com Bolsa Família contra **{brl(pr.loc[ANO_FIM, 'Não recebe Bolsa Família'])}** nas demais.
- Quem recebe programa social ganha em média **{brl(renda_prog)}/mês** dele.

![Programas](../graficos/passo3_programas.png)

## Estados

Minas Gerais: mediana de **{brl(mg[f'mediana_{ANO_FIM}'])}** por pessoa ({pos_mg}º de 27), {mg['mediana_var_pct']:+.0f}% desde {ANO_INI}.

![Estados](../graficos/passo3_estados.png)

## Prova real

"""
if prova:
    rel += (f"- O IBGE já entrega os valores corrigidos pela inflação. Refiz a conta por conta própria: peguei a mediana em reais de cada ano "
            f"(tabela 7438) e corrigi pelo IPCA. Nos {prova['anos']} anos, a maior diferença para o número do IBGE foi de **{prova['maior_dif_pct']}%**.\n")
rel += f"""- Pesquisa domiciliar subestima a renda dos mais ricos (muita gente não declara tudo), então o "1% mais rico" aqui é um piso. Dados do Imposto de Renda costumam mostrar o topo bem mais rico.

## Fontes

IBGE, PNAD Contínua anual, tabelas 7533, 7526, 7438, 7435, 7441, 7443, 7444, 7437, 7457 e 7458 (SIDRA); IPCA: IBGE, tabela 1737.
"""
(REL / "passo3.md").write_text(rel, encoding="utf-8")
print(json.dumps(resumo, ensure_ascii=False, indent=2, default=float))
print(gov.round(1).to_string())
print(cres.round(1).to_string())
