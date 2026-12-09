"""Passo 4a - Baixa dados de TODOS os municípios (IBGE/SIDRA).

O SIDRA limita o tamanho de cada consulta, então o robô pede estado por estado,
variável por variável, e quebra os anos em pedaços quando precisa.
Salva um CSV compactado por tabela em dados/brutos/municipios/.
"""
import csv
import sys
import gzip
import json
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "dados" / "brutos" / "municipios"
OUT.mkdir(parents=True, exist_ok=True)

UFS = [11, 12, 13, 14, 15, 16, 17, 21, 22, 23, 24, 25, 26, 27, 28, 29,
       31, 32, 33, 35, 41, 42, 43, 50, 51, 52, 53]
LIMITE = 45000  # valores por consulta (o SIDRA aceita até 100 mil)

TABELAS = {
    5938: "PIB dos municípios e valor adicionado por setor",
    6579: "população residente estimada",
    1685: "Cadastro Central de Empresas: empresas, pessoal ocupado, salários",
    10315: "Censo 2022: renda média e mediana por pessoa",
    10301: "Censo 2022: Gini da renda por pessoa",
    9605: "população por cor ou raça (Censos)",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    for i in range(5):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print(f"    erro ({i + 1}): {str(e)[:120]}")
            time.sleep(4 * (i + 1))
    raise RuntimeError(url)


resumo = {}
for tab, desc in TABELAS.items():
    print(f"\n{tab} - {desc}")
    try:
        meta = get(f"https://servicodados.ibge.gov.br/api/v3/agregados/{tab}/metadados")
        (OUT / f"{tab}_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        per = get(f"https://servicodados.ibge.gov.br/api/v3/agregados/{tab}/periodos")
        periodos = [p["id"] for p in per]
        variaveis = [v["id"] for v in meta["variaveis"]]
        if "--meta" in sys.argv:
            print("  periodos:", periodos)
            for v in meta["variaveis"]:
                print("  var", v["id"], v["nome"][:120])
            for c in meta["classificacoes"]:
                print("  class", c["id"], c["nome"], [(k["id"], k["nome"][:40]) for k in c["categorias"]][:30])
            continue
        cats = 1
        for c in meta["classificacoes"]:
            cats *= max(1, len(c["categorias"]))
        print(f"  {len(variaveis)} variáveis, {len(periodos)} períodos, {cats} combinações de categorias")
        if cats > 400:
            print("  muitas categorias, pulando (ajustar filtro)")
            resumo[tab] = "pulada"
            continue
        classes = "".join(f"/c{c['id']}/all" for c in meta["classificacoes"])
        passo = max(1, LIMITE // (900 * cats))  # MG tem 853 municípios
        arq = gzip.open(OUT / f"{tab}.csv.gz", "wt", encoding="utf-8", newline="")
        w = csv.writer(arq)
        cabecalho = None
        total = 0
        for uf in UFS:
            for v in variaveis:
                for i in range(0, len(periodos), passo):
                    ps = ",".join(periodos[i:i + passo])
                    url = (f"https://apisidra.ibge.gov.br/values/t/{tab}/n6/in%20n3%20{uf}"
                           f"/v/{v}/p/{ps}{classes}/f/c")
                    dados = get(url)
                    if cabecalho is None:
                        cabecalho = list(dados[0].keys())
                        w.writerow(cabecalho)
                    for r in dados[1:]:
                        w.writerow([r.get(k, "") for k in cabecalho])
                    total += len(dados) - 1
            print(f"  UF {uf} ok ({total} valores)")
        arq.close()
        resumo[tab] = total
    except Exception as e:  # noqa: BLE001
        print("  FALHOU", e)
        resumo[tab] = f"falhou: {e}"

print("\nResumo:", resumo)
