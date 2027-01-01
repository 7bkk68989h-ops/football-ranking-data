# Próximas finais (e as meias-finais já com equipas), para o ecrã Hoje e o widget (pedido do Pedro, 29 dez. 2026).
# Lê o artigo de cada final deste ano e do próximo ("2027 UEFA Champions League final") e o da edição em curso
# ("2026–27 Taça da Liga"), e fica com os jogos de hoje em diante. Grava upcoming.json, que o conversor põe nos dados.
# Só entra o que o artigo diz: sem dia certo, o jogo não aparece; sem hora com fuso conhecido, fica só o dia.
# Chamado no fim de harvest_dates.py. À mão, a partir da raiz: python3 Tools/wikipedia/harvest_upcoming.py
import datetime, json, os, re, sys, time
from zoneinfo import ZoneInfo
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here))
sys.path.insert(0, here)
import harvest_finals as hf
from harvest_dates import ARTICLES
from merge import norm

OUT = os.path.join(here, "upcoming.json")
OFFSETS = {"WET": 0, "GMT": 0, "UTC": 0, "WEST": 1, "BST": 1, "CET": 1, "CEST": 2, "EET": 2, "EEST": 3, "MSK": 3, "TRT": 3}
# Hora local sem fuso no artigo: só nas provas de um país, pelo fuso dele.
ZONES = {"PT": "Europe/Lisbon", "ES": "Europe/Madrid", "GB-ENG": "Europe/London", "GB-SCT": "Europe/London", "IT": "Europe/Rome", "DE": "Europe/Berlin",
         "FR": "Europe/Paris", "NL": "Europe/Amsterdam", "BE": "Europe/Brussels", "TR": "Europe/Istanbul", "GR": "Europe/Athens"}
INFOBOX = ("infobox football match", "infobox international football match", "infobox football championship match")

def kickoff(day, value, country):
    """O instante do início, em UTC, ou None."""
    v = re.sub(r"<ref.*?(?:/>|</ref>)", "", value or "", flags=re.S)
    m = re.search(r"\{\{\s*UTZ\s*\|\s*(\d{1,2}):(\d{2})\s*\|\s*([+-−]?\d+(?:\.\d+)?)", v)
    if m: h, mi, off = int(m[1]), int(m[2]), float(m[3].replace("−", "-"))
    else:
        t = hf.plain(re.sub(r"\{\{\s*(?:nowrap|abbr)\s*\|([^{}|]*)[^{}]*\}\}", r"\1", v))
        m = re.search(r"(\d{1,2})[:.](\d{2})\s*(a\.?m\.?|p\.?m\.?)?", t, re.I)
        if not m: return None
        h, mi = int(m[1]), int(m[2])
        if m[3]: h = h % 12 + (12 if m[3].lower().startswith("p") else 0)
        z = re.search(r"\b(" + "|".join(OFFSETS) + r")\b", v); u = re.search(r"UTC\s*([+−-]\s*\d+)", v)
        if u: off = float(u[1].replace("−", "-").replace(" ", ""))
        elif z: off = OFFSETS[z[1]]
        elif country in ZONES:
            off = datetime.datetime.fromisoformat(f"{day}T{h:02d}:{mi:02d}").replace(tzinfo=ZoneInfo(ZONES[country])).utcoffset().total_seconds() / 3600
        else: return None
    if h > 23 or mi > 59: return None
    at = datetime.datetime.fromisoformat(f"{day}T{h:02d}:{mi:02d}") - datetime.timedelta(hours=off)
    return at.strftime("%Y-%m-%dT%H:%M:00Z")

def heading_stage(text, position):
    """A fase, pelo título de secção mais próximo antes da ficha ("Final", "Semi-finals")."""
    for h in reversed(re.findall(r"\n=+\s*([^=\n]+?)\s*=+", text[:position])):
        if re.fullmatch(r"(?:the )?finals?", h, re.I): return "final"
        if re.search(r"semi-?\s?finals?", h, re.I): return "semifinal"
        if not re.search(r"\bleg\b|match|summary|details|bracket", h, re.I): return None
    return None

