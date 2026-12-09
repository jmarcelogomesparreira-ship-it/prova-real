"""Passo 6a - Comida: insegurança alimentar, o que se compra para comer, ultraprocessados.

Baixa do IBGE/SIDRA tudo de cada tabela (todas as variáveis, anos e
categorias). Tenta Brasil + regiões + estados; se a consulta for grande
demais, fica só com Brasil.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "dados" / "brutos" / "comida"
OUT.mkdir(parents=True, exist_ok=True)

TABELAS = {
    # insegurança alimentar
    3017: "PNAD 2004/2009/2013: domicílios por situação de segurança alimentar",
    3016: "PNAD: domicílios e moradores por segurança alimentar e faixa de renda (SM)",
    2999: "PNAD: população por segurança alimentar e cor ou raça",
    6665: "ODS 2.1.2: domicílios e moradores por segurança alimentar (série)",
    9552: "PNAD Contínua: domicílios e moradores por segurança alimentar",
    9554: "PNAD Contínua: domicílios por segurança alimentar e cor ou raça do responsável",
    9558: "PNAD Contínua: domicílios por segurança alimentar e faixa de renda",
    9562: "PNAD Contínua: domicílios com menores de 18 anos e segurança alimentar",
    # o que as famílias dizem sobre a comida (POF)
    749: "POF: aquisição alimentar por avaliação da quantidade de alimento consumido",
    1810: "POF 2002-03: avaliação da quantidade de alimento consumido",
    2320: "POF 2008-09: avaliação da quantidade de alimento consumido",
    # o que se compra para comer (kg por pessoa por ano)
    2393: "POF: aquisição alimentar domiciliar per capita (produtos)",
    2397: "POF 2008-09: aquisição alimentar per capita por renda",
    8157: "POF 2017-18: aquisição alimentar per capita por renda",
    3036: "POF: participação de alimentos no total de calorias",
    # ultraprocessados (Pesquisa Nacional de Saúde)
    7710: "PNS: adultos que comeram 5+ grupos de ultraprocessados no dia anterior",
    7715: "PNS: idem, por faixa de renda",
}


def get(url, tentativas=3):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            ultimo = e
            if "400" in str(e):
                break
            time.sleep(4 * (i + 1))
    raise ultimo


escolhidas = {int(a) for a in sys.argv[1:] if a.isdigit()}
for tab, desc in TABELAS.items():
    if escolhidas and tab not in escolhidas:
        continue
    print(f"\n{tab} - {desc}", flush=True)
    try:
        meta = get(f"https://servicodados.ibge.gov.br/api/v3/agregados/{tab}/metadados")
        (OUT / f"{tab}_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print("  períodos:", meta["periodicidade"], flush=True)
        niveis = meta["nivelTerritorial"]["Administrativo"]
        classes = "".join(f"/c{c['id']}/all" for c in meta["classificacoes"])
        dados = None
        for terr in ("".join(f"/{n.lower()}/all" for n in ("N1", "N2", "N3") if n in niveis), "/n1/all"):
            try:
                dados = get(f"https://apisidra.ibge.gov.br/values/t/{tab}{terr}/v/all/p/all{classes}")
                break
            except Exception as e:  # noqa: BLE001
                print(f"  {terr}: {str(e)[:100]}", flush=True)
        if dados is None:
            raise RuntimeError("nenhuma consulta funcionou")
        (OUT / f"{tab}.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        print(f"  OK {len(dados) - 1} valores", flush=True)
    except Exception as e:  # noqa: BLE001
        print("  FALHOU", e, flush=True)
    time.sleep(1)
