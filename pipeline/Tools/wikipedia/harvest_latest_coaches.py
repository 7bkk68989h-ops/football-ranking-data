# Treinador de campeões recentes que as listas de harvest_managers.py ainda não têm (o Pedro, 1 dez. 2026: o Flamengo campeão de
# 21 nov. estava sem treinador, porque a lista da Wikipédia só o recebeu a 30). Lê o artigo da época ("2026 Campeonato Brasileiro
# Série A"): a tabela das equipas (Team | Manager | …) e a das mudanças de treinador. Só entra um treinador certo:
#   - é uma só pessoa, com artigo na Wikipédia, e não é interino;
#   - se o clube mudou de treinador na época, o último a entrar até ao dia do título é o da tabela, e ninguém saiu ou entrou depois;
#   - o Wikidata (treinador do clube, P286, no dia do título), quando o tem, não diz outra pessoa.
# O que não passa fica sem treinador e em latest_coaches_report.json. Grava latest_coaches.json (competição -> época -> clube, treinador).
# Corre no fim de harvest_dates.py. À mão: python3 Tools/wikipedia/harvest_latest_coaches.py
import json, os, re, sys, datetime, urllib.parse
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here))
sys.path.insert(0, here)
import harvest_dates as hd
import wp

TEAM = re.compile(r"^(team|club)s?$", re.I)
COACH = re.compile(r"^(manager|head coach|coach)$", re.I)

def norm(t): return re.sub(r"[^a-z0-9]", "", urllib.parse.unquote(t or "").lower())

def text_of(cell):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", cell["text"])).strip()

def parse(title):
    p = wp.Tables(); p.feed(hd.wp_api({"action": "parse", "page": title, "prop": "text", "redirects": 1})["parse"]["text"])
    return [wp.grid(t) for t in p.tables]

def same_club(cell, names):
    return norm(cell.get("link")) in names or norm(text_of(cell)) in names

def days(cell):
    return [d.isoformat() for d in hd.dates_in(text_of(cell))]

def coach_of(grids, names, day):
    """(nome, artigo) do treinador do clube no dia do título, ou (None, motivo)."""
    found, changes = [], []
    for g in grids:
        if len(g) < 3: continue
        head = [text_of(c) for c in g[0]]
        ti = next((i for i, h in enumerate(head) if TEAM.match(h)), None)
        if ti is None: continue
        oi = next((i for i, h in enumerate(head) if re.match(r"outgoing", h, re.I)), None)
        ii = next((i for i, h in enumerate(head) if re.match(r"incoming", h, re.I)), None)
        mi = next((i for i, h in enumerate(head) if COACH.match(h)), None)
        rows = [r for r in g[1:] if len(r) == len(head) and same_club(r[ti], names)]
        if oi is not None and ii is not None:
            # as datas: a da saída antes da coluna de quem entra, a da entrada depois
            changes += [(r[ii], [d for c in r[oi:ii] for d in days(c)], [d for c in r[ii:] for d in days(c)]) for r in rows]
        elif mi is not None and oi is None and not re.search(r"month", " ".join(head), re.I):
            found += [r[mi] for r in rows]
    if len(found) != 1: return None, "sem tabela das equipas" if not found else "mais de uma linha"
    cell = found[0]; name, link = text_of(cell), cell.get("link")
    if re.search(r"interim|caretaker|acting", name, re.I): return None, f"interino: {name}"
    if not link or re.search(r"[,/&]| and ", name): return None, f"nome incerto: {name}"
    if changes:
        if not all(out or inn for _, out, inn in changes): return None, "mudança sem data"
        # a mudança conta pela última data que tem (quem saiu e quem entrou têm de ser os dois antes do título)
        when = [(max(out + inn), c) for c, out, inn in changes]
        if not day or any(w > day for w, _ in when): return None, "mudou depois do título ou título sem data"
        last = max(when, key=lambda x: x[0])[1]
        if norm(last.get("link")) != norm(link): return None, f"a tabela diz {name}, a última mudança {text_of(last)}"
    return re.sub(r"\s*\([^)]*\)$", "", link), link