def final_sentence(text):
    """(dia, estádio) da final, de uma frase da introdução do artigo da edição com um só dia."""
    head = re.sub(r"<ref[^>/]*/>|<ref.*?</ref>|\{\{[^{}]*\}\}", "", re.split(r"\n==[^=]", text, maxsplit=1)[0], flags=re.S)
    for sentence in re.split(r"(?<=[.])\s+(?=[A-Z\[])|\n", head):
        plain = hf.plain(sentence)
        m = re.search(r"(?<!semi-)(?<!quarter-)(?<!previous season's )\bfinal\b(?! (?:of|against|four|round|stage|tournament))([^.;]{0,80}?)\b(\d{1,2} [A-Z][a-z]+ \d{4})\b", plain, re.I)
        if m and not re.search(r"\bbeaten|defeat|\bwon\b|semi-?final|quarter-?final", m[1], re.I):
            at = re.search(r"\bat (?:the )?((?:[A-ZÀ-Þ][\w'.-]* ?|de |da |do |la )+?)(?= on\b| in\b|,|$)", m[1].strip())
            return m[2], (at[1].strip() if at else "")
    return None

def main():
    data = json.load(open(os.path.join(root, "FootballRanking/Resources/football_data.json")))
    comps = {c["id"]: c for c in data["competitions"]}
    arts = os.path.join(root, "Tools/crests/club_articles.json")
    by_article = {norm(a): cid for cid, a in (json.load(open(arts)) if os.path.exists(arts) else {}).items()}
    by_name = {}
    for c in data["clubs"]:
        for n in {c["name"], c["shortName"]}: by_name.setdefault((norm(n), c["country"]), c["id"])
    short = {c["id"]: c["shortName"] for c in data["clubs"]}
    extra = json.load(open(os.path.join(root, "Tools/wikidata/extra_competitions.json")))
    today = datetime.date.today(); y = today.year
    want = {}   # título -> (competição, é o artigo de uma final)
    for cid in comps:
        article = ARTICLES.get(cid) or (extra.get(cid) or {}).get("name")
        for phrase in hf.COMPS.get(cid, []) + (hf.COMPS["fifa-intercontinental"] if cid == "fifa-ic" else []):
            is_final = bool(re.search(r"finals?$", phrase)) or phrase == "MLS Cup"
            for t in (f"{y} {phrase}", f"{y + 1} {phrase}", f"{y - 1}–{y % 100:02d} {phrase}", f"{y}–{(y + 1) % 100:02d} {phrase}", f"{phrase} {y}", f"{phrase} {y + 1}"):
                want.setdefault(t, (cid, is_final or comps[cid]["kind"] in ("superCup", "continentalSuperCup")))
        if comps[cid]["kind"] != "league" and article:
            for t in (f"{y} {article}", f"{y + 1} {article}", f"{y - 1}–{y % 100:02d} {article}", f"{y}–{(y + 1) % 100:02d} {article}"): want.setdefault(t, (cid, False))
    found, seen_pages = {}, set()

    def side(value, country):
        t = hf.team(re.sub(r"\{\{\s*nowrap\s*\|", "", value or ""))
        if re.search(r"\bor\b", hf.plain(value or "")): return None   # "Barcelona or Atlético Madrid": ainda não se sabe
        name = re.sub(r"[{}|]", "", t["name"]).strip()
        if not name or re.search(r"\b(TBD|TBA|winners?|losers?|to be|semi-?finals?|team \d|runners)\b", name, re.I): return None
        country = t["country"] or country
        cid = by_article.get(norm(t["link"] or "")) or by_name.get((norm(name), country)) or by_name.get((norm(t["link"] or ""), country))
        return {"name": short.get(cid, name), **({"club": cid} if cid else {})}

    def add(comp, stage, p, home, away):
        day = hf.date(p.get("date"))
        if not day or day < today.isoformat() or day > f"{y + 1}-12-31": return
        country = comps[comp].get("country")
        teams = [side(p.get(home), country), side(p.get(away), country)]
        if stage == "semifinal" and not all(teams): return
        # Uma final por jogar tem de estar por jogar: com resultado, não entra.
        if re.search(r"\d\s*[–-]\s*\d", hf.plain(p.get("score", ""))): return
        venue = ", ".join(x for x in (hf.plain(re.sub(r"<ref.*?(?:/>|</ref>)", "", v, flags=re.S)) for v in (p.get("stadium") or "", p.get("city") or p.get("location") or "")) if x and not re.search(r"TBD|TBA", x))
        key = f"{comp}|{day}|{stage}" + ("" if stage == "final" else "|" + "-".join(t.get("club") or t["name"] for t in teams))
        item = {"id": key, "competition": comp, "stage": stage, "date": day}
        # As supertaças jogam-se muitas vezes noutro país: sem fuso escrito, a hora local não se sabe.
        at = kickoff(day, p.get("time") or p.get("kickoff"), None if comps[comp]["kind"] == "superCup" else country)
        if at: item["kickoff"] = at
        if venue: item["venue"] = venue
        for k, t in zip(("home", "away"), teams):
            if t: item[k] = t
        old = found.get(key)
        if not old or len(item) > len(old): found[key] = item

    # Primeiro só se pergunta que artigos existem (respostas pequenas); depois lê-se o texto desses.
    titles, every = [], sorted(want)
    for i in range(0, len(every), 50):
        d = hf.api({"action": "query", "prop": "info", "titles": "|".join(every[i:i + 50])})
        titles += [p["title"] for p in d["query"].get("pages", []) if not p.get("missing") and p["title"] in want]
        time.sleep(0.5)
    print(f"artigos: {len(titles)} de {len(every)} títulos possíveis", flush=True)
    for i in range(0, len(titles), 20):
        batch = titles[i:i + 20]
        d = hf.api({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "redirects": 1, "titles": "|".join(batch)})
        back = {}
        for step in ("normalized", "redirects"):
            for m in d["query"].get(step, []): back[m["to"]] = back.get(m["from"], m["from"])
        for page in d["query"].get("pages", []):
            text = (page.get("revisions") or [{}])[0].get("slots", {}).get("main", {}).get("content", "")
            asked = back.get(page["title"], page["title"])
            if not text or asked not in want or page["title"] in seen_pages: continue
            seen_pages.add(page["title"])
            comp, is_final = want[asked]
            # Um pedido que a Wikipédia reencaminha para o artigo da edição já não é o artigo da final.
            is_final = is_final and (asked == page["title"] or bool(re.search(r"finals?\b|cup \d{4}$|\d{4} mls cup", page["title"], re.I)))
            text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
            if is_final:
                for t in hf.templates(text, INFOBOX)[:1]:
                    p = hf.params(t["box"]); add(comp, "final", p, "team1", "team2")
            for t in hf.templates(text):
                stage = heading_stage(text, text.find(t["box"]))
                if stage is None and is_final and len(hf.templates(text)) <= 2: stage = "final"
                if stage: add(comp, stage, hf.params(t["box"]), "team1", "team2")
            # Sem ficha da final, o dia que o artigo diz em texto ("The final will take place on 29 May 2027").
            if not any(x["competition"] == comp and x["stage"] == "final" for x in found.values()):
                told = final_sentence(text)
                if told: add(comp, "final", {"date": told[0], "stadium": told[1]}, "team1", "team2")
        time.sleep(1.2)
    # A mesma final na ficha do jogo e na do artigo, em dias diferentes, fica só uma vez por dia; ordena-se pelo dia.
    items = sorted(found.values(), key=lambda x: (x["date"], x.get("kickoff") or "", x["id"]))
    json.dump(items, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(f"próximos jogos: {len(items)} em {len({x['competition'] for x in items})} provas, de {len(seen_pages)} artigos")
    for x in items: print(" ", x["date"], x.get("kickoff", "sem hora")[-9:], x["stage"], x["competition"], (x.get("home") or {}).get("name"), "-", (x.get("away") or {}).get("name"), "|", x.get("venue"))

if __name__ == "__main__": main()
