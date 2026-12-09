"""Passo 5a - Bolsa Família e BPC por município (Portal da Transparência).

O Portal publica, todo mês, um arquivo com TODOS os pagamentos (um por
beneficiário, com nome e CPF). O robô baixa o arquivo, soma por município
e guarda só os totais: quantidade de beneficiários e valor pago.
Nenhum dado pessoal é salvo no repositório.

Uso: python passo5a_baixar.py [AAAAMM ...]   (sem meses = meses padrão)
"""
import csv
import io
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "dados" / "brutos" / "beneficios"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://portaldatransparencia.gov.br/download-de-dados/{base}/{mes}"


def base_bolsa(mes):
    """Nome do conjunto de dados de cada época do programa."""
    if mes >= "202303":
        return "novo-bolsa-familia"
    if mes >= "202111":
        return "auxilio-brasil"
    return "bolsa-familia-pagamentos"


def baixar(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (prova-real)"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=600) as r, open(destino, "wb") as f:
                while True:
                    bloco = r.read(1 << 20)
                    if not bloco:
                        break
                    f.write(bloco)
            return True
        except Exception as e:  # noqa: BLE001
            print(f"    erro ({i + 1}): {str(e)[:150]}", flush=True)
            time.sleep(10 * (i + 1))
    return False


def achar(cab, *palavras):
    for i, c in enumerate(cab):
        n = c.upper()
        if all(p in n for p in palavras):
            return i
    return None


def agregar(zip_path):
    """Soma por município: (uf, código SIAFI, nome) -> [beneficiários, valor]."""
    tot = {}
    with zipfile.ZipFile(zip_path) as z:
        for nome in z.namelist():
            if not nome.lower().endswith(".csv"):
                continue
            with z.open(nome) as bruto:
                f = io.TextIOWrapper(bruto, encoding="latin-1", newline="")
                r = csv.reader(f, delimiter=";")
                cab = next(r)
                i_uf = achar(cab, "UF")
                i_cod = achar(cab, "MUNIC", "SIAFI") or achar(cab, "CÓDIGO MUNIC") or achar(cab, "COD", "MUNIC")
                i_nome = achar(cab, "NOME MUNIC")
                i_val = achar(cab, "VALOR")
                print("    colunas:", cab, flush=True)
                for linha in r:
                    try:
                        k = (linha[i_uf], linha[i_cod], linha[i_nome])
                        v = float(linha[i_val].replace(".", "").replace(",", "."))
                    except (IndexError, ValueError):
                        continue
                    a = tot.setdefault(k, [0, 0.0])
                    a[0] += 1
                    a[1] += v
    return tot


def processar(base, mes):
    destino_csv = OUT / f"{base}_{mes}.csv"
    if destino_csv.exists():
        print(f"  {base} {mes}: já existe", flush=True)
        return True
    with tempfile.TemporaryDirectory() as tmp:
        zp = Path(tmp) / "a.zip"
        t0 = time.time()
        if not baixar(URL.format(base=base, mes=mes), zp):
            print(f"  {base} {mes}: não baixou", flush=True)
            return False
        print(f"  {base} {mes}: {zp.stat().st_size / 1e6:.0f} MB em {time.time() - t0:.0f}s", flush=True)
        try:
            tot = agregar(zp)
        except zipfile.BadZipFile:
            print(f"  {base} {mes}: arquivo não é zip (mês ainda não publicado?)", flush=True)
            return False
    with open(destino_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["uf", "cod_siafi", "municipio", "beneficiarios", "valor"])
        for (uf, cod, nome), (n, v) in sorted(tot.items()):
            w.writerow([uf, cod, nome, n, round(v, 2)])
    print(f"  {base} {mes}: {len(tot)} municípios, {sum(n for n, _ in tot.values()):,} pagamentos, "
          f"R$ {sum(v for _, v in tot.values()):,.0f}", flush=True)
    return True


meses = [a for a in sys.argv[1:] if a.isdigit() and len(a) == 6]
if not meses:
    # dezembro de cada ano + o mês mais recente que existir
    meses = [f"{a}12" for a in range(2019, 2026)]
    for tentativa in ("202611", "202610", "202609", "202608"):
        if processar(base_bolsa(tentativa), tentativa):
            processar("bpc", tentativa)
            break
for mes in meses:
    processar(base_bolsa(mes), mes)
    processar("bpc", mes)
