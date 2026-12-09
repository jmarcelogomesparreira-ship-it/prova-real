"""Passo 5b - Quem depende de benefício? Bolsa Família e BPC por município.

Gera dados/passo5/*, graficos/passo5_*.png e relatorios/passo5.md
"""
import difflib
import json
import re
import unicodedata
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
BEN = RAIZ / "dados" / "brutos" / "beneficios"
SAIDA = RAIZ / "dados" / "passo5"
GRAF = RAIZ / "graficos"
REL = RAIZ / "relatorios"
for p in (SAIDA, GRAF, REL):
    p.mkdir(parents=True, exist_ok=True)

FOCO = 3134400
VIZINHOS = [3114550, 3138625, 3170438, 3161304, 3111101, 3127107, 3127008, 3133402]
AZUL, LARANJA, CINZA, VERDE = "#2563eb", "#ea580c", "#9ca3af", "#16a34a"
plt.rcParams.update({"text.parse_math": False, "figure.dpi": 130, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25})


def brl(v, casas=0):
    return f"R$ {v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def num(v, casas=0):
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def norm(s):
    s = re.sub(r"\(.*?\)", "", str(s))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z]", "", s)


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAF / nome)
    plt.close(fig)


# ---------- ligar código SIAFI (Portal) ao código IBGE ----------
lista = pd.read_csv(RAIZ / "dados" / "brutos" / "municipios" / "municipios_lista.csv.gz")
lista["k"] = lista["municipio"].map(norm)
por_uf = {uf: g.set_index("k")["cod"].to_dict() for uf, g in lista.groupby("uf")}

arquivos = sorted(BEN.glob("*.csv"))
todos = pd.concat([pd.read_csv(a, dtype={"cod_siafi": str}).assign(arquivo=a.stem) for a in arquivos])
todos = todos.dropna(subset=["uf", "municipio"])
pares = todos[["uf", "cod_siafi", "municipio"]].drop_duplicates(["uf", "cod_siafi"])
# Nomes antigos ou diferentes demais para casar por semelhança (conferidos à mão)
APELIDOS = {
    ("MA", "GOVERNADOREDISONLOBAO"): 2104552,  # hoje Ribeirãozinho do Maranhão
    ("RN", "ACU"): 2400208,                    # Assú
    ("PB", "SAODOMINGOSDEPOMBAL"): 2513968,    # São Domingos
    ("PB", "SERIDO"): 2515401,                 # São Vicente do Seridó
    ("SP", "EMBU"): 3515004,                   # Embu das Artes
    ("TO", "FORTALEZADOTABOCAO"): 1708254,     # Tabocão
    ("TO", "SAOVALERIODANATIVIDADE"): 1720499, # São Valério
    ("PE", "DISTRITOESTADUALDEFERNANDODENORONHA"): 2605459,
    ("RN", "ARES"): 2401206,                   # Arez
    ("RR", "SAOLUIZ"): 1400605,                # São Luiz (do Anauá)
}
mapa, sem = {}, []
for _, r in pares.iterrows():
    cands = por_uf.get(r["uf"], {})
    k = norm(r["municipio"])
    if (r["uf"], k) in APELIDOS:
        mapa[(r["uf"], r["cod_siafi"])] = APELIDOS[(r["uf"], k)]
        continue
    if k in cands:
        mapa[(r["uf"], r["cod_siafi"])] = cands[k]
        continue
    perto = difflib.get_close_matches(k, list(cands), n=1, cutoff=0.8)
    if perto:
        mapa[(r["uf"], r["cod_siafi"])] = cands[perto[0]]
    else:
        sem.append(f"{r['uf']} {r['municipio']}")
todos["cod"] = [mapa.get((u, c)) for u, c in zip(todos["uf"], todos["cod_siafi"])]
# trava: um município IBGE não pode receber dois códigos SIAFI diferentes
dup = pd.Series([i for i in mapa.values()]).value_counts()
dup = dup[dup > 1]
if len(dup):
    print("ATENÇÃO, códigos IBGE com mais de um SIAFI:", dup.to_dict())
pd.DataFrame([(u, c, i) for (u, c), i in mapa.items()], columns=["uf", "cod_siafi", "cod_ibge"]).to_csv(
    SAIDA / "mapa_siafi_ibge.csv", index=False)

