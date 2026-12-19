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
PAGES = {"uy-copaliga": "Copa de la Liga AUF", "fifa-intercontinental": "FIFA Intercontinental Cup"}

def champions(title):
    out = []; country = {}
    for t in tables(title):
        g = grid(t)
        if not g: continue
        head = [c["text"].strip() for c in g[0]]
        yi = next((i for i, h in enumerate(head) if re.fullmatch(r"Year|Season|Edition", h, re.I)), None)
        wi = next((i for i, h in enumerate(head) if re.fullmatch(r"Champions?|Winners?", h, re.I)), None)
        if yi is None or wi is None: continue
        ci = None
        if len(g) > 1 and head.count(head[wi]) == 2:   # "Winners" por cima de "Country" e "Club"
            under = {g[1][i]["text"].strip(): i for i, h in enumerate(head) if h == head[wi]}
            if {"Country", "Club"} <= set(under): ci, wi = under["Country"], under["Club"]
        for r in g[1:]:
            if len(r) <= max(yi, wi): continue
            y = re.search(r"\d{4}(?:–\d{2})?", r[yi]["text"])
            name = re.sub(r"\s*\(\d+\)\s*$", "", r[wi]["text"]).strip()   # "Progreso (1)" -> "Progreso"
            if y and name and not re.search(r"TBD|TBA|to be ", name, re.I): out.append((y.group(), name, r[wi].get("link")))
            if y and name and ci is not None: country[name] = r[ci]["text"].strip()
        if out: break
    rows = _rows(out)
    for r in rows: r["country"] = country.get(r["club"]) or r["country"]   # provas internacionais: o merge precisa do país do clube
    return rows

def harvest():
    """comp -> {"page", "revid", "rows"}; falha se uma página já não tem a lista de edições."""
    out = {}
    for comp, title in PAGES.items():
        rows = champions(title)
        if not rows: raise SystemExit(f"{comp}: a página «{title}» já não tem a lista de campeões onde se esperava")
        page = fetch(title)
        out[comp] = {"page": page["title"], "revid": page["revid"], "rows": rows}
    return out

if __name__ == "__main__":
    import json; print(json.dumps(harvest(), ensure_ascii=False, indent=1))
