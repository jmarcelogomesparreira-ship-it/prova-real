"""Passo 8b - Quem trabalha, quem paga, quem recebe.

Divide a população em grupos (formal no setor privado, setor público,
informal, desempregado, fora da força de trabalho, crianças) e compara com
quem recebe dinheiro do governo (Bolsa Família, BPC, aposentadoria e pensão).

Formal no setor privado = ocupados - informais - setor público.
(Informal, pelo IBGE: empregado sem carteira, doméstico sem carteira,
empregador e conta própria sem CNPJ e trabalhador familiar auxiliar.)
"""
import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
TRAB = RAIZ / "dados" / "brutos" / "trabalho"
SAIDA = RAIZ / "dados" / "passo8"
REL = RAIZ / "relatorios"
SAIDA.mkdir(parents=True, exist_ok=True)


def ler(tab):
    d = pd.DataFrame(json.loads((TRAB / f"{tab}.json").read_text(encoding="utf-8"))[1:])
    d = d[pd.to_numeric(d["V"], errors="coerce").notna()].copy()
    d["v"] = d["V"].astype(float)
    return d


def mil(v):
    return f"{v / 1000:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ---------- trimestral ----------
pos = ler(4097)
pos = pos[pos["D2N"].str.startswith("Pessoas")].pivot_table(index="D3C", columns="D4N", values="v")
ft = ler(4093)
ft = ft[ft["D4N"] == "Total"].pivot_table(index="D3C", columns="D2N", values="v")
pop = ler(6462)
pop = pop[pop["D2N"] == "População"].set_index("D3C")["v"]
contrib = ler(5947)
contrib = contrib[contrib["D2N"].str.startswith("Pessoas")].pivot_table(index="D3C", columns="D4N", values="v")

OC = "Pessoas de 14 anos ou mais de idade ocupadas na semana de referência"
INF = "Pessoas de 14 anos ou mais de idade ocupadas, em situação de informalidade, na semana de referência"
DES = "Pessoas de 14 anos ou mais de idade, desocupadas na semana de referência"
FORA = "Pessoas de 14 anos ou mais de idade, fora da força de trabalho, na semana de referência"
P14 = "Pessoas de 14 anos ou mais de idade"

t = pd.DataFrame(index=pos.index)
t["populacao"] = pop
t["pessoas_14"] = ft[P14]
t["criancas_0_13"] = t["populacao"] - t["pessoas_14"]
t["ocupados"] = ft[OC]
t["informais"] = ft.get(INF)
t["desocupados"] = ft[DES]
t["fora_da_forca"] = ft[FORA]
t["setor_publico"] = pos["Empregado no setor público"]
t["servidores_estatutarios_militares"] = pos["Empregado no setor público - militar e funcionário público estatutário"]
t["privado_clt"] = pos["Empregado no setor privado, exclusive trabalhador doméstico - com carteira de trabalho assinada"]
t["domestico_clt"] = pos["Trabalhador doméstico - com carteira de trabalho assinada"]
t["formal_privado"] = t["ocupados"] - t["informais"] - t["setor_publico"]
t["cnpj_empregador_conta_propria"] = t["formal_privado"] - t["privado_clt"] - t["domestico_clt"]
t["contribuintes_previdencia"] = contrib.get("Contribuintes")
t = t.reset_index().rename(columns={"D3C": "trimestre"})
t["ano"] = t["trimestre"].str[:4].astype(int)
t.to_csv(SAIDA / "trabalho_trimestral.csv", index=False)
ult = t.dropna(subset=["informais"]).iloc[-1]
TRI = ult["trimestre"]
tri_txt = f"{int(TRI[-1])}º trimestre de {TRI[:4]}"

# ---------- anual: benefícios ----------
dom = ler(7457)
dom = dom[dom["D2N"] == "Domicílios"].pivot_table(index="D3N", columns="D4N", values="v")
mor = ler(7456)
mor = mor[mor["D2N"] == "Número médio de moradores"].pivot_table(index="D3N", columns="D4N", values="v")
ren = ler(7426)
ren = ren[ren["D2N"] == "População residente com rendimento"].pivot_table(index="D3N", columns="D4N", values="v")
BF = "Recebe Bolsa Família"
anual = pd.DataFrame({
    "domicilios_bf": dom[BF],
    "moradores_por_domicilio_bf": mor[BF],
    "pessoas_em_lares_bf": dom[BF] * mor[BF],
    "recebem_programa_social": ren["Programas sociais do governo"],
    "aposentadoria_pensao": ren["Aposentadoria e pensão"],
})
anual.index = anual.index.astype(int)
media_ano = t.groupby("ano")[["formal_privado", "setor_publico", "informais", "ocupados", "populacao"]].mean()
anual = anual.join(media_ano)
anual.to_csv(SAIDA / "beneficios_x_trabalho_anual.csv")
A = int(anual.dropna(subset=["pessoas_em_lares_bf"]).index.max())

# Portal da Transparência (passo 5): famílias no Bolsa Família e pessoas no BPC no último mês
p5 = pd.read_csv(RAIZ / "dados" / "passo5" / "brasil_por_mes.csv", dtype={"mes": str})
mes5 = p5["mes"].max()
fam_bf = float(p5[(p5["programa"] == "Bolsa Família") & (p5["mes"] == mes5)]["beneficiarios"].iloc[0]) / 1000
pes_bpc = float(p5[(p5["programa"] == "BPC") & (p5["mes"] == mes5)]["beneficiarios"].iloc[0]) / 1000

