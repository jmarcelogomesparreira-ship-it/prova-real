"""Lista quais tabelas do IBGE têm dados por município (N6)."""
import json
import sys
import urllib.request

for t in sys.argv[1:]:
    try:
        req = urllib.request.Request(f"https://servicodados.ibge.gov.br/api/v3/agregados/{t}/metadados",
                                     headers={"User-Agent": "Mozilla/5.0"})
        m = json.loads(urllib.request.urlopen(req, timeout=60).read())
        niv = m["nivelTerritorial"]["Administrativo"]
        if "N6" in niv:
            print("N6", t, m["periodicidade"]["inicio"], m["periodicidade"]["fim"], m["nome"][:150], flush=True)
            for v in m["variaveis"]:
                print("    var", v["id"], v["nome"][:130], flush=True)
            for c in m["classificacoes"]:
                print("    class", c["id"], c["nome"][:60], [(k["id"], k["nome"][:30]) for k in c["categorias"]][:12], flush=True)
    except Exception as e:  # noqa: BLE001
        print("erro", t, e, flush=True)
