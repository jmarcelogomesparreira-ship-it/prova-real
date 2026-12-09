"""Passo 3a - Baixa as tabelas de renda da PNAD Contínua anual (IBGE/SIDRA).

Para cada tabela, lê os metadados e pede tudo: todas as variáveis, todos os
anos, todas as categorias, para Brasil, grandes regiões e estados.
"""
import json
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "dados" / "brutos" / "pnad"
OUT.mkdir(parents=True, exist_ok=True)

TABELAS = {
    7533: "renda per capita por faixa (5% mais pobres ... 1% mais rico), a preços do último ano",
    7526: "limites das faixas de renda per capita (mediana = limite dos 50%)",
    7435: "Índice de Gini da renda per capita",
    7438: "limites das faixas a preços do ano (para conferir)",
    7441: "renda do trabalho por cor ou raça",
    7443: "renda do trabalho por nível de instrução",
    7444: "renda do trabalho por sexo",
    7437: "renda média por tipo de rendimento (trabalho, aposentadoria, programas...)",
    7426: "pessoas com rendimento por tipo de rendimento",
    7457: "domicílios que recebem programa social, por tipo",
    7458: "renda per capita de quem recebe e de quem não recebe programa social",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print(f"  erro ({i + 1}): {e}")
            time.sleep(5 * (i + 1))
    raise RuntimeError(url)


falhas = []
for tab, desc in TABELAS.items():
    print(tab, desc)
    try:
        meta = get(f"https://servicodados.ibge.gov.br/api/v3/agregados/{tab}/metadados")
        (OUT / f"{tab}_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        niveis = meta["nivelTerritorial"]["Administrativo"]
        terr = "".join(f"/{n.lower()}/all" for n in ("N1", "N2", "N3") if n in niveis)
        classes = "".join(f"/c{c['id']}/all" for c in meta["classificacoes"])
        url = f"https://apisidra.ibge.gov.br/values/t/{tab}{terr}/v/all/p/all{classes}"
        dados = get(url)
        (OUT / f"{tab}.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        print(f"  OK {len(dados) - 1} valores")
    except Exception as e:  # noqa: BLE001
        print("  FALHOU", e)
        falhas.append(tab)
    time.sleep(1)

print("Falhas:", falhas or "nenhuma")
