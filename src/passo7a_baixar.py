"""Passo 7a - Linhas de pobreza: dados do Banco Mundial.

- Fator de conversão PPP do Brasil (consumo privado, reais por dólar internacional)
- Pobreza oficial do Brasil calculada pelo próprio Banco Mundial (Poverty and
  Inequality Platform, PIP) nas linhas de US$ 3,00, 4,20 e 8,30 por dia (PPP 2021),
  para conferir a nossa conta.
"""
import json
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "dados" / "brutos" / "pobreza"
OUT.mkdir(parents=True, exist_ok=True)

URLS = {
    "ppp_consumo_privado.json": "https://api.worldbank.org/v2/country/BRA/indicator/PA.NUS.PRVT.PP?format=json&per_page=100",
    "ppp_pib.json": "https://api.worldbank.org/v2/country/BRA/indicator/PA.NUS.PPP?format=json&per_page=100",
}
for linha in ("3", "4.2", "8.3"):
    URLS[f"pip_bra_{linha}.json"] = (f"https://api.worldbank.org/pip/v1/pip?country=BRA&year=all&povline={linha}"
                                     "&fill_gaps=false&ppp_version=2021&format=json")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            print(f"  erro ({i + 1}): {e}", flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError(url)


for arq, url in URLS.items():
    try:
        corpo = get(url)
        (OUT / arq).write_bytes(corpo)
        d = json.loads(corpo)
        print("OK", arq, len(corpo), "bytes", str(d)[:300], flush=True)
    except Exception as e:  # noqa: BLE001
        print("FALHOU", arq, e, flush=True)