r = anual.loc[A]
resumo = {
    "trimestre": TRI, "trimestre_txt": tri_txt, "ano_pnad": A, "mes_portal": mes5,
    "grupos": {  # em mil pessoas, somam a população
        "formal_privado": ult["formal_privado"], "setor_publico": ult["setor_publico"], "informais": ult["informais"],
        "desocupados": ult["desocupados"], "fora_da_forca": ult["fora_da_forca"], "criancas_0_13": ult["criancas_0_13"],
    },
    "populacao": ult["populacao"], "ocupados": ult["ocupados"],
    "detalhe_formal": {"privado_clt": ult["privado_clt"], "domestico_clt": ult["domestico_clt"], "cnpj": ult["cnpj_empregador_conta_propria"]},
    "servidores_estatutarios_militares": ult["servidores_estatutarios_militares"],
    "contribuintes_previdencia": ult["contribuintes_previdencia"],
    "recebem": {"familias_bf_portal": fam_bf, "pessoas_bpc_portal": pes_bpc, "pessoas_em_lares_bf": r["pessoas_em_lares_bf"],
                "recebem_programa_social": r["recebem_programa_social"], "aposentadoria_pensao": r["aposentadoria_pensao"]},
    "razoes": {
        "familias_bf_por_100_formais": fam_bf / ult["formal_privado"] * 100,
        "pessoas_lares_bf_por_100_formais": r["pessoas_em_lares_bf"] / r["formal_privado"] * 100,
        "nao_trabalham_por_formal": (ult["populacao"] - ult["ocupados"]) / ult["formal_privado"],
        "pop_por_formal_privado": ult["populacao"] / ult["formal_privado"],
    },
}
(SAIDA / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1, default=float), encoding="utf-8")

g = resumo["grupos"]
rz = resumo["razoes"]
rel = f"""# Passo 8 · Quem trabalha, quem paga, quem recebe?

*Gerado automaticamente. PNAD Contínua trimestral ({tri_txt}) e anual ({A}) do IBGE; Portal da Transparência ({mes5[4:]}/{mes5[:4]}). Números em milhões de pessoas.*

## O Brasil dividido em grupos ({tri_txt})

| Grupo | Milhões |
|---|---|
| 👷 Trabalha formal no setor privado (carteira assinada ou CNPJ) | {mil(g['formal_privado'])} |
| 🏛️ Setor público (servidores, militares, contratados) | {mil(g['setor_publico'])} |
| 🛠️ Trabalha informal (sem carteira, sem CNPJ) | {mil(g['informais'])} |
| 🔎 Desempregado (procurando trabalho) | {mil(g['desocupados'])} |
| 🏠 Fora da força de trabalho, 14 anos ou mais (aposentados, estudantes, quem cuida da casa, desalentados…) | {mil(g['fora_da_forca'])} |
| 🧒 Crianças até 13 anos | {mil(g['criancas_0_13'])} |
| **Total** | **{mil(resumo['populacao'])}** |

## Quem recebe dinheiro do governo

| Quem | Milhões |
|---|---|
| 🧡 Famílias no Bolsa Família (Portal, {mes5[4:]}/{mes5[:4]}) | {mil(fam_bf)} |
| 👨‍👩‍👧 Pessoas morando em casas com Bolsa Família (PNAD {A}) | {mil(r['pessoas_em_lares_bf'])} |
| 💙 Pessoas no BPC (Portal) | {mil(pes_bpc)} |
| 👴 Aposentados e pensionistas (INSS e servidores, PNAD {A}) | {mil(r['aposentadoria_pensao'])} |

## As contas

- Para cada **100 trabalhadores formais do setor privado**, há **{rz['familias_bf_por_100_formais']:.0f} famílias** no Bolsa Família e **{rz['pessoas_lares_bf_por_100_formais']:.0f} pessoas** morando em casas que recebem.
- Para cada trabalhador formal do setor privado, há **{rz['nao_trabalham_por_formal']:.1f} pessoas que não trabalham** (crianças, aposentados, estudantes, desempregados, quem cuida da casa…).
- Contribuem para a previdência: **{mil(resumo['contribuintes_previdencia'])} milhões** de ocupados (inclui servidores e autônomos que pagam INSS por conta própria).

## Cuidados

- **Receber Bolsa Família não quer dizer não trabalhar.** Muitas famílias têm alguém trabalhando informalmente. Pela regra de proteção, quem consegue emprego formal e passa da linha de entrada continua recebendo metade do benefício por até 2 anos. A PNAD publicada não cruza "recebe Bolsa Família" com "tem carteira", então não dá para separar esses grupos com precisão.
- **Todo mundo paga imposto no consumo** (ICMS, PIS/Cofins e outros vêm embutidos no preço do arroz, da luz, do gás), inclusive informais e beneficiários. O que o trabalhador formal paga a mais é o INSS e o Imposto de Renda descontados na folha.
- **Servidores** recebem salário pago com impostos e também pagam IR e previdência sobre ele. Neste painel, eles ficam num grupo separado.
- Aposentados do INSS contribuíram por anos para ter o benefício: aposentadoria não é programa social.

## Fontes

IBGE, PNAD Contínua trimestral (tabelas 4097, 4093, 5947, 6462) e anual (7456, 7457, 7426); Portal da Transparência (passo 5).
"""
(REL / "passo8.md").write_text(rel, encoding="utf-8")
print(json.dumps(resumo, ensure_ascii=False, indent=1, default=float))
print(anual.round(0).to_string())
