"""Passo 8a - Quem trabalha, quem paga, quem recebe.

PNAD Contínua trimestral (IBGE): ocupados por posição na ocupação (carteira,
sem carteira, setor público, militar, conta própria com/sem CNPJ...),
contribuição para a previdência, força de trabalho e população.
PNAD Contínua anual: moradores em casas que recebem programa social.
"""
import json
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "dados" / "brutos" / "trabalho"
OUT.mkdir(parents=True, exist_ok=True)

TABELAS = {
    4097: "ocupados por posição na ocupação e categoria do emprego",
    5947: "ocupados por contribuição para a previdência",
    4093: "força de trabalho, ocupados, desocupados, informalidade",
    6462: "população total",
    7456: "número médio de moradores por domicílio, por recebimento de programa social",
    7457: "domicílios por recebimento de programa social",
    7426: "pessoas com rendimento, por tipo (aposentadoria, programas...)",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print(f"  erro ({i + 1}): {e}", flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError(url)


for tab, desc in TABELAS.items():
    print(tab, desc, flush=True)
    try:
        meta = get(f"https://servicodados.ibge.gov.br/api/v3/agregados/{tab}/metadados")
        (OUT / f"{tab}_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        classes = "".join(f"/c{c['id']}/all" for c in meta["classificacoes"])
        dados = get(f"https://apisidra.ibge.gov.br/values/t/{tab}/n1/all/v/all/p/all{classes}")
        (OUT / f"{tab}.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        print(f"  OK {len(dados) - 1} valores", flush=True)
    except Exception as e:  # noqa: BLE001
        print("  FALHOU", e, flush=True)
    time.sleep(1)
