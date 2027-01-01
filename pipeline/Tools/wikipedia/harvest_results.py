# Competições novas cuja página da Wikipédia ainda não tem a tabela "por clube", só a lista de edições
# (Ed. | Year | Champion | Score | Runner-up | Venue). Lê o campeão de cada edição e devolve linhas no formato
# de harvest.py (clube, títulos, anos, ligação). Pedido do Pedro, 17 nov. 2026: Copa de la Liga AUF (Uruguai, desde 2026).
# Quando a página passar a ter a tabela por clube, a competição pode ir para pages_extra.json e sair daqui.
import os, re, sys
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from wp import tables, grid, fetch
from harvest_canada_old import _rows

# FIFA Intercontinental Cup (pedido do Pedro, 19 dez. 2026: faltava o título do PSG): a prova anual da FIFA desde 2024, que não é a
# antiga Taça Intercontinental de 1960–2004 (fifa-ic). A tabela "Finals" tem duas linhas de cabeçalho: Winners = Country + Club.
# Costa Rica (23 dez. 2026): a Copa de Costa Rica (desde 2013) só tem a lista de finais; a Supercopa vem da Wikipédia em espanhol
# ("es:"), que tem todas as edições (a inglesa só tem 2012 e 2021), com o campeão escrito "(Ap.) C. S. Herediano".
PAGES = {"uy-copaliga": "Copa de la Liga AUF", "fifa-intercontinental": "FIFA Intercontinental Cup",
         "cr-taca": "Costa Rican Cup", "cr-supertaca": "es:Supercopa de Costa Rica",
         # 29 dez. 2026: taças africanas só com a lista de edições (na RD Congo a tabela por clube não bate com a lista da própria página)
         "ci-taca": "Coupe de Côte d'Ivoire de football", "cg-taca": "fr:Coupe du Congo de football", "cd-taca": "Coupe du Congo (DR Congo)"}
# A lista está partida em várias tabelas; e o nome traz a cidade ("AS Vita Club (Kinshasa)").
ALL_TABLES = {"Coupe du Congo (DR Congo)"}
CITY = {"Coupe du Congo (DR Congo)", "Coupe du Congo de football"}
NOT_WON = r"TBD|TBA|to be |cancel|not (?:held|played|finished)|abandon|annul|arrêt|non jou"
# O mesmo clube com o nome da época: a própria página o diz ("DC Motema Pembe (Includes CS Imana)").
SAME = {"CS Imana": "DC Motema Pembe", "TP Englebert": "TP Mazembe", "AS Bilima": "AS Dragons", "Cara de Brazzaville": "CARA Brazzaville",
        "San Pédro": "FC San Pédro", "Mimosas": "ASEC Mimosas"}

# Só as edições desde este ano: antes de 2012 a página espanhola junta o "Campeón de Campeones" de 1976 e o "Torneo de Campeones"
# de 1979, e a inglesa dá outro (1967 e 1976); o Wikidata só tem a Supercopa (2012, 2021, 2022). Ficam de fora até as fontes concordarem.
FROM_YEAR = {"cr-supertaca": 2012}

def split_lang(title):
    return (title[3:], title[:2]) if re.match(r"[a-z]{2}:", title) else (title, "en")

def champions(title, from_year=0):
    out = []; country = {}
    title, lang = split_lang(title)
    for t in tables(title, lang):
        g = grid(t)
        if not g: continue
        head = [c["text"].strip() for c in g[0]]
        yi = next((i for i, h in enumerate(head) if re.fullmatch(r"Year|Season|Edition|Temporada|Année", h, re.I)), None)
        wi = next((i for i, h in enumerate(head) if re.fullmatch(r"Champions?|Winners?|Campeón|Vainqueur", h, re.I)), None)
        if yi is None or wi is None: continue
        ci = None
        if len(g) > 1 and head.count(head[wi]) == 2:   # "Winners" por cima de "Country" e "Club"
            under = {g[1][i]["text"].strip(): i for i, h in enumerate(head) if h == head[wi]}
            if {"Country", "Club"} <= set(under): ci, wi = under["Country"], under["Club"]
        for r in g[1:]:
            if len(r) <= max(yi, wi): continue
            y = re.search(r"\d{4}(?:–\d{2})?", r[yi]["text"])
            name = re.sub(r"\s*\(\d+\)\s*$", "", r[wi]["text"]).strip()   # "Progreso (1)" -> "Progreso"
            name = re.sub(r"^\([^()]*\)\s*", "", name)                      # "(Ap.) C. S. Herediano" -> "C. S. Herediano"
            if title in CITY: name = re.sub(r"\s*\([^()]*\)?\s*$", "", name)
            name = SAME.get(name, name)
            if y and int(y.group()[:4]) < from_year: continue
            # a ligação só serve se for um artigo da Wikipédia inglesa (cores e símbolo do clube)
            if y and name and not re.search(NOT_WON, name, re.I): out.append((y.group(), name, r[wi].get("link") if lang == "en" else None))
            if y and name and ci is not None: country[name] = r[ci]["text"].strip()
        if out and title not in ALL_TABLES: break
    rows = _rows(out)
    for r in rows: r["country"] = country.get(r["club"]) or r["country"]   # provas internacionais: o merge precisa do país do clube
    return rows

def harvest():
    """comp -> {"page", "revid", "rows"}; falha se uma página já não tem a lista de edições."""
    out = {}
    for comp, title in PAGES.items():
        rows = champions(title, FROM_YEAR.get(comp, 0))
        if not rows: raise SystemExit(f"{comp}: a página «{title}» já não tem a lista de campeões onde se esperava")
        page = fetch(*split_lang(title))
        out[comp] = {"page": page["title"], "revid": page["revid"], "rows": rows}
    return out

if __name__ == "__main__":
    import json; print(json.dumps(harvest(), ensure_ascii=False, indent=1))
