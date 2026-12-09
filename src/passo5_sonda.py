"""Passo 5 - Sonda das fontes de benefícios sociais por município."""
import json
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "dados" / "brutos" / "beneficios"
OUT.mkdir(parents=True, exist_ok=True)

TESTES = {
    "misocial_campos": "https://aplicacoes.mds.gov.br/sagi/servicos/misocial?q=*:*&rows=1&wt=json&sort=anomes_s%20desc",
    "misocial_iturama": "https://aplicacoes.mds.gov.br/sagi/servicos/misocial?q=codigo_ibge:313440&rows=3&wt=json&sort=anomes_s%20desc",
    "misocial_iturama7": "https://aplicacoes.mds.gov.br/sagi/servicos/misocial?q=codigo_ibge:3134400&rows=3&wt=json&sort=anomes_s%20desc",
    "dadosgov_busca": "https://dados.gov.br/dados/api/publico/conjuntos-dados?nomeConjuntoDados=bolsa%20familia&pagina=1",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.status, r.read()


for nome, url in TESTES.items():
    print("\n==", nome, url, flush=True)
    try:
        status, corpo = get(url)
        (OUT / f"sonda_{nome}.txt").write_bytes(corpo[:200000])
        print("status", status, "bytes", len(corpo), flush=True)
        try:
            d = json.loads(corpo)
            docs = d.get("response", {}).get("docs") if isinstance(d, dict) else None
            if docs:
                for doc in docs[:3]:
                    print(json.dumps(doc, ensure_ascii=False)[:6000], flush=True)
            else:
                print(corpo[:1500].decode("utf-8", "replace"), flush=True)
        except ValueError:
            print(corpo[:1500].decode("utf-8", "replace"), flush=True)
    except Exception as e:  # noqa: BLE001
        print("FALHOU", e, flush=True)
