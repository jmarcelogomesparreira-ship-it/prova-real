"""Passo 3 - baixa o catálogo de tabelas do IBGE (todas as pesquisas)
e os metadados das tabelas da PNAD Contínua, para escolher o que usar."""
import json
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "dados" / "brutos" / "catalogo"
OUT.mkdir(parents=True, exist_ok=True)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


cat = get("https://servicodados.ibge.gov.br/api/v3/agregados")
(OUT / "agregados.json").write_text(json.dumps(cat, ensure_ascii=False), encoding="utf-8")

linhas = []
for pesq in cat:
    if "PNAD" in pesq["nome"].upper() or "ORÇAMENTOS" in pesq["nome"].upper():
        for ag in pesq["agregados"]:
            linhas.append(f"{pesq['id']}\t{pesq['nome']}\t{ag['id']}\t{ag['nome']}")
(OUT / "pnad_tabelas.tsv").write_text("\n".join(linhas), encoding="utf-8")
print(len(linhas), "tabelas da PNAD/POF")
