# O mesmo jogador ligado a artigos diferentes em finais diferentes (pedido do Pedro, 1 jan. 2027: a pesquisa
# mostrava três «Danilo Pereira», ligados a "Danilo Pereira", "Danilo Pereira (footballer)" e
# "Danilo Pereira (Portuguese footballer)"; os dois últimos são redireccionamentos do primeiro).
# Pergunta à Wikipédia inglesa para onde vai cada artigo de jogador dos dados e grava em
# `people_redirects.json` os que são redireccionamentos para outro artigo; `finals_merge.fix_people_links`
# passa-os ao artigo final, e a app junta-os numa só pessoa. Só se seguem redireccionamentos para um
# artigo inteiro: os que vão para uma secção ("Lista de…#Fulano") ou para uma página de desambiguação
# ficam como estão, porque aí pessoas diferentes podiam ir dar ao mesmo sítio.
#
#   python3 Tools/wikipedia/harvest_people_redirects.py    (precisa do football_data.json convertido)
#
# Guarda os artigos já vistos (`checked`): cada corrida só pergunta os novos. Chamado no fim de harvest_dates.py.
import json, os, time, urllib.error, urllib.parse, urllib.request

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(os.path.dirname(here))
OUT = os.path.join(here, "people_redirects.json")
UA = {"User-Agent": "FootballRankingApp/0.1 (data pipeline for an iOS app)"}
DELAY = float(os.environ.get("WP_DELAY", "1.2"))

def articles(data):
    """Os artigos dos jogadores dos onzes, golos e penáltis (sem `wiki`, o artigo é o nome; "" = sem artigo)."""
    out = set()
    for h in data["honours"]:
        for f in h.get("finals") or []:
            for m in f.get("matches") or []:
                people = []
                for sheet in (m.get("lineups") or {}).values():
                    if isinstance(sheet, dict):
                        people += [(p, "name") for p in sheet.get("starters", []) + (sheet.get("substitutes") or [])]
                people += [(g, "player") for g in (m.get("goals") or []) + (m.get("shootout") or [])]
                for p, key in people:
                    a = p["wiki"] if "wiki" in p else (p.get(key) or "").strip()
                    if a: out.add(a)
    return out

def get(params):
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    for attempt in range(6):
        try:
            out = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
            time.sleep(DELAY); return out
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get("Retry-After") or 0) or 20 * (attempt + 1)
            print(f"  ({e.code}; espera {wait} s)", flush=True); time.sleep(wait)
        except Exception as e:
            print(f"  ({e}; de novo)", flush=True); time.sleep(5 * (attempt + 1))
    raise SystemExit("Wikipédia sem resposta")

def main():
    saved = json.load(open(OUT)) if os.path.exists(OUT) else {"redirects": {}, "checked": []}
    redirects, checked = saved["redirects"], set(saved["checked"])
    data = json.load(open(os.path.join(root, "FootballRanking", "Resources", "football_data.json")))
    todo = sorted(articles(data) - checked - set(redirects))
    print(f"artigos de jogadores por ver: {len(todo)}", flush=True)
    def write():
        json.dump({"redirects": dict(sorted(redirects.items())), "checked": sorted(checked)},
                  open(OUT + ".tmp", "w"), ensure_ascii=False, indent=0)
        os.replace(OUT + ".tmp", OUT)
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        q = get({"action": "query", "titles": "|".join(chunk), "redirects": 1, "prop": "pageprops",
                 "ppprop": "disambiguation", "format": "json", "formatversion": 2}).get("query", {})
        normal = {n["from"]: n["to"] for n in q.get("normalized", [])}
        hops = {r["from"]: r for r in q.get("redirects", [])}
        disamb = {p["title"] for p in q.get("pages", []) if "disambiguation" in (p.get("pageprops") or {})}
        for title in chunk:
            t = normal.get(title, title)
            r = hops.get(t)
            if r and not r.get("tofragment") and r["to"] not in disamb and r["to"] != title:
                redirects[title] = r["to"]
            checked.add(title)
        if i % 1000 == 0: write(); print(f"  {i}/{len(todo)}", flush=True)
    write()
    print(f"redireccionamentos: {len(redirects)}")

if __name__ == "__main__":
    main()