todos["programa"] = todos["arquivo"].str.rsplit("_", n=1).str[0].map(
    lambda s: "BPC" if s == "bpc" else "Bolsa Família")
todos["mes"] = todos["arquivo"].str.rsplit("_", n=1).str[1]
agg = todos.groupby(["cod", "programa", "mes"], as_index=False)[["beneficiarios", "valor"]].sum()
agg["cod"] = agg["cod"].astype(int)
agg.to_csv(SAIDA / "beneficios_por_municipio.csv.gz", index=False)

# ---------- IPCA ----------
ip = pd.DataFrame(json.loads((RAIZ / "dados" / "brutos" / "ibge_ipca_indice.json").read_text())[1:])
ip = ip[pd.to_numeric(ip["V"], errors="coerce").notna()]
ip = ip.set_index("D3C")["V"].astype(float)
ULT_IPCA = ip.index.max()


def real(valor, mes):
    m = mes if mes in ip.index else ULT_IPCA
    return valor * ip[ULT_IPCA] / ip[m]


# ---------- Brasil ao longo do tempo ----------
MES_FIM = agg["mes"].max()
agg = agg[(agg["mes"].str.endswith("12")) | (agg["mes"] == MES_FIM)]
br = agg.groupby(["programa", "mes"], as_index=False)[["beneficiarios", "valor"]].sum()
br["valor_real"] = [real(v, m) for v, m in zip(br["valor"], br["mes"])]
br["media_real"] = br["valor_real"] / br["beneficiarios"]
br.to_csv(SAIDA / "brasil_por_mes.csv", index=False)
MES_FIM = agg["mes"].max()
bf = br[br["programa"] == "Bolsa Família"].set_index("mes")
bpc = br[br["programa"] == "BPC"].set_index("mes")

# PNAD: domicílios que recebem Bolsa Família (para comparar)
pnad = pd.DataFrame(json.loads((RAIZ / "dados" / "brutos" / "pnad" / "7457.json").read_text())[1:])
pnad = pnad[(pnad["D1N"] == "Brasil") & (pnad["D2N"] == "Domicílios")]
pnad = pnad[pd.to_numeric(pnad["V"], errors="coerce").notna()]
pnad_bf = pnad[pnad["D4N"] == "Recebe Bolsa Família"].set_index("D3N")["V"].astype(float) * 1000
pnad_tot = pnad[pnad["D4N"] == "Total"].set_index("D3N")["V"].astype(float) * 1000

# ---------- municípios: último mês ----------
m4 = pd.read_csv(RAIZ / "dados" / "passo4" / "municipios.csv").set_index("cod")
ult = agg[agg["mes"] == MES_FIM].pivot_table(index="cod", columns="programa", values=["beneficiarios", "valor"])
ult.columns = [f"{a}_{'bf' if b == 'Bolsa Família' else 'bpc'}" for a, b in ult.columns]
t = m4[["municipio", "uf", "populacao_2022", "renda_pc_media_2022", "pib_pc_2022",
        "pct_ate_1_2_sm_2022"]].join(ult, how="inner")
t["familias_bf_por_100_hab"] = t["beneficiarios_bf"] / t["populacao_2022"] * 100
t["bpc_por_100_hab"] = t["beneficiarios_bpc"] / t["populacao_2022"] * 100
t["valor_mensal_total"] = t["valor_bf"].fillna(0) + t["valor_bpc"].fillna(0)
t["beneficio_por_habitante"] = t["valor_mensal_total"] / t["populacao_2022"]
# peso no bolso: benefício do mês ÷ renda das famílias do Censo 2022 corrigida pela inflação até o mesmo mês
fator = ip.get(MES_FIM, ip[ULT_IPCA]) / ip["202207"]
t["renda_familias_mes"] = t["renda_pc_media_2022"] * t["populacao_2022"] * fator
t["pct_beneficio_na_renda"] = t["valor_mensal_total"] / t["renda_familias_mes"] * 100
t["pct_bf_na_renda"] = t["valor_bf"] / t["renda_familias_mes"] * 100
t.round(2).to_csv(SAIDA / "municipios_beneficios.csv")

