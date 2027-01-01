# Vai buscar à Wikipédia em inglês o artigo de cada final ("2014 UEFA Champions League final") e lê a
# ficha do jogo ({{Football box}}): equipas, resultado, data, estádio, marcadores com o minuto e, se
# houve desempate, quem marcou e quem falhou. Grava finals_details.json: competição -> ano -> jogos.
# Pedido do Pedro (12 out. 2026). Texto da Wikipédia: CC BY-SA 4.0 (crédito no About).
# Correr a partir da raiz:  python3 Tools/wikipedia/harvest_finals.py
import html, json, os, re, sys, time, urllib.request, urllib.parse
here = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "FootballRankingApp/0.1 (final match details for an iOS app)"}
OUT = os.path.join(here, "finals_details.json")
TITLES = os.path.join(here, "cache", "finals_titles.json"); BOXES = os.path.join(here, "cache", "finals_pages.json")   # fora do git (grande)

# competição -> expressões do título do artigo, depois do ano ("{ano} FA Cup final")
COMPS = {
 "uefa-cl": ["European Cup final", "UEFA Champions League final"], "uefa-el": ["UEFA Cup final", "UEFA Europa League final"],
 "uefa-cwc": ["European Cup Winners' Cup final", "UEFA Cup Winners' Cup final"],
 "uefa-ecl": ["UEFA Europa Conference League final", "UEFA Conference League final"], "uefa-super": ["European Super Cup", "UEFA Super Cup"],
 "conmebol-lib": ["Copa Libertadores finals", "Copa Libertadores final"], "conmebol-sud": ["Copa Sudamericana finals", "Copa Sudamericana final"],
 "caf-cl": ["African Cup of Champions Clubs final", "CAF Champions League final"],
 "afc-cl": ["Asian Club Championship final", "AFC Champions League final", "AFC Champions League Elite final"],
 "concacaf-cl": ["CONCACAF Champions League final", "CONCACAF Champions Cup final"],   # artigos só desde 2009 (o ano é o do fim da edição)
 "fifa-ic": ["Intercontinental Cup"], "fifa-intercontinental": ["FIFA Intercontinental Cup final"], "fifa-cwc": ["FIFA Club World Cup final", "FIFA Club World Championship final"],
 "pt-taca": ["Taça de Portugal final"], "pt-supertaca": ["Supertaça Cândido de Oliveira", "Supertaça de Portugal"], "pt-tacaliga": ["Taça da Liga final"],
 "es-copa": ["Copa del Rey final", "Copa del Generalísimo final", "Copa del Presidente de la República final"],
 "es-super": ["Supercopa de España final", "Supercopa de España"],
 "gb-fa": ["FA Cup final"], "gb-lc": ["Football League Cup final", "EFL Cup final"], "sct-taca": ["Scottish Cup final"],
 "de-pokal": ["DFB-Pokal final", "Tschammerpokal final"], "fr-coupe": ["Coupe de France final"], "it-coppa": ["Coppa Italia final"],
 "nl-knvb": ["KNVB Cup final"], "br-copa": ["Copa do Brasil finals", "Copa do Brasil final"],
 "us-taca": ["U.S. Open Cup final", "Lamar Hunt U.S. Open Cup final", "National Challenge Cup final"], "us-liga": ["MLS Cup"],
 "ca-taca": ["Canadian Championship final"],
 # Supertaças (pedido do Pedro, 18 nov. 2026: tocar na supertaça em "Esta época" abre o jogo): artigos "2026 DFL-Supercup"…
 "ae-supertaca": ["UAE Super Cup"],
 "ao-supertaca": ["Angolan SuperCup"],
 "at-supertaca": ["Austrian Supercup"],
 "be-supertaca": ["Belgian Super Cup"],
 "bg-supertaca": ["Bulgarian Supercup"],
 "br-supertaca": ["Supercopa do Brasil"],
 "by-supertaca": ["Belarusian Super Cup"],
 "ch-supertaca": ["Swiss Super Cup"],
 "cl-supertaca": ["Supercopa de Chile"],
 "cn-supertaca": ["Chinese FA Super Cup"],
 "co-supertaca": ["Superliga Colombiana"],
 "cy-supertaca": ["Cypriot Super Cup"],
 "cz-supertaca": ["Czech Supercup"],
 "de-supertaca": ["DFL-Supercup", "Franz Beckenbauer Supercup"],
 "dk-supertaca": ["Danish Supercup"],
 "dz-supertaca": ["Algerian Super Cup"],
 "ec-supertaca": ["Supercopa Ecuador"],
 "eg-supertaca": ["Egyptian Super Cup"],
 "fr-supertaca": ["Trophée des Champions"],
 "gb-supertaca": ["FA Community Shield"],
 "ge-supertaca": ["Georgian Super Cup"],
 "gh-supertaca": ["Ghana Super Cup"],
 "gr-supertaca": ["Greek Super Cup"],
 "hu-supertaca": ["Hungarian Super Cup"],
 "ie-supertaca": ["President of Ireland's Cup"],
 "il-supertaca": ["Israel Super Cup"],
 "ir-supertaca": ["Iranian Super Cup"],
 "it-supertaca": ["Supercoppa Italiana"],
 "jp-supertaca": ["Japanese Super Cup"],
 "kr-supertaca": ["Korean Super Cup"],
 "mx-supertaca": ["Campeón de Campeones"],
 "nl-supertaca": ["Johan Cruyff Shield"],
 "no-supertaca": ["Mesterfinalen"],
 "pl-supertaca": ["Polish Super Cup"],
 "py-supertaca": ["Supercopa Paraguay"],
 "qa-supertaca": ["Qatari Super Cup"],
 "sa-supertaca": ["Saudi Super Cup final", "Saudi Super Cup"],   # desde 2022 a quatro: o artigo da final primeiro
 "sa-taca": ["King Cup final", "King's Cup final"],
 "ro-supertaca": ["Supercupa României"],
 "ru-supertaca": ["Russian Super Cup"],
 "se-supertaca": ["Svenska Supercupen"],
 "si-supertaca": ["Slovenian Supercup"],
 "sk-supertaca": ["Slovak Super Cup"],
 "th-supertaca": ["Thailand Champions Cup"],
 "tn-supertaca": ["Tunisian Super Cup"],
 "tr-supertaca": ["Turkish Super Cup"],
 "ua-supertaca": ["Ukrainian Super Cup"],
 # Provas acrescentadas a 29 dez. 2026
 "sct-tacaliga": ["Scottish League Cup final"], "fr-tacaliga": ["Coupe de la Ligue final"], "jp-tacaliga": ["J.League Cup final", "J. League Cup final"],
 "jp-taca": ["Emperor's Cup final"], "ru-taca": ["Russian Cup final"], "dk-taca": ["Danish Cup final"], "il-taca": ["Israel State Cup final"],
 "kr-taca": ["Korean FA Cup final", "Korea Cup final"], "eg-taca": ["Egypt Cup final"],
 "conmebol-recopa": ["Recopa Sudamericana"], "conmebol-supercopa": ["Supercopa Libertadores finals", "Supercopa Sudamericana finals"],
 "conmebol-mercosur": ["Copa Mercosur finals"], "conmebol-merconorte": ["Copa Merconorte finals"], "conmebol-copa": ["Copa CONMEBOL finals"],
 "caf-cc": ["CAF Confederation Cup final"], "caf-cwc": ["African Cup Winners' Cup final"], "caf-cup": ["CAF Cup final"], "caf-super": ["CAF Super Cup"],
 "afc-cl2": ["AFC Cup final", "AFC Champions League Two final"], "afc-cwc": ["Asian Cup Winners' Cup final"], "afc-super": ["Asian Super Cup"],
}
# Canadian Championship (pedido do Pedro, 13 out. 2026): as finais de 2011 a 2017 e de 2020 não têm artigo próprio;
# a ficha delas está no artigo da edição, e a final são os últimos jogos (duas mãos; 2020 um só jogo).
# 2008 a 2010 foram uma fase de grupos (sem final).
SEASON_ARTICLES = {"ca-taca": {str(y): (f"{y} Canadian Championship", 2 if y < 2020 else 1) for y in (*range(2011, 2018), 2020)},
 # Clubes do Gana (pedido do Pedro, 25 nov. 2026: as finais da Taça do Gana só tinham o resultado). As finais da Taça dos Clubes
 # Campeões Africanos de 1966 a 1992 sem artigo próprio estão no artigo da edição (duas mãos; 1971 com finalíssima). Da Taça do
 # Gana só há artigo com a final em 2021, 2024–25 e 2025–26 (o ano é o do fim da época, como em finals_merge).
 "caf-cl": {str(y): (f"{y} African Cup of Champions Clubs", 3 if y == 1971 else 2) for y in (1966, 1967, 1968, 1970, 1971, 1972, *range(1974, 1984), 1985, 1990, 1991, 1992)},
 "gh-taca": {"2021": ("2021 Ghana FA Cup", 1), "2025": ("2024–25 Ghana FA Cup", 1), "2026": ("2025–26 Ghana FA Cup", 1)}}
