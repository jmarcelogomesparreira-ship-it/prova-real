"""Passo 2a - Baixa os dados brutos do passo 2.

- Banco Central: salário mínimo, IPCA e INPC mensais
- IBGE/SIDRA: IPCA número-índice e IPCA de alimentação
- DIEESE: salário mínimo nominal x necessário (todas as competências)
- Cesta básica do DIEESE por capital (espelho do portaldefinancas.com,
  que republica as tabelas do DIEESE mês a mês desde 1994)
"""
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
CESTAS = BRUTOS / "cestas"
CESTAS.mkdir(parents=True, exist_ok=True)

SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados?formato=json"
SIDRA = "https://apisidra.ibge.gov.br/values"

GERAIS = {
    "bcb_salario_minimo.json": SGS.format(1619),
    "bcb_ipca_mensal.json": SGS.format(433),
    "bcb_inpc_mensal.json": SGS.format(188),
    "ibge_ipca_indice.json": f"{SIDRA}/t/1737/n1/all/v/2266/p/all",
    # Alimentação e bebidas: tabela 1419 (2012-2019) e 7060 (2020 em diante)
    "ibge_ipca_alimentacao_2012_2019.json": f"{SIDRA}/t/1419/n1/all/v/63/p/all/c315/7170",
    "ibge_ipca_alimentacao.json": f"{SIDRA}/t/7060/n1/all/v/63/p/all/c315/7170",
    "dieese_salario_minimo.html": "https://www.dieese.org.br/analisecestabasica/salarioMinimo.html",
}

CAPITAIS = [
    "aracaju", "belem", "belohorizonte", "boavista", "brasilia", "campogrande",
    "cuiaba", "curitiba", "florianopolis", "fortaleza", "goiana", "joaopessoa",
    "macapa", "maceio", "manaus", "natal", "palmas", "portoalegre", "portovelho",
    "recife", "riobranco", "riodejaneiro", "salvador", "saoluis", "saopaulo",
    "teresina", "vitoria",
]
ESPELHO = "https://www.portaldefinancas.com/arq_cestas/{}.htm"


def baixar(url, destino, tentativas=3):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                destino.write_bytes(r.read())
                print("OK   ", destino.name)
                return True
        except Exception as e:  # noqa: BLE001
            print(f"erro ({i + 1}) {destino.name}: {e}")
            time.sleep(3 * (i + 1))
    return False


falhas = []
for arquivo, url in GERAIS.items():
    if not baixar(url, BRUTOS / arquivo):
        falhas.append(arquivo)
for cidade in CAPITAIS:
    if not baixar(ESPELHO.format(cidade), CESTAS / f"{cidade}.htm"):
        falhas.append(cidade)
    time.sleep(1)

print("\nFalhas:", falhas or "nenhuma")