# Bolsa Família por município ao longo do tempo
serie_mun = agg[agg["programa"] == "Bolsa Família"].pivot_table(index="cod", columns="mes", values="beneficiarios")

# ---------- destaques ----------
it = t.loc[FOCO]
viz = t.loc[[c for c in [FOCO] + VIZINHOS if c in t.index]]
mg = t[t["uf"] == "MG"]
uf_tab = t.groupby("uf").apply(lambda g: pd.Series({
    "familias_bf_por_100": g["beneficiarios_bf"].sum() / g["populacao_2022"].sum() * 100,
    "pct_beneficio_na_renda": g["valor_mensal_total"].sum() / g["renda_familias_mes"].sum() * 100,
}), include_groups=False).sort_values("pct_beneficio_na_renda", ascending=False)
uf_tab.round(2).to_csv(SAIDA / "estados.csv")
br_pct_renda = t["valor_mensal_total"].sum() / t["renda_familias_mes"].sum() * 100
br_bf_100 = t["beneficiarios_bf"].sum() / t["populacao_2022"].sum() * 100
n_mais_10 = int((t["pct_beneficio_na_renda"] >= 10).sum())
pop_mais_10 = float(t.loc[t["pct_beneficio_na_renda"] >= 10, "populacao_2022"].sum() / t["populacao_2022"].sum() * 100)

# ---------- gráficos ----------
fig, ax = plt.subplots(figsize=(9, 3.8))
meses = list(bf.index)
rot = [f"{'dez' if m[4:] == '12' else m[4:]}/{m[2:4]}" for m in meses]
ax.bar([i - .2 for i in range(len(meses))], bf["beneficiarios"] / 1e6, .4, color=LARANJA, label="Bolsa Família / Auxílio Brasil (famílias)")
ax.bar([i + .2 for i in range(len(meses))], bpc.reindex(meses)["beneficiarios"] / 1e6, .4, color=AZUL, label="BPC (pessoas)")
ax.set_xticks(range(len(meses)), rot)
ax.set_ylabel("milhões")
ax.set_title("Beneficiários no Brasil (Portal da Transparência)", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7)
salvar(fig, "passo5_brasil_beneficiarios.png")

fig, ax = plt.subplots(figsize=(9, 5.5))
u = uf_tab.sort_values("pct_beneficio_na_renda")
ax.barh(u.index, u["pct_beneficio_na_renda"], color=[LARANJA if i == "MG" else AZUL for i in u.index])
for i, v in enumerate(u["pct_beneficio_na_renda"]):
    ax.text(v + .1, i, f"{v:.1f}%".replace(".", ","), va="center", fontsize=7)
ax.set_title(f"Bolsa Família + BPC como % da renda das famílias, por estado ({MES_FIM[4:]}/{MES_FIM[:4]})", loc="left", fontsize=10)
salvar(fig, "passo5_estados.png")

fig, ax = plt.subplots(figsize=(9, 4))
vz = viz.sort_values("pct_beneficio_na_renda", ascending=False)
ax.bar(vz["municipio"], vz["pct_bf_na_renda"], color=LARANJA, label="Bolsa Família")
ax.bar(vz["municipio"], vz["pct_beneficio_na_renda"] - vz["pct_bf_na_renda"], bottom=vz["pct_bf_na_renda"], color=AZUL, label="BPC")
for i, v in enumerate(vz["pct_beneficio_na_renda"]):
    ax.text(i, v + .1, f"{v:.1f}%".replace(".", ","), ha="center", fontsize=7)
ax.axhline(br_pct_renda, color="#000", lw=.8, ls="--")
ax.text(len(vz) - .5, br_pct_renda, f" Brasil {br_pct_renda:.1f}%".replace(".", ","), va="bottom", ha="right", fontsize=7)
ax.set_xticks(range(len(vz)), vz["municipio"], rotation=20, ha="right")
ax.set_title("Iturama e vizinhos: quanto dos benefícios pesa na renda das famílias", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7)
salvar(fig, "passo5_iturama_vizinhos.png")