# Resultados errados na ficha: (artigo, jogo da final) -> resultado (equipa 1, equipa 2). 1971: a ficha inglesa troca a primeira mão; a
# alemã, a RSSSF e a CAF dão Kotoko 3–0 em Kumasi (os dois golos do Gariba que a própria ficha inglesa lista são do Kotoko).
SCORE_FIX = {("1971 African Cup of Champions Clubs", 0): [3, 0]}
YEAR_CONTEXT = [None]   # as fichas antigas escrevem a data sem ano ("May 23"): o ano é o da edição
def api(params):
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": 2})
    for attempt in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except Exception as e:
            err = e; wait = str(getattr(e, "headers", None) and e.headers.get("Retry-After") or "")
            time.sleep(max(6 * (attempt + 1), min(int(wait), 120) + 1 if wait.isdigit() else 0))   # 429: o tempo que a Wikipédia pede
    raise SystemExit(f"sem resposta da Wikipédia: {err}")

def year_of(title, phrase):
    m = re.fullmatch(rf"(\d{{4}})(?:[–-](\d{{2,4}}))? {re.escape(phrase)}", title, re.I) or re.fullmatch(rf"{re.escape(phrase)} (\d{{4}})()", title, re.I)
    if not m: return None
    a = int(m.group(1)); b = m.group(2)
    return a if not b else (int(b) if len(b) == 4 else (a // 100) * 100 + int(b) + (100 if int(b) < a % 100 else 0))

def discover():
    found = json.load(open(TITLES)) if os.path.exists(TITLES) else {}
    for comp, phrases in COMPS.items():
        if comp in found: continue
        found[comp] = {}
        for phrase in phrases:
            offset = 0
            while True:
                for attempt in range(6):   # a pesquisa da Wikipédia responde às vezes "too busy" (23 dez. 2026)
                    d = api({"action": "query", "list": "search", "srsearch": f'intitle:"{phrase}"', "srnamespace": 0, "srlimit": 500, "sroffset": offset, "srprop": ""})
                    if "query" in d: break
                    time.sleep(10 * (attempt + 1))
                else: raise SystemExit(f"pesquisa recusada: {phrase}: {d.get('error')}")
                for hit in d["query"]["search"]:
                    y = year_of(hit["title"], phrase)
                    if y: found[comp].setdefault(str(y), hit["title"])
                if "continue" not in d: break
                offset = d["continue"]["sroffset"]; time.sleep(1)
            time.sleep(1)
        print(f"{comp}: {len(found[comp])} artigos", flush=True)
        os.makedirs(os.path.dirname(TITLES), exist_ok=True); json.dump(found, open(TITLES, "w"), ensure_ascii=False)
    return found

def templates(text, names=("football box", "footballbox", "football box collapsible", r"#invoke:football box\s*\|\s*main")):
    """Os {{Football box ...}} do artigo (chavetas equilibradas), cada um com o texto que se lhe segue
    até à ficha seguinte: é aí que estão os onzes. Os artigos desde 2023 escrevem {{#invoke:football box|main ...}}."""
    spans = []
    for m in re.finditer(r"\{\{\s*(" + "|".join(names) + r")\s*[|\n]", text, re.I):
        depth = 0; i = m.start()
        while i < len(text) - 1:
            two = text[i:i + 2]
            if two == "{{": depth += 1; i += 2
            elif two == "}}":
                depth -= 1; i += 2
                if depth == 0: spans.append((m.start(), i)); break
            else: i += 1
    return [{"box": text[a:b], "after": text[b:(spans[k + 1][0] if k + 1 < len(spans) else len(text))][:16000]} for k, (a, b) in enumerate(spans)]

def page_boxes(text):
    """As fichas de um artigo. Nas edições com final a quatro (Supercoppa Italiana desde 2023–24, Supercopa de España) o artigo da edição
    tem as meias-finais e a final vem de outro artigo transcluído ({{:2025 Supercoppa Italiana final (December)}}): fica só a final
    (23 dez. 2026: a Supercoppa da Lazio, do Napoli e do Milan estavam sem jogo, porque só se liam as meias-finais)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    finals = [t.strip() for t in re.findall(r"\{\{\s*:([^{}|]*\bfinal\b[^{}|]*)\}\}", text, re.I)]
    if finals:
        d = api({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "redirects": 1, "titles": "|".join(finals[:20])})
        got = {p["title"]: (p.get("revisions") or [{}])[0].get("slots", {}).get("main", {}).get("content", "") for p in d["query"].get("pages", [])}
        for step in ("normalized", "redirects"):
            for m in d["query"].get(step, []):
                if m["to"] in got: got[m["from"]] = got[m["to"]]
        inner = [b for t in finals for b in templates(re.sub(r"<!--.*?-->", "", got.get(t, ""), flags=re.S))]
        if inner: return inner
    return templates(text)

def fetch_boxes(found):
    boxes = json.load(open(BOXES)) if os.path.exists(BOXES) else {}
    todo = sorted({t for c in found.values() for t in c.values()} - set(boxes))
    for i in range(0, len(todo), 20):
        batch = todo[i:i + 20]
        d = api({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "redirects": 1, "titles": "|".join(batch)})
        back = {}
        for step in ("normalized", "redirects"):
            for m in d["query"].get(step, []): back[m["to"]] = back.get(m["from"], m["from"])
        for page in d["query"].get("pages", []):
            text = (page.get("revisions") or [{}])[0].get("slots", {}).get("main", {}).get("content", "")
            boxes[back.get(page["title"], page["title"])] = page_boxes(text)
        for t in batch: boxes.setdefault(t, [])
        json.dump(boxes, open(BOXES, "w"), ensure_ascii=False)
        print(f"{min(i + 20, len(todo))}/{len(todo)}", flush=True); time.sleep(1.5)
    return boxes

def params(tpl):
    """Parâmetros de um modelo, separados pelos | do nível de cima."""
    body = tpl[2:-2]; parts = []; cur = ""; depth = 0; i = 0
    while i < len(body):
        two = body[i:i + 2]
        if two in ("{{", "[["): depth += 1; cur += two; i += 2
        elif two in ("}}", "]]"): depth -= 1; cur += two; i += 2
        elif body[i] == "|" and depth == 0: parts.append(cur); cur = ""; i += 1
        else: cur += body[i]; i += 1
    parts.append(cur); out = {}
    for p in parts[1:]:
        if "=" in p: k, v = p.split("=", 1); out[k.strip().lower()] = html.unescape(v.strip())   # "2&ndash;0"
    return out

FIFA = {"ESP": "ES", "POR": "PT", "ENG": "GB-ENG", "SCO": "GB-SCT", "WAL": "GB-WLS", "ITA": "IT", "GER": "DE", "FRG": "DE", "GDR": "DE", "FRA": "FR", "NED": "NL",
 "BEL": "BE", "AUT": "AT", "ROU": "RO", "ROM": "RO", "TUR": "TR", "RUS": "RU", "URS": "RU", "UKR": "UA", "SWE": "SE", "GRE": "GR", "ISR": "IL", "YUG": "RS",
 "SRB": "RS", "SCG": "RS", "TCH": "CZ", "CZE": "CZ", "SVK": "SK", "HUN": "HU", "POL": "PL", "SUI": "CH", "DEN": "DK", "NOR": "NO", "FIN": "FI", "BUL": "BG",
 "CRO": "HR", "SVN": "SI", "IRL": "IE", "CYP": "CY", "GEO": "GE", "BLR": "BY", "ARG": "AR", "BRA": "BR", "URU": "UY", "COL": "CO", "ECU": "EC", "CHI": "CL",
 "PAR": "PY", "PER": "PE", "BOL": "BO", "VEN": "VE", "MEX": "MX", "USA": "US", "CAN": "CA", "CRC": "CR", "EGY": "EG", "TUN": "TN", "MAR": "MA", "CMR": "CM",
 "ALG": "DZ", "COD": "CD", "ZAI": "CD", "GHA": "GH", "RSA": "ZA", "CIV": "CI", "GUI": "GN", "NGA": "NG", "CGO": "CG", "ANG": "AO", "MLI": "ML", "SEN": "SN",
 "SDN": "SD", "KOR": "KR", "JPN": "JP", "IRN": "IR", "CHN": "CN", "UAE": "AE", "QAT": "QA", "THA": "TH", "AUS": "AU", "KSA": "SA", "IRQ": "IQ", "KUW": "KW",
 "UZB": "UZ", "NZL": "NZ", "ISR": "IL", "LIB": "LB", "SYR": "SY"}
def plain(v):
    v = re.sub(r"\{\{[^{}]*\}\}", "", v); v = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", v)
    return re.sub(r"<[^>]+>|'''?", "", v).strip(" \n*")
def team(v):
    link = re.search(r"\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]", re.sub(r"\[\[(File|Image):[^\]]*\]\]", "", v))
    flag = re.search(r"\{\{\s*(?:#invoke:flag\s*\|\s*)?(?:flagicon|fbaicon|flagdeco|fbicon|flag icon)\s*\|\s*([A-Za-z ]+?)\s*[|}]", v)
    code = flag.group(1).upper() if flag else None
    return {"name": plain(link.group(2) or link.group(1)) if link else plain(v), "link": link.group(1).strip() if link else None, "country": FIFA.get(code)}
def player(chunk):
    link = re.search(r"\[\[([^\]|#]+)(?:\|[^\]]+)?\]\]", chunk)
    name = link.group(1) if link else plain(chunk)
    return re.sub(r"\s*\([^)]*\)$", "", name).strip(" ,;:.")
def article(chunk, name):
    """O artigo do jogador na Wikipédia, quando não é o próprio nome ("Ronaldo (Brazilian footballer)"):
    a app abre a ficha do jogador por aí (pedido do Pedro, 17 nov. 2026). Sem link não há artigo."""
    link = re.search(r"\[\[([^\]|#]+)(?:\|[^\]]+)?\]\]", chunk)
    if not link: return {"wiki": ""}
    title = link.group(1).strip().replace("_", " ")
    title = title[:1].upper() + title[1:]
    return {"wiki": title} if title != name else {}
def goals(v):
    out = []
    for chunk in re.split(r"\n\*|<br\s*/?>|\n", v or ""):
        found = list(re.finditer(r"\{\{\s*goal\s*\|([^{}]*)\}\}", chunk, re.I))   # "Derlei {{goal|45+1}}, {{goal|115}}"
        if not found: continue
        src = chunk[:found[0].start()] if player(chunk[:found[0].start()]) else re.sub(r"\{\{[^{}]*\}\}", "", chunk[found[-1].end():])
        who = player(src); wiki = article(src, who)
        for g in found:
            inner = g.group(1)
            if "|" not in inner and "," in inner: inner = "||".join(inner.split(","))   # "{{goal|18, 90+4}}" (Taça do Gana 2024–25)
            args = [a.strip() for a in inner.split("|")]
            for i in range(0, len(args), 2):
                minute = args[i].replace("'", "").strip(); note = (args[i + 1] if i + 1 < len(args) else "").lower()
                if not re.fullmatch(r"\d{1,3}(\+\d{1,2})?", minute) or not who: continue
                item = {"minute": minute, "player": who, **wiki}
                if "pen" in note: item["note"] = "pen"
                if "o.g" in note or "og" == note or "own" in note: item["note"] = "og"
                out.append(item)
    return out
def kicks(v):
    out = []
    v = re.sub(r"(\{\{\s*pen ?(?:goal|miss)[^{}]*\}\})\s*\n(?!\*)", r"\1 ", v or "")   # "{{pengoal}}\n[[Jogador]]" (Taça do Gana 2021)
    for chunk in re.split(r"\n\*|<br\s*/?>|\n", v or ""):
        k = re.search(r"\{\{\s*(pengoal|penmiss|pen ?goal|pen ?miss)[^{}]*\}\}", chunk, re.I)
        if not k: continue
        src = chunk[:k.start()] if player(chunk[:k.start()]) else re.sub(r"\{\{[^{}]*\}\}", "", chunk[k.end():])
        who = player(src)
        if who: out.append({"player": who, "scored": "goal" in k.group(1).lower(), **article(src, who)})
    return out
MONTHS = {m: i + 1 for i, m in enumerate("january february march april may june july august september october november december".split())}
def date(v):
    m = re.search(r"\{\{\s*start ?date(?: and age)?\s*\|\s*(\d{4})\s*\|\s*(\d{1,2})\s*\|\s*(\d{1,2})", v or "", re.I)
    if m: return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    t = plain(v or "")
    m = re.search(r"(?:^|\s)([A-Za-z]+) (\d{1,2})$", t.strip())   # "May 23", "Replay July 2"
    if m and YEAR_CONTEXT[0] and m.group(1).lower() in MONTHS: return f"{YEAR_CONTEXT[0]:04d}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    m = re.search(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", t) or None
    if m and m.group(2).lower() in MONTHS: return f"{int(m.group(3)):04d}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    m = re.search(r"([A-Za-z]+) (\d{1,2}), (\d{4})", t)
    if m and m.group(1).lower() in MONTHS: return f"{int(m.group(3)):04d}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    return None
POS = r"GK|DF|MF|FW|RB|LB|CB|SW|DM|CM|AM|RM|LM|RW|LW|CF|SS|ST|WB|RWB|LWB|RH|LH|CH|OR|OL|IR|IL|IF|OF|HB|FB|RF|LF|WF|LWF|RWF|RCB|LCB|RCM|LCM|RDM|LDM|D|M|F|G"
BOLD = "'" * 3
def lineups(text):
    """Os dois onzes que se seguem à ficha: [equipa 1, equipa 2], cada um com titulares, suplentes e treinador."""
    tables = []; cur = None; section = "start"; want_coach = False
    minute = r"(\d{1,3}(?:\+\d{1,2})?)'?"
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("{|"): cur = {"start": [], "sub": [], "coach": None}; tables.append(cur); section = "start"; want_coach = False; continue
        if cur is None or not line.startswith("|"): continue
        low = line.lower()
        if "substitut" in low and BOLD in line: section = "sub"; continue
        if re.search(BOLD + r"\s*(manager|head coach|coach|trainer)", low): want_coach = True; continue
        m = re.match(rf"\|\s*({POS})?\s*\|\|\s*(?:{BOLD}\s*(\d{{1,2}})?\s*{BOLD})?\s*\|\|(.*)$", line)
        if m and (m.group(1) or m.group(2)):
            cells = m.group(3).split("||"); src = re.sub(r"\{\{[^{}]*\}\}|<ref.*", "", cells[0]).split(" ([[Captain")[0]; name = player(src)
            if not name: continue
            ev = "||".join(cells[1:]) + cells[0]
            p = {"name": name, **article(src, name)}
            if m.group(2): p["number"] = int(m.group(2))
            if m.group(1): p["pos"] = m.group(1)
            if re.search(r"Captain \(association football\)|\(c\)", cells[0]): p["captain"] = True
            yel = re.findall(r"\{\{\s*yel\s*\|\s*" + minute, ev, re.I)
            so = re.search(r"\{\{\s*sent ?off\s*\|([^{}]*)\}\}", ev, re.I)
            if so:
                a = [x.strip().replace("'", "") for x in so.group(1).split("|") if x.strip()]
                mins = [x for x in a[1:] if re.fullmatch(r"\d{1,3}(\+\d{1,2})?", x)]
                if a and a[0] == "2" and len(mins) >= 2: yel.append(mins[0])
                if mins: p["red"] = mins[-1]
            if yel: p["yellow"] = yel
            off = re.search(r"\{\{\s*suboff\s*\|\s*" + minute, ev, re.I); on = re.search(r"\{\{\s*subon\s*\|\s*" + minute, ev, re.I)
            if off: p["off"] = off.group(1)
            if on: p["on"] = on.group(1)
            cur[section].append(p); continue
        if want_coach and "[[" in line:
            cur["coach"] = player(re.sub(r"\{\{[^{}]*\}\}|<ref.*", "", line[line.index("[["):])); want_coach = False
    return [t for t in tables if len(t["start"]) == 11][:2]

def match(item):
    tpl = item["box"]
    p = params(tpl)
    if not p.get("team1") or not p.get("team2"): return None
    if not p.get("score") and p.get("score1") and p.get("score2"): p["score"] = f'{plain(p["score1"])}–{plain(p["score2"])}'   # "|score1 = 1 |score2 = 2" (Taça do Gana 2024–25)
    s = re.search(r"(\d+)\s*[–\-−]\s*(\d+)", plain(re.sub(r"\{\{\s*score link\s*\|[^|{}]*\|([^{}]*)\}\}", r"\1", re.sub(r"<sup>.*?</sup>|<ref.*", "", p.get("score", ""), flags=re.S), flags=re.I)))   # "1–0<sup>1</sup>" (1971)
    if not s: return None
    ps = re.search(r"(\d+)\s*[–\-−]\s*(\d+)", plain(p.get("penaltyscore", ""))) or re.search(r"\(\s*(\d+)\s*[–\-−]\s*(\d+)\s*\[*p\b", p.get("score", ""))   # "1-1 (4-5 [[p]])" (Taça do Gana 2025–26)
    if not ps and int(s.group(1)) == int(s.group(2)):   # "Universitatea Craiova won 5–3 on penalties" (Supercupa României 2026)
        d = re.search(r"^(.*?)\s+won\s+(\d+)\s*[–\-−]\s*(\d+)\s+on\s+penalties", plain(p.get("details", "") + " " + p.get("result", "")), re.I)
        if d:
            w, a_, b_ = d.group(1).strip().lower(), int(d.group(2)), int(d.group(3))
            first = w in plain(p["team1"]).lower() or plain(p["team1"]).lower() in w
            ps = re.match(r"(\d+)–(\d+)", f"{a_}–{b_}" if first else f"{b_}–{a_}")
    venue = plain(p.get("stadium", "")); city = plain(p.get("location", ""))
    att = re.search(r"\d{1,3}(?:[,. ]\d{3})+|\d{3,6}", plain(re.sub(r"<ref.*", "", p.get("attendance", ""), flags=re.S)))
    ref = re.sub(r"\[\[:[a-z]{2}:", "[[", re.sub(r"<ref.*|\{\{[^{}]*\}\}", "", p.get("referee", ""), flags=re.S)).strip()   # "[[:fr:X|X]]"
    m = {"team1": team(p["team1"]), "team2": team(p["team2"]), "score": [int(s.group(1)), int(s.group(2))], "date": date(p.get("date")),
         "venue": ", ".join(x for x in (venue, city.split(",")[0]) if x) or None,
         "aet": bool(re.search(r"y|a\.?e\.?t", p.get("aet", ""), re.I) or re.search(r"a\.e\.t|aet", p.get("score", ""), re.I)),
         "goals1": goals(p.get("goals1")), "goals2": goals(p.get("goals2")), "pens1": kicks(p.get("penalties1")), "pens2": kicks(p.get("penalties2")),
         "penscore": [int(ps.group(1)), int(ps.group(2))] if ps else None,
         "attendance": int(re.sub(r"\D", "", att.group())) if att else None,
         "referee": (player(ref[:ref.index("]]") + 2] if ref.lstrip().startswith("[[") and "]]" in ref else ref.split("(")[0]) or None) if ref.strip() else None}   # "[[X (referee)|X]] (País)"
    teams = lineups(item.get("after", ""))
    if len(teams) == 2: m["lineup1"], m["lineup2"] = teams
    return m

def recent():
    """Só as finais deste ano e do anterior, lidas sempre de novo (sem cache) e juntas ao finals_details.json que já existe.
    É o que a tarefa diária corre (pedido do Pedro, 2 dez. 2026: a final da Libertadores de 28 nov. não aparecia sozinha):
    `python3 Tools/wikipedia/harvest_finals.py --recent`. A recolha completa continua a fazer-se no Mac, sem o --recent."""
    import datetime
    y = datetime.date.today().year
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    want = {}   # título -> (competição, ano, mãos a ficar)
    for comp, phrases in COMPS.items():
        for phrase in phrases:
            for year in (y - 1, y):
                for t in (f"{year} {phrase}", f"{year - 1}–{year % 100:02d} {phrase}", f"{phrase} {year}"):
                    want.setdefault(t, (comp, str(year_of(t, phrase)), None))
            # a época que começa este ano: "2026–27 Supercoppa Italiana", jogada em dez. 2026 (23 dez. 2026: a da Lazio não entrava)
            t = f"{y}–{(y + 1) % 100:02d} {phrase}"
            want.setdefault(t, (comp, str(year_of(t, phrase)), None))
    for comp, arts in SEASON_ARTICLES.items():
        for year, (title, tail) in arts.items():
            if int(year) >= y - 1: want[title] = (comp, year, tail)
    titles = sorted(want); boxes = {}
    for i in range(0, len(titles), 20):
        batch = titles[i:i + 20]
        d = api({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "redirects": 1, "titles": "|".join(batch)})
        back = {}
        for step in ("normalized", "redirects"):
            for m in d["query"].get(step, []): back[m["to"]] = back.get(m["from"], m["from"])
        for page in d["query"].get("pages", []):
            text = (page.get("revisions") or [{}])[0].get("slots", {}).get("main", {}).get("content", "")
            if text: boxes[back.get(page["title"], page["title"])] = page_boxes(text)
        time.sleep(1.5)
    novas, mudaram = [], []
    for title, items in sorted(boxes.items()):
        comp, year, tail = want[title]
        YEAR_CONTEXT[0] = int(year) if tail else None
        ms = [m for m in (match(t) for t in items) if m]
        if tail: ms = ms[-tail:]
        # sem ficha (a final ainda não se jogou), ou o artigo dos play-offs em vez do da final ("MLS Cup 2026" antes da final): fica o que havia
        if not ms or len(ms) > 4: continue
        old = out.get(comp, {}).get(year)
        if old and old.get("title") != title and old.get("matches"): continue   # outro artigo para o mesmo ano: fica o da recolha completa
        if old != {"title": title, "matches": ms}:
            (mudaram if old else novas).append(f"{comp} {year}")
            out.setdefault(comp, {})[year] = {"title": title, "matches": ms}
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"finais recentes: {len(boxes)} artigos | novas: {novas} | atualizadas: {mudaram}")

if __name__ == "__main__" and "--recent" in sys.argv:
    recent(); sys.exit(0)

if __name__ == "__main__":
    found = discover(); tails = {}
    for comp, arts in SEASON_ARTICLES.items():
        for year, (title, tail) in arts.items(): found.setdefault(comp, {})[year] = title; tails[(comp, year)] = tail
    boxes = fetch_boxes(found); out = {}
    for comp, years in found.items():
        out[comp] = {}
        for year, title in sorted(years.items()):
            YEAR_CONTEXT[0] = int(year) if (comp, year) in tails else None
            ms = [m for m in (match(t) for t in boxes.get(title, [])) if m]
            if (comp, year) in tails:   # só a final; o estádio sem a província ("BMO Field, Toronto")
                ms = ms[-tails[(comp, year)]:]
                for m in ms: m["venue"] = ", ".join((m["venue"] or "").split(", ")[:2]) or None
            for (t, i), score in SCORE_FIX.items():
                if t == title and i < len(ms): ms[i]["score"] = score
            if ms: out[comp][year] = {"title": title, "matches": ms}
        print(f"{comp:14} {len(years):4} artigos, {len(out[comp]):4} com ficha, {sum(1 for y in out[comp].values() if any(m['goals1'] or m['goals2'] for m in y['matches'])):4} com marcadores")
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
