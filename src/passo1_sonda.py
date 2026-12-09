"""Passo 1 - Sonda das fontes.

Testa cada fonte de dados, salva o que vier em dados/brutos/ e escreve
um relatório em dados/sonda.md dizendo o que funcionou.
Só usa a biblioteca padrão do Python.
"""
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
BRUTOS.mkdir(parents=True, exist_ok=True)

SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados?formato=json"
SIDRA = "https://apisidra.ibge.gov.br/values"

FONTES = [
    # (arquivo, descrição, url)
    ("bcb_salario_minimo.json", "Banco Central - salário mínimo (SGS 1619)", SGS.format(1619)),
    ("bcb_ipca_mensal.json", "Banco Central - IPCA % ao mês (SGS 433)", SGS.format(433)),
    ("bcb_inpc_mensal.json", "Banco Central - INPC % ao mês (SGS 188)", SGS.format(188)),
    ("ibge_ipca_indice.json", "IBGE/SIDRA - IPCA número-índice (tabela 1737)",
     f"{SIDRA}/t/1737/n1/all/v/2266/p/all"),
    ("ibge_ipca_alimentacao.json", "IBGE/SIDRA - IPCA Alimentação e bebidas, % mês (tabela 7060)",
     f"{SIDRA}/t/7060/n1/all/v/63/p/all/c315/7170"),
    ("ibge_renda_pnad.json", "IBGE/SIDRA - rendimento médio real habitual (PNAD, tabela 5436)",
     f"{SIDRA}/t/5436/n1/all/v/5932/p/all"),
    ("dieese_salario_minimo.html", "DIEESE - salário mínimo nominal × necessário",
     "https://www.dieese.org.br/analisecestabasica/salarioMinimo.html"),
    ("dieese_cesta_2025.html", "DIEESE - página da cesta básica (2025)",
     "https://www.dieese.org.br/analisecestabasica/analiseCestaBasica202512.html"),
]


def baixar(url, tentativas=3):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    erro = None
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read()
        except Exception as e:  # noqa: BLE001
            erro = e
            time.sleep(3 * (i + 1))
    raise erro


def resumo(conteudo, arquivo):
    if arquivo.endswith(".json"):
        try:
            dados = json.loads(conteudo)
            if isinstance(dados, list) and dados:
                return f"{len(dados)} registros; primeiro: {dados[0] if len(dados) < 2 else dados[1]}; último: {dados[-1]}"
        except ValueError:
            return "JSON inválido"
    return f"{len(conteudo):,} bytes"


linhas = [
    "# Sonda das fontes",
    "",
    f"Rodado em {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
    "",
    "| Fonte | Resultado | Detalhe |",
    "|---|---|---|",
]
for arquivo, desc, url in FONTES:
    try:
        status, conteudo = baixar(url)
        (BRUTOS / arquivo).write_bytes(conteudo)
        detalhe = resumo(conteudo, arquivo).replace("|", "/")[:300]
        linhas.append(f"| {desc} | OK ({status}) | {detalhe} |")
        print("OK  ", desc)
    except Exception as e:  # noqa: BLE001
        linhas.append(f"| {desc} | FALHOU | {str(e)[:200]} |")
        print("FALHA", desc, e)

(RAIZ / "dados" / "sonda.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print("\n".join(linhas))