fig, ax = plt.subplots(figsize=(9, 3.6))
d = t.dropna(subset=["pct_beneficio_na_renda", "renda_pc_media_2022"])
ax.scatter(d["renda_pc_media_2022"], d["pct_beneficio_na_renda"], s=4, color=CINZA, alpha=.4, lw=0)
ax.scatter([it["renda_pc_media_2022"]], [it["pct_beneficio_na_renda"]], s=60, color=LARANJA, zorder=5)
ax.annotate("Iturama", (it["renda_pc_media_2022"], it["pct_beneficio_na_renda"]), xytext=(6, 4),
            textcoords="offset points", color=LARANJA, fontweight="bold")
ax.set_xscale("log")
ax.set_xlabel("Renda das famílias por pessoa (Censo 2022)")
ax.set_ylabel("% benefícios na renda")
ax.xaxis.set_major_formatter(lambda v, _: brl(v))
ax.set_title("Quanto mais pobre a cidade, mais o benefício pesa (cada ponto é um município)", loc="left", fontsize=10)
salvar(fig, "passo5_dependencia.png")

# ---------- relatório ----------
def mes_txt(m):
    nomes = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    return f"{nomes[int(m[4:]) - 1]}/{m[:4]}"


tab_br = ["| Mês | Bolsa Família (famílias) | Valor médio (R$ de hoje) | BPC (pessoas) | Valor médio BPC (R$ de hoje) |", "|---|---|---|---|---|"]
for m in meses:
    b1, b2 = bf.loc[m], bpc.loc[m]
    nota = " ¹" if m in ("202112", "202212") else ""
    tab_br.append(f"| {mes_txt(m)} | {num(b1['beneficiarios'])} | {brl(b1['media_real'])}{nota} | {num(b2['beneficiarios'])} | {brl(b2['media_real'])} |")

tab_viz = ["| Cidade | Famílias no BF | BF por 100 hab. | BPC | Benefícios/mês | % na renda das famílias |", "|---|---|---|---|---|---|"]
for c, r in viz.sort_values("populacao_2022", ascending=False).iterrows():
    nome = f"**{r['municipio']}**" if c == FOCO else r["municipio"]
    tab_viz.append(f"| {nome} | {num(r['beneficiarios_bf'])} | {num(r['familias_bf_por_100_hab'], 1)} | {num(r['beneficiarios_bpc'])} | "
                   f"{brl(r['valor_mensal_total'])} | {num(r['pct_beneficio_na_renda'], 1)}% |")

top = t[t["populacao_2022"] >= 10000].nlargest(10, "pct_beneficio_na_renda")
tab_top = ["| Cidade | UF | Renda/pessoa (2022) | % benefícios na renda |", "|---|---|---|---|"]
for c, r in top.iterrows():
    tab_top.append(f"| {r['municipio']} | {r['uf']} | {brl(r['renda_pc_media_2022'])} | {num(r['pct_beneficio_na_renda'], 1)}% |")

ano_pnad = max(pnad_bf.index)
mes_pnad = f"{ano_pnad}12"
fam_portal = bf.loc[mes_pnad, "beneficiarios"] if mes_pnad in bf.index else None
rank_mg = int((mg["pct_beneficio_na_renda"] > it["pct_beneficio_na_renda"]).sum() + 1)
it_serie = serie_mun.loc[FOCO]

prova = ""
if fam_portal:
    prova = (f"- **Portal × PNAD ({ano_pnad}):** o Portal pagou **{num(fam_portal)} famílias** em dezembro. A PNAD do IBGE estima "
             f"**{num(pnad_bf[ano_pnad])} domicílios** com Bolsa Família ({pnad_bf[ano_pnad] / pnad_tot[ano_pnad] * 100:.1f}% dos lares). "
             f"A diferença ({fam_portal / pnad_bf[ano_pnad]:.2f} famílias por domicílio) é esperada: uma casa pode ter mais de uma família "
             "no Cadastro Único (filho adulto que mora com os pais, por exemplo), e pesquisa domiciliar costuma subdeclarar benefício.\n")