def wikidata_coaches(qid, day):
    """Treinadores do clube no dia do título segundo o Wikidata (P286 com início): conjunto de itens."""
    r = hd.get(f"https://www.wikidata.org/w/api.php?action=wbgetclaims&entity={qid}&property=P286&format=json")
    out = set()
    when = lambda q, p: next((x["datavalue"]["value"]["time"][1:11] for x in q.get(p, []) if x.get("datavalue")), None)
    for c in r.get("claims", {}).get("P286", []):
        q = c.get("qualifiers", {}); start, end = when(q, "P580"), when(q, "P582")
        if c["rank"] == "deprecated" or not c["mainsnak"].get("datavalue") or not start or start[:10] > day or (end and end < day): continue
        if not end and "P582" in q: continue
        out.add((start, c["mainsnak"]["datavalue"]["value"]["id"]))
    return {max(out)[1]} if out else set()

def main():
    today = datetime.date.today()
    load = lambda p: json.load(open(os.path.join(root, p))) if os.path.exists(os.path.join(root, p)) else {}
    data = load("FootballRanking/Resources/football_data.json")
    managers, dates = load("Tools/wikipedia/wikipedia_managers.json"), load("Tools/wikipedia/title_dates.json")
    qids, arts = load("Tools/wikidata/club_qids.json"), load("Tools/crests/club_articles.json")
    latest = load("Tools/wikipedia/latest_winners.json")
    clubs = {c["id"]: c for c in data["clubs"]}; comps = {c["id"]: c for c in data["competitions"]}
    previous = load("Tools/wikipedia/latest_coaches.json")
    out = {c: {s: w for s, w in v.items() if hd.end_year(s) >= today.year - 2} for c, v in previous.items()}
    report = {"novos": [], "sem_treinador": []}; grids = {}
    for h in data["honours"]:
        comp = h["competition"]
        if comp not in managers: continue            # só os campeonatos que já mostram treinadores
        for label in set(h.get("seasons") or []):
            if hd.end_year(label) < today.year - 1 or re.search(r"[A-Za-z]", label): continue
            # sem treinador, ou com o que este script pôs (para o rever)
            mine = out.get(comp, {}).get(label, {})
            if label in (h.get("coaches") or {}) and mine.get("club") != h["club"]: continue
            if any(o["competition"] == comp and o["club"] != h["club"] and label in (o.get("seasons") or []) for o in data["honours"]):
                report["sem_treinador"].append(f"{comp} {label} {h['club']}: época com dois campeões"); continue
            article = (dates.get(comp, {}).get(label) or {}).get("article") or (latest.get(comp, {}).get(label) or {}).get("article")
            titles = [article] if article else hd.season_titles(comp, label, hd.ARTICLES.get(comp) or comps[comp]["name"])
            g = None
            for t in titles:
                try: grids[t] = grids.get(t) or parse(t); g = grids[t]; article = t; break
                except KeyError: continue             # o artigo não existe
            day = (h.get("dates") or {}).get(label)
            c = clubs[h["club"]]; names = {norm(x) for x in (c["shortName"], c["name"], arts.get(c["id"])) if x}
            coach, link = coach_of(g, names, day) if g else (None, "sem artigo da época")
            qid = qids.get(arts.get(c["id"])) or qids.get(c["shortName"])
            if coach and day and qid:
                wd = wikidata_coaches(qid, day)
                r = hd.wp_api({"action": "query", "prop": "pageprops", "ppprop": "wikibase_item", "redirects": 1, "titles": link})
                item = (r["query"]["pages"][0].get("pageprops") or {}).get("wikibase_item")
                if wd and item not in wd: coach, link = None, f"o Wikidata dá outro treinador ({', '.join(wd)}), a Wikipédia {coach}"
            if not coach:
                report["sem_treinador"].append(f"{comp} {label} {h['club']}: {link}")
                out.get(comp, {}).pop(label, None); continue
            out.setdefault(comp, {})[label] = {"club": h["club"], "coach": coach, "article": article}
            report["novos"].append(f"{comp} {label} {c['shortName']}: {coach}")
    json.dump({c: v for c, v in out.items() if v}, open(os.path.join(here, "latest_coaches.json"), "w"), ensure_ascii=False, indent=1, sort_keys=True)
    json.dump(report, open(os.path.join(here, "latest_coaches_report.json"), "w"), ensure_ascii=False, indent=1)
    print(f"últimos treinadores: {len(report['novos'])} | sem treinador: {len(report['sem_treinador'])}")

if __name__ == "__main__":
    main()