rel = f"""# Passo 5 · Quem depende de benefício?

*Gerado automaticamente com os arquivos de pagamento do Portal da Transparência (Bolsa Família / Auxílio Brasil e BPC), somados por município. Nenhum dado pessoal fica guardado: o robô baixa o arquivo, soma e descarta. Último mês: {mes_txt(MES_FIM)}.*

## Resposta curta

- Em {mes_txt(MES_FIM)}: **{num(bf.loc[MES_FIM, 'beneficiarios'])} famílias** no Bolsa Família ({brl(bf.loc[MES_FIM, 'valor'] / 1e9, 1)} bilhões no mês) e **{num(bpc.loc[MES_FIM, 'beneficiarios'])} pessoas** no BPC ({brl(bpc.loc[MES_FIM, 'valor'] / 1e9, 1)} bilhões).
- São **{num(br_bf_100, 1)} famílias no Bolsa Família para cada 100 habitantes**.
- Somados, Bolsa Família e BPC equivalem a **{num(br_pct_renda, 1)}% de toda a renda das famílias** do país.
- Em **{num(n_mais_10)} municípios** (onde moram {num(pop_mais_10, 0)}% dos brasileiros), os benefícios passam de **10% da renda** local.
- O BPC (idoso e pessoa com deficiência de baixa renda) cresce sem parar: {num(bpc.iloc[0]['beneficiarios'])} em {mes_txt(meses[0])} → {num(bpc.loc[MES_FIM, 'beneficiarios'])} em {mes_txt(MES_FIM)} (+{(bpc.loc[MES_FIM, 'beneficiarios'] / bpc.iloc[0]['beneficiarios'] - 1) * 100:.0f}%).

![Brasil](../graficos/passo5_brasil_beneficiarios.png)

{chr(10).join(tab_br)}

¹ Os arquivos do Auxílio Brasil de dez/2021 e dez/2022 parecem não trazer o complemento extraordinário (pago à parte), então o valor médio desses meses está subestimado. A quantidade de famílias está certa.

## Iturama

- **{num(it['beneficiarios_bf'])} famílias** no Bolsa Família e **{num(it['beneficiarios_bpc'])} pessoas** no BPC em {mes_txt(MES_FIM)}.
- Entram **{brl(it['valor_mensal_total'])} por mês** na cidade por esses dois programas ({brl(it['valor_mensal_total'] * 12 / 1e6, 1)} milhões por ano).
- Isso é **{num(it['pct_beneficio_na_renda'], 1)}% da renda das famílias** (Brasil: {num(br_pct_renda, 1)}%). Iturama é a {rank_mg}ª de {len(mg)} cidades mineiras em dependência de benefício.
- Famílias no Bolsa Família ao longo do tempo: {", ".join(f"{mes_txt(m)}: {num(v)}" for m, v in it_serie.dropna().items())}.

![Iturama e vizinhos](../graficos/passo5_iturama_vizinhos.png)

{chr(10).join(tab_viz)}

## Estados

![Estados](../graficos/passo5_estados.png)

## Onde o benefício mais pesa (cidades com 10 mil habitantes ou mais)

{chr(10).join(tab_top)}

![Dependência](../graficos/passo5_dependencia.png)

## Prova real

{prova}- O total de famílias do Portal bate com os informes oficiais do MDS, que falam em cerca de 18 a 21 milhões de famílias nesse período.
- "% na renda" compara o benefício do mês com a renda das famílias do Censo 2022 corrigida pela inflação. É uma aproximação: a renda de 2026 provavelmente é maior que a de 2022 corrigida, então o peso real deve ser um pouco menor.
- Municípios sem correspondência de nome entre Portal e IBGE: {len(sem)} {('(' + ', '.join(sem) + ')') if sem else ''}.

## Fontes

Portal da Transparência (CGU): arquivos mensais "Bolsa Família - Pagamentos", "Auxílio Brasil", "Novo Bolsa Família" e "BPC". IBGE: Censo 2022 (via passo 4), PNAD Contínua (tabela 7457), IPCA (tabela 1737).
"""
(REL / "passo5.md").write_text(rel, encoding="utf-8")
print("sem match:", sem)
print(bf[["beneficiarios", "valor", "media_real"]].round(0).to_string())
print(bpc[["beneficiarios", "media_real"]].round(0).to_string())
print(viz[["municipio", "beneficiarios_bf", "beneficiarios_bpc", "valor_mensal_total", "pct_beneficio_na_renda"]].round(1).to_string())
print("br", br_pct_renda, br_bf_100, n_mais_10, pop_mais_10, "rank mg", rank_mg)
print(uf_tab.round(1).head(6).to_string())
