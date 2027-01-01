# Junta os títulos da Wikipédia (wikipedia_titles.json) aos dados da app.
# Nas competições que a Wikipédia cobre, o total e os anos da Wikipédia passam a valer:
# corrigem as falhas do Wikidata e os totais aproximados que existiam antes.
import json, os, re, unicodedata, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(here), "wikidata"))
from clubs_known import KNOWN

# país (como a Wikipédia o escreve na bandeira) -> (código, nome em inglês, confederação)
COUNTRIES = {
 "Portugal": ("PT", "UEFA"), "Spain": ("ES", "UEFA"), "England": ("GB-ENG", "UEFA"), "Scotland": ("GB-SCT", "UEFA"), "Italy": ("IT", "UEFA"),
 "Germany": ("DE", "UEFA"), "West Germany": ("DE", "UEFA"), "East Germany": ("DE", "UEFA"), "France": ("FR", "UEFA"), "Netherlands": ("NL", "UEFA"),
 "Belgium": ("BE", "UEFA"), "Austria": ("AT", "UEFA"), "Romania": ("RO", "UEFA"), "Turkey": ("TR", "UEFA"), "Russia": ("RU", "UEFA"),
 "Ukraine": ("UA", "UEFA"), "Sweden": ("SE", "UEFA"), "Greece": ("GR", "UEFA"), "Israel": ("IL", "UEFA"),
 "Socialist Federal Republic of Yugoslavia": ("RS", "UEFA"), "Yugoslavia": ("RS", "UEFA"), "Serbia": ("RS", "UEFA"), "Czechoslovakia": ("SK", "UEFA"),
 "Argentina": ("AR", "CONMEBOL"), "Brazil": ("BR", "CONMEBOL"), "Uruguay": ("UY", "CONMEBOL"), "Colombia": ("CO", "CONMEBOL"),
 "Ecuador": ("EC", "CONMEBOL"), "Chile": ("CL", "CONMEBOL"), "Paraguay": ("PY", "CONMEBOL"), "Peru": ("PE", "CONMEBOL"), "Mexico": ("MX", "CONCACAF"),
 "Egypt": ("EG", "CAF"), "Tunisia": ("TN", "CAF"), "Morocco": ("MA", "CAF"), "Cameroon": ("CM", "CAF"), "Algeria": ("DZ", "CAF"),
 "Democratic Republic of the Congo": ("CD", "CAF"), "Ghana": ("GH", "CAF"), "South Africa": ("ZA", "CAF"), "Ivory Coast": ("CI", "CAF"),
 "Guinea": ("GN", "CAF"), "Nigeria": ("NG", "CAF"), "Republic of the Congo": ("CG", "CAF"),
 "South Korea": ("KR", "AFC"), "Japan": ("JP", "AFC"), "Iran": ("IR", "AFC"), "China": ("CN", "AFC"), "United Arab Emirates": ("AE", "AFC"),
 "Qatar": ("QA", "AFC"), "Thailand": ("TH", "AFC"), "Australia": ("AU", "AFC"), "Saudi Arabia": ("SA", "AFC"),
 # Taça dos Campeões da CONCACAF (23 dez. 2026): vencedores de países que ainda não têm campeonato na app contam só no ranking do continente
 "United States": ("US", "CONCACAF"), "Canada": ("CA", "CONCACAF"), "Costa Rica": ("CR", "CONCACAF"), "Honduras": ("HN", "CONCACAF"),
 "Guatemala": ("GT", "CONCACAF"), "El Salvador": ("SV", "CONCACAF"), "Haiti": ("HT", "CONCACAF"), "Suriname": ("SR", "CONCACAF"),
 "Trinidad and Tobago": ("TT", "CONCACAF"),
 # Costa Rica, Indonésia, Iraque e Uzbequistão: campeonato, taça e supertaça (23 dez. 2026)
 "Indonesia": ("ID", "AFC"), "Iraq": ("IQ", "AFC"), "Uzbekistan": ("UZ", "AFC"),
 # Provas da CAF e da AFC além da principal (29 dez. 2026): países sem campeonato na app, contam só no ranking do continente
 "Kenya": ("KE", "CAF"), "Zambia": ("ZM", "CAF"), "Mali": ("ML", "CAF"), "Sudan": ("SD", "CAF"),
 "Kuwait": ("KW", "AFC"), "Jordan": ("JO", "AFC"), "Bahrain": ("BH", "AFC"), "Lebanon": ("LB", "AFC"), "Syria": ("SY", "AFC"),
 "Malaysia": ("MY", "AFC"), "Oman": ("OM", "AFC"),
}
# Casos em que a bandeira é de um país que já não existe e o clube é de outro país atual.
CLUB_COUNTRY = {"Dynamo Kyiv": "UA", "Dinamo Tbilisi": "GE", "Slovan Bratislava": "SK", "Red Star Belgrade": "RS", "1. FC Magdeburg": "DE"}
EXTRA_COUNTRIES = {"GE": "UEFA"}
# Clubes que jogam o campeonato de outro país: os canadianos da MLS continuam a ser do Canadá.
GUEST_CLUBS = {"Toronto FC": "CA", "Vancouver Whitecaps FC": "CA", "CF Montréal": "CA", "Montreal Impact": "CA"}
EXCLUDED = set()   # países a deixar de fora; a Arábia Saudita saiu a 3 out. 2026 e voltou a 23 dez. 2026 (pedidos do Pedro)
SKIP_ROWS = {"Total", "Totals"}
# Ids fixos para clubes novos cujo nome já é o id de um clube de outro país (o Al-Ahli do Qatar é "al-ahli" desde antes).
CLUB_IDS = {("Al-Ahli", "SA"): "al-ahli-sa"}
# Campeonatos jogados em duas metades de ano cuja página só dá o ano final: mostram-se como "2003–04".
END_YEAR_LEAGUES = {"pt-liga"}

# nome na Wikipédia -> nome curto que o clube já tem na app
ALIASES = {
 # Costa Rica (23 dez. 2026): a Supercopa vem da Wikipédia em espanhol, com os nomes completos
 "C. S. Herediano": "Herediano", "L. D. Alajuelense": "Alajuelense", "C. S. Cartaginés": "Cartaginés", "Deportivo Saprissa": "Saprissa",
 # Uzbequistão (23 dez. 2026): a tabela da taça dá o nome com a cidade (mesmo artigo da Wikipédia)
 "Nasaf Qarshi": "Nasaf", "Navbahor Namangan": "Navbahor", "Neftchi Farg'ona": "Neftchi",
 # supertaças (18 nov. 2026): nomes antigos do mesmo clube
 "Seongnam Ilhwa Chunma": "Seongnam FC", "Ulsan Hyundai Horang-i": "Ulsan HD", "Lekhwiya": "Al Duhail", "Artmedia Petržalka": "Petržalka",
 "Bayern Munich": "Bayern", "Inter Milan": "Inter", "Internazionale": "Inter", "Vitória de Guimarães": "Vitória SC", "Athletic Bilbao": "Athletic",
 "Zaragoza": "Real Zaragoza", "Wolverhampton Wanderers": "Wolves", "Borussia Mönchengladbach": "Mönchengladbach", "1860 Munich": "1860 München",
 "Reims": "Stade de Reims", "Steaua București": "FCSB", "Oxford University": "Oxford University A.", "1. FC Lokomotive Leipzig": "Lokomotive Leipzig",
 "Kickers Offenbach": "Offenbacher Fußball-Club Kickers 1901", "Schwarz-Weiss Essen": "Schwarz-Weiß Essen", "SpVg Blau-Weiß 90 Berlin": "SpVgg Blau-Weiß 1890 Berlin",
 "Roubaix-Tourcoing": "Club Olympique Roubaix-Tourcoing", "CA Paris": "Cercle Athlétique de Paris-Charenton", "Roubaix": "Excelsior AC Roubaix",
 "Nancy-Lorraine": "Équipe fédérale Nancy-Lorraine", "RAP": "RAP Amsterdam", "DWS": "Door Wilskracht Sterk", "Roda JC Kerkrade": "Roda JC",
 "Be Quick": "Be Quick 1887", "SC Enschede": "Sportclub Enschede", "De Volewijckers": "A.V.V. De Volewijckers", "SVV": "Schiedamse Voetbal Vereniging",
 "HFC": "Koninklijke HFC", "Haarlem": "HFC Haarlem", "Concordia": "VV Concordia", "Dock Sud": "Club Sportivo Dock Sud", "St. Andrew's": "St. Andrew's Athletic Club",
 "Sport": "Sport Recife", "CURCC / Peñarol": "Peñarol", "Al Ahly SC": "Al Ahly", "Zamalek SC": "Zamalek", "Manchester Utd": "Manchester United",
 "Quick": "Quick Den Haag", "Ismaily SC": "Ismaily", "Tersana SC": "Tersana", "Ghazl El Mahalla SC": "Ghazl El Mahalla",
 "Al Mokawloon Al Arab SC": "Al Mokawloon", "Sporting": "Sporting CP", "Ambrosiana-Inter": "Inter", "Ambrosiana": "Inter",
 "SL Benfica": "Benfica", "Madrid FC": "Real Madrid", "The Wednesday": "Sheffield Wednesday", "Atlético Paranaense": "Athletico Paranaense",
 "Olympique Lillois": "Lille", "Atlético Aviación": "Atlético Madrid", "Atlético de Madrid": "Atlético Madrid", "Athletic Club": "Athletic", "Toulouse (1937)": "Toulouse FC (1937)", "FC Groningen": "Groningen", "Hafia FC": "Hafia",
 # o mesmo clube com nomes diferentes de tabela para tabela (revisão de 8 out. 2026)
 "ES Tunis": "Espérance de Tunis", "ES Sahel": "Étoile du Sahel", "Sporting Club": "Sporting Club de Tunis",
 "US Douala": "Union Douala", "Tonnerre Kalara Club": "Tonnerre Yaoundé", "Grasshopper Club Zürich": "Grasshopper",
 "RAC Casablanca": "Racing Casablanca", "OC Khouribga": "Olympique Khouribga", "KAC Marrakesh": "KAC Marrakech", "Kawkab Marrakech": "KAC Marrakech",
 "Busan Daewoo Royals": "Busan IPark", "Kispest-Honvéd": "Budapest Honvéd", "Ebusua Dwarfs": "Mysterious Dwarfs",
 "BSK Beograd": "OFK Beograd", "Royal Thai Air Force": "Air Force United", "Wits University": "Bidvest Wits",
 "SK Admira Wien": "Admira Wien", "FC Wacker Innsbruck": "Wacker Innsbruck",
 "Los Angeles Galaxy": "LA Galaxy", "Chicago Fire": "Chicago Fire FC", "Montreal Impact": "CF Montréal",
}
# Clubes a que a Wikipédia mudou o nome na tabela por clube: ficam com o nome (e o id) que já tinham na app.
# Liga MX e Copa MX, 2 nov. 2026: os mesmos artigos e anos; no Wikidata os nomes novos são aliases do mesmo item.
RENAMED = {
 # Taças de África e da Dinamarca (29 dez. 2026): a tabela da taça e a da prova da CAF escrevem o clube de outra maneira
 "FAR Rabat": "AS FAR", "MAS Fez": "MAS Fès", "Maghreb Fes": "MAS Fès", "Maghreb Fez": "MAS Fès", "Fath Union Sport": "FUS Rabat",
 "Wydad AC Casablanca": "Wydad AC", "El Mokawloon SC": "Al Mokawloon", "Africa Sports National": "Africa Sports", "SOA": "SO de l'Armée",
 "Séwé Sports": "Séwé Sport", "Diables Noirs de Brazzaville": "CSM Diables Noirs", "AC Léopards de Dolisie": "AC Léopards",
 "Munisport Pointe-Noire": "Munisport", "CA Bizerte": "CA Bizertin", "B1903": "B 1903", "B1909": "B 1909",
 "Pumas": "Pumas UNAM", "UdeG": "Leones Negros UdeG",   # Taça dos Campeões da CONCACAF (nome curto na tabela)
           "Monarcas Morelia": "Morelia", "Real Club España": "Real España", "Tecos UAG": "Tecos",
 # o mesmo clube com outro nome no campeonato e na taça (mesmo artigo e mesmo item do Wikidata); o Pedro pediu para os juntar (2 nov. 2026)
 "Larissa": "AEL", "ASA": "AS Aviação", "Metalul Reșița": "CSM Reșița", "Progresul Oradea": "Club Atletic Oradea",
 "Artmedia Bratislava": "Petržalka", "Seinäjoen Jalkapallokerho": "SJK", "TamU": "Tampere United",
 # o campeão de 2020–21 é o NŠ Mura (fundado em 2012); a taça de 1994–95 é do NK Mura antigo, que fica clube à parte
 "Mura": "NŠ Mura",
 # o artigo "FC Ilves" passou a "Ilves (football)" e as tabelas escrevem "Ilves"; mesmo item do Wikidata (Q2608062), 9 nov. 2026
 "Ilves": "FC Ilves",
 # a tabela por clube da Taça KNVB passou a usar os nomes curtos (issue #8, 16 nov. 2026); ficam os nomes e ids que já tinham
 "HVV": "HVV Den Haag", "NAC": "NAC Breda", "VOC": "VOC Rotterdam", "VSV": "VSV Velsen",
 # o campeonato chama-lhe "Ashantigold SC 04" e a taça "Ashanti Gold": o mesmo artigo e o mesmo clube (pedido do Pedro, 25 nov. 2026)
 "Ashantigold SC 04": "Ashanti Gold"}
ALIASES.update(RENAMED)
# Nomes parecidos que são mesmo o mesmo clube ("Red Star" = "Red Star Belgrade"). Só estes se ligam
# por aproximação; qualquer outro nome parecido fica como clube à parte e vai para o relatório
# (`parecidos_recusados`), porque "US Tunis" não é o "ES Tunis" nem o "Sydney FC" os "Wanderers".
SAME_CLUB = {
 ("Red Star", "Red Star Belgrade"), ("Aris", "Aris Thessaloniki"), ("Stade Gaulois", "Stade Gaulois de Tunis"),
 ("Racing Club", "Racing Club de Tunis"), ("Avant Garde", "Avant Garde de Tunis"), ("Hradec Králové", "Spartak Hradec Králové"),
 ("Atletik-Slava 23", "AS-23"), ("Accra Hearts of Oak", "Hearts of Oak"), ("Great Olympics", "Accra Great Olympics"),
 ("Sekondi Eleven Wise", "Eleven Wise"), ("Atlético Zamora", "Zamora"), ("Jugoslavija", "Jugoslavija Beograd"),
 ("Ankaragücü", "MKE Ankaragücü"), ("Shooting Stars (Ibadan)", "Shooting Stars"), ("Dolphins FC (Port-Harcourt)", "Dolphins"),
 ("Iwuanyanwu Nationale/Heartland", "Heartland F.C."),
 # Taça KNVB (issue #8): "Sparta" fica no Sparta Rotterdam só nos Países Baixos; o Sparta da Noruega continua à parte
 ("Sparta", "Sparta Rotterdam"),
}
# Clubes austríacos que ganharam provas alemãs entre 1938 e 1943: são o mesmo clube, não um clube alemão.
FOREIGN_WINNERS = {"Rapid Wien", "First Vienna"}
# Cores, padrão e iniciais de clubes que só vêm da Wikipédia (nome curto -> iniciais, cor 1, cor 2, padrão).
EXTRA_KNOWN = {
 # Costa Rica, Indonésia, Iraque e Uzbequistão (23 dez. 2026)
 "Saprissa": ("SAP", "#5B1F69", "#FFFFFF", "plain"), "Alajuelense": ("LDA", "#E2001A", "#111111", "stripes"), "Herediano": ("HER", "#FFD100", "#E2001A", "stripes"),
 "Cartaginés": ("CSC", "#0A2D6E", "#FFFFFF", "plain"),
 "Persib": ("PSB", "#0D2D8B", "#FFFFFF", "plain"), "Persija": ("PSJ", "#F58113", "#E2001A", "plain"), "Persipura": ("PSP", "#E2001A", "#111111", "plain"),
 "Persebaya": ("PSY", "#00843D", "#FFFFFF", "plain"), "Persik": ("PSK", "#5F2C83", "#FFFFFF", "plain"), "Persibo Bojonegoro": ("PSO", "#F58113", "#111111", "plain"),
 "Al-Zawraa": ("ZAW", "#FFFFFF", "#00843D", "plain"), "Al-Shorta": ("SHO", "#00843D", "#FFFFFF", "plain"), "Al-Quwa Al-Jawiya": ("QWJ", "#0A5EB0", "#FFFFFF", "plain"),
 "Al-Talaba": ("TAL", "#FFD100", "#111111", "plain"),
 "Pakhtakor": ("PAK", "#00843D", "#FFFFFF", "plain"), "Bunyodkor": ("BUN", "#0A2240", "#FFD100", "plain"),
 # Arábia Saudita (23 dez. 2026): "nome|país", porque há clubes com o mesmo nome noutros países (Al-Ahli do Qatar)
 "Al-Hilal|SA": ("HIL", "#0050A0", "#FFFFFF", "plain"), "Al-Nassr|SA": ("NAS", "#FFD100", "#0A2D6E", "plain"), "Al-Ittihad|SA": ("ITT", "#FFD100", "#111111", "stripes"),
 "Al-Ahli|SA": ("AHL", "#00843D", "#FFFFFF", "plain"),
 "Rangers": ("RAN", "#1B458F", "#FFFFFF", "plain"), "Aberdeen": ("ABE", "#E2001A", "#FFFFFF", "plain"), "Anderlecht": ("AND", "#51318F", "#FFFFFF", "plain"),
 "KV Mechelen": ("KVM", "#FFD100", "#E2001A", "stripes"), "Galatasaray": ("GAL", "#A90432", "#FDB912", "halves"), "CSKA Moscow": ("CSK", "#E2001A", "#0A3F86", "halves"),
 "Zenit Saint Petersburg": ("ZEN", "#0098D4", "#FFFFFF", "plain"), "Shakhtar Donetsk": ("SHA", "#F58113", "#111111", "stripes"), "Dynamo Kyiv": ("DYK", "#FFFFFF", "#0A5EB0", "plain"),
 "IFK Göteborg": ("IFK", "#0A5EB0", "#FFFFFF", "stripes"), "Olympiacos": ("OLY", "#E2001A", "#FFFFFF", "stripes"), "Slovan Bratislava": ("SLO", "#6CABDD", "#FFFFFF", "plain"),
 "Dinamo Tbilisi": ("DTB", "#0A3F86", "#FFFFFF", "plain"), "1. FC Magdeburg": ("FCM", "#0A5EB0", "#FFFFFF", "plain"),
 "Cagliari": ("CAG", "#A21C26", "#1A2F48", "halves"), "Hellas Verona": ("VER", "#FFD100", "#0A3F86", "plain"), "Pro Vercelli": ("PRO", "#FFFFFF", "#111111", "plain"),
 "Casale": ("CAS", "#111111", "#FFFFFF", "plain"), "Novese": ("NOV", "#6CABDD", "#FFFFFF", "plain"),
 "Vitesse": ("VIT", "#FFD100", "#111111", "stripes"), "Heerenveen": ("HEE", "#0A5EB0", "#FFFFFF", "stripes"), "Groningen": ("GRO", "#00843D", "#FFFFFF", "stripes"),
 "PEC Zwolle": ("PEC", "#0A5EB0", "#FFFFFF", "plain"), "Venlo": ("VVV", "#FFD100", "#111111", "plain"),
 "Birmingham City": ("BIR", "#0A3F86", "#FFFFFF", "plain"), "Queens Park Rangers": ("QPR", "#1D5BA4", "#FFFFFF", "hoops"), "Stoke City": ("STK", "#E03A3E", "#FFFFFF", "stripes"),
 "Luton Town": ("LUT", "#F78F1E", "#0A2240", "plain"), "Swindon Town": ("SWI", "#E2001A", "#FFFFFF", "plain"), "Oxford United": ("OXU", "#FFD100", "#0A2240", "plain"),
 "Swansea City": ("SWA", "#FFFFFF", "#111111", "plain"),
 "San Lorenzo": ("SLO", "#0A3F86", "#E2001A", "stripes"), "Gimnasia y Esgrima": ("GEL", "#FFFFFF", "#0A3F86", "band"), "Platense": ("PLA", "#FFFFFF", "#5B3A29", "band"),
 "Belgrano": ("BEL", "#6CABDD", "#FFFFFF", "plain"), "Chacarita Juniors": ("CHA", "#E2001A", "#111111", "stripes"), "Arsenal": ("ARS", "#6CABDD", "#E2001A", "sash"),
 "Defensa y Justicia": ("DYJ", "#FFD100", "#00843D", "plain"), "Criciúma": ("CRI", "#FFD100", "#111111", "plain"), "Juventude": ("JUV", "#00843D", "#FFFFFF", "stripes"),
 "Chapecoense": ("CHA", "#00843D", "#FFFFFF", "plain"), "Defensor Sporting": ("DEF", "#5F2C83", "#FFFFFF", "plain"), "Danubio": ("DAN", "#FFFFFF", "#111111", "sash"),
 "Montevideo Wanderers": ("WAN", "#111111", "#FFFFFF", "stripes"), "River Plate FC": ("RPL", "#E2001A", "#FFFFFF", "stripes"), "Liverpool": ("LIV", "#111111", "#0A5EB0", "stripes"),
 "Colo-Colo": ("COL", "#FFFFFF", "#111111", "plain"), "Universidad de Chile": ("UCH", "#0A3F86", "#E2001A", "plain"), "Independiente del Valle": ("IDV", "#111111", "#0A5EB0", "stripes"),
 "Cienciano": ("CIE", "#E2001A", "#FFFFFF", "plain"), "Santa Fe": ("SFE", "#E2001A", "#FFFFFF", "plain"), "Pachuca": ("PAC", "#0A3F86", "#FFFFFF", "stripes"),
 "Zamalek": ("ZAM", "#FFFFFF", "#E2001A", "band"), "Ismaily": ("ISM", "#FFD100", "#0A5EB0", "plain"), "TP Mazembe": ("TPM", "#111111", "#FFFFFF", "stripes"),
 "Espérance de Tunis": ("EST", "#E2001A", "#FFD100", "stripes"), "Wydad AC": ("WAC", "#E2001A", "#FFFFFF", "plain"), "Raja CA": ("RCA", "#00843D", "#FFFFFF", "plain"),
 "Mamelodi Sundowns": ("SUN", "#FFD100", "#0A5EB0", "plain"), "Orlando Pirates": ("ORL", "#111111", "#FFFFFF", "plain"), "JS Kabylie": ("JSK", "#FFD100", "#00843D", "plain"),
 "Urawa Red Diamonds": ("URA", "#E2001A", "#111111", "plain"), "Kashima Antlers": ("KAS", "#B8193F", "#0A2240", "plain"), "Pohang Steelers": ("POH", "#E2001A", "#111111", "hoops"),
 "Jeonbuk Hyundai Motors": ("JEO", "#00843D", "#FFD100", "plain"), "Ulsan HD": ("ULS", "#0A5EB0", "#FFD100", "plain"), "Esteghlal": ("EST", "#0A5EB0", "#FFFFFF", "plain"),
 "Al Ain": ("AIN", "#5F2C83", "#FFFFFF", "plain"), "Al-Sadd": ("SAD", "#FFFFFF", "#111111", "plain"), "Guangzhou": ("GUA", "#E2001A", "#FFD100", "plain"),
 "Maccabi Tel Aviv": ("MTA", "#FFD100", "#0A5EB0", "plain"), "Hapoel Tel Aviv": ("HTA", "#E2001A", "#FFFFFF", "plain"), "Gamba Osaka": ("GAM", "#0A3F86", "#111111", "stripes"),
 "Western Sydney Wanderers": ("WSW", "#E2001A", "#111111", "hoops"),
 # Polónia (o Pedro reparou a 9 out. 2026 que estavam todos iguais)
 "Legia Warsaw": ("LEG", "#FFFFFF", "#00843D", "plain"), "Górnik Zabrze": ("GZA", "#FFFFFF", "#0A5EB0", "plain"), "Ruch Chorzów": ("RCH", "#0A5EB0", "#FFFFFF", "plain"),
 "Wisła Kraków": ("WIS", "#E2001A", "#0A5EB0", "plain"), "Lech Poznań": ("LPO", "#0A5EB0", "#FFFFFF", "plain"), "Cracovia": ("CRA", "#FFFFFF", "#E2001A", "stripes"),
 "Widzew Łódź": ("WID", "#E2001A", "#FFFFFF", "plain"), "ŁKS Łódź": ("ŁKS", "#FFFFFF", "#E2001A", "plain"), "Śląsk Wrocław": ("ŚLĄ", "#00843D", "#FFFFFF", "plain"),
 "Polonia Warsaw": ("POL", "#111111", "#FFFFFF", "plain"), "Zagłębie Lubin": ("ZAG", "#F58113", "#FFFFFF", "plain"), "Jagiellonia Białystok": ("JAG", "#FFD100", "#E2001A", "stripes"),
 "Lechia Gdańsk": ("LGD", "#00843D", "#FFFFFF", "hoops"), "Raków Częstochowa": ("RAK", "#E2001A", "#0A5EB0", "plain"), "Arka Gdynia": ("ARK", "#FFD100", "#0A5EB0", "plain"),
 "Warta Poznań": ("WAR", "#00843D", "#FFFFFF", "plain"), "Piast Gliwice": ("PIA", "#0A5EB0", "#E2001A", "plain"),
 "NŠ Mura": ("MUR", "#111111", "#FFFFFF", "plain"),
}
# Cores do equipamento lidas das fichas da Wikipédia (harvest_colors.py): artigo -> [cor 1, cor 2, padrão].
_colors = os.path.join(here, "club_colors.json")
COLORS = json.load(open(_colors)) if os.path.exists(_colors) else {}
NEUTRAL = ["#1B3FC2", "#C8D2E8"]

def norm(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(fc|cf|ac|sc|afc|club|football|futebol|clube|de|sv|fk|as|ss|us|cd|ca|sk|1\.)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

STOP = set("fc cf sc ac as afc rsc rfc kv krc kaa ksc ksv ksk kfc kvc sk fk nk hnk gnk sv bk ff if ik is aif cd ca cs csd club clube de del do da la el le the team".split())
def core(s):
    """Palavras que identificam o clube, sem prefixos como FC, RSC, KV ou letras soltas."""
    t = [w for w in norm(s).split() if len(w) > 1 and w not in STOP]
    return frozenset(t or norm(s).split())

def fuzzy(name, candidates):
    """O clube do mesmo país cujo nome é o mesmo a menos de prefixos ("RSC Anderlecht" = "Anderlecht"),
    ou que contém/está contido no nome ("Dinamo" = "Dinamo Zagreb"), se houver só um candidato."""
    want = core(name)
    same = [c for c in candidates if want in (core(c["shortName"]), core(c["name"]))]
    if len(same) == 1: return same[0]
    if same: return None
    near = [c for c in candidates if any(want < k or k < want for k in (core(c["shortName"]), core(c["name"])))]
    return near[0] if len(near) == 1 else None

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()).strip("-")

def end_year(label):
    m = re.match(r"(\d{4})(?:\s*[–-]\s*(\d{2,4}))?", label)
    if not m: return None
    a = int(m.group(1))
    if not m.group(2): return a
    b = m.group(2)
    return int(b) if len(b) == 4 else (a // 100) * 100 + int(b) + (100 if int(b) < a % 100 else 0)

def merge(clubs, comps, honours, countries):
    """clubs: id -> clube; comps: id -> competição; honours: (clube, comp) -> linha; countries: código -> confederação."""
    wiki = json.load(open(os.path.join(here, "wikipedia_titles.json")))
    known_by_name = {norm(v[0]): v for v in KNOWN.values()}
    report = {"novos": [], "sem_pais": [], "excluidos": [], "retirados": [], "aproximados": [], "parecidos_recusados": [], "somados": []}
    for comp_id, page in wiki.items():
        comp = comps.get(comp_id)
        if comp is None: continue
        index = {}
        for c in clubs.values():
            for n in (c["shortName"], c["name"]): index.setdefault(norm(n), []).append(c)
        seen = set(); before = set(clubs)
        for row in page["rows"]:
            name = re.sub(r"\s*\[\w+\]$", "", row["club"]).strip()
            if name in SKIP_ROWS: continue
            if comp["level"] == "domestic": code = GUEST_CLUBS.get(name, comp["country"])
            else:
                code = CLUB_COUNTRY.get(name) or COUNTRIES.get(row["country"] or "", (None,))[0]
            if code is None: report["sem_pais"].append(f"{name} ({comp_id})"); continue
            if code in EXCLUDED: report["excluidos"].append(f"{name} ({comp_id})"); continue
            countries.setdefault(code, EXTRA_COUNTRIES.get(code) or next((v[1] for v in COUNTRIES.values() if v[0] == code), None))
            target = norm(ALIASES.get(name, name))
            found = index.get(target, [])
            match = [c for c in found if (c["country"] == code or name in FOREIGN_WINNERS) and (c["id"], comp_id) not in seen]
            match.sort(key=lambda c: norm(c["shortName"]) != target)   # o nome curto igual ganha ao nome completo
            # segunda linha do mesmo clube na mesma tabela ("Steaua București" e "FCSB"): soma-se à primeira
            again = next((c for c in found if c["country"] == code and (c["id"], comp_id) in seen), None) if not match else None
            if again:
                h = honours[(again["id"], comp_id)]; more = [re.sub(r"\s*[–-]\s*", "–", y) for y in row["years"]]
                h["count"] += row["titles"]
                if "seasons" in h and len(more) == row["titles"]: h["seasons"] = sorted(h["seasons"] + more, key=lambda y: end_year(y) or 0)
                else: h.pop("seasons", None)
                h.pop("finals", None); report["somados"].append(f"{name} + {again['shortName']} ({comp_id})"); continue
            if not match and row.get("link"):
                # o mesmo artigo da Wikipédia que um clube já existente ("Union SG" = "Union Saint-Gilloise", 18 nov. 2026)
                by_link = [c for c in clubs.values() if c.get("_wiki") == row["link"] and c["country"] == code
                           and c["id"] in before and (c["id"], comp_id) not in seen]
                if len(by_link) == 1:
                    match = by_link; report["aproximados"].append(f"{name} -> {by_link[0]['shortName']} ({comp_id}, mesmo artigo)")
            if not match:
                # só contra clubes que já existiam antes desta competição e ainda não usados nela,
                # para dois clubes da mesma tabela (Club Brugge e Cercle Brugge) nunca se fundirem
                near = fuzzy(ALIASES.get(name, name), [c for c in clubs.values() if c["country"] == code
                                                       and c["id"] in before and (c["id"], comp_id) not in seen])
                if near:
                    exact = core(ALIASES.get(name, name)) in (core(near["shortName"]), core(near["name"]))
                    if exact or (name, near["shortName"]) in SAME_CLUB:
                        match = [near]
                        report["aproximados"].append(f"{name} -> {near['shortName']} ({comp_id})")
                    else: report["parecidos_recusados"].append(f"{name} -/-> {near['shortName']} ({comp_id})")
            if match: club = match[0]
            else:
                short = ALIASES.get(name, name)
                k = known_by_name.get(target)
                if k: short, abbr, c1, c2, kit = k
                elif f"{short}|{code}" in EXTRA_KNOWN: abbr, c1, c2, kit = EXTRA_KNOWN[f"{short}|{code}"]
                elif short in EXTRA_KNOWN: abbr, c1, c2, kit = EXTRA_KNOWN[short]
                elif row.get("link") in COLORS: abbr = re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", short)[:3].upper(); c1, c2, kit = COLORS[row["link"]]
                else: abbr, c1, c2, kit = re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", short)[:3].upper(), *NEUTRAL, "plain"
                cid = CLUB_IDS.get((short, code)) or slug(short)
                if cid in clubs: cid = f"{cid}-{code.lower()}"
                club = {"id": cid, "name": short if name in RENAMED else name, "shortName": short, "country": code, "colors": [c1, c2], "kit": kit, "abbreviation": abbr}
                clubs[cid] = club; index.setdefault(target, []).append(club); report["novos"].append(f"{short} ({code})")
            if club["colors"] == NEUTRAL and row.get("link") in COLORS:   # clube que já existia sem cores
                c1, c2, kit = COLORS[row["link"]]; club["colors"] = [c1, c2]; club["kit"] = kit
            if row.get("link"): club.setdefault("_wiki", row["link"])   # artigo do clube, para o reconhecer nas finais
            key = (club["id"], comp_id); seen.add(key)
            h = honours.setdefault(key, {"club": club["id"], "competition": comp_id})
            h["count"] = row["titles"]
            years = [re.sub(r"\s*[–-]\s*", "–", y) for y in row["years"]]
            if comp_id in END_YEAR_LEAGUES:   # a página dá o ano em que a época acaba
                years = [f"{int(y) - 1}–{int(y) % 100:02d}" if re.fullmatch(r"\d{4}", y) else y for y in years]
            if years: h["seasons"] = years
            elif len(h.get("seasons", [])) != row["titles"]: h.pop("seasons", None)
            if "finals" in h:
                if years:
                    ends = {end_year(y) for y in years}
                    h["finals"] = [f for f in h["finals"] if end_year(f["season"]) in ends]
                if len(h["finals"]) > row["titles"] or not h["finals"]: h.pop("finals")
        for key in [k for k in honours if k[1] == comp_id and k not in seen]:
            report["retirados"].append(f"{clubs[key[0]]['shortName']} ({comp_id})"); del honours[key]
    sources = {c: {"page": p["page"], "revid": p["revid"]} for c, p in wiki.items()}
    return report, sources

def apply_managers(clubs, comps, honours, report):
    """Treinador campeão de cada época (só campeonatos): fica em "coaches", época -> nome. O conversor chama-a outra vez depois de
    finals_merge, porque alguns campeonatos (Escócia, Croácia, Rússia, MLS…) só recebem as épocas aí."""
    managers = json.load(open(os.path.join(here, "wikipedia_managers.json")))
    report["treinadores"] = {}; report["treinadores_sem_epoca"] = []
    for comp_id, page in managers.items():
        comp = comps.get(comp_id); n = 0
        if comp is None: continue
        by_club = {}
        for c in clubs.values():
            if c["country"] == comp["country"]:
                for nm in (c["shortName"], c["name"]): by_club.setdefault(norm(nm), c)
        by_article = {norm(c["_wiki"]): c for c in clubs.values() if c.get("_wiki") and c["country"] == comp["country"]}
        for row in page["rows"]:
            # Pelo artigo do clube (as tabelas da Wikipédia em espanhol dão "Club Brujas"), senão pelo nome.
            club = by_article.get(norm(row.get("en", ""))) or by_club.get(norm(ALIASES.get(row["club"], row["club"])))
            h = honours.get((club["id"], comp_id)) if club else None
            start = row["season"][:4]
            have = (h or {}).get("seasons", [])
            # A época exata primeiro ("2024 Apertura" no México, "1991" para o Clausura 1990–91), depois a regra antiga.
            exact = [row["season"]] + ([f"{row['season']} {t}" for t in re.findall(r"Apertura|Clausura|Verano|Invierno", row.get("tournament", ""))])
            label = next((x for x in exact if x in have), None) or next((x for x in have if x[:4] == start
                          or (len(x) == 4 and "–" in row["season"] and int(x) == int(start) + 1)), None)
            if label is None: report["treinadores_sem_epoca"].append(f"{comp_id} {row['season']} {row['club']}"); continue
            h.setdefault("coaches", {})[label] = row["manager"]; n += 1
        report["treinadores"][comp_id] = f"{n} de {len(page['rows'])}"
    # Épocas que a lista de treinadores ainda não tem (o título acaba de ser ganho): o treinador do artigo da época, lido por
    # harvest_latest_coaches.py. A lista, quando já o tem, ganha sempre.
    path = os.path.join(here, "latest_coaches.json")
    report["treinadores_do_artigo"] = []
    for comp_id, seasons in (json.load(open(path)) if os.path.exists(path) else {}).items():
        for label, row in seasons.items():
            h = honours.get((row["club"], comp_id))
            if h is None or label not in h.get("seasons", []) or label in h.get("coaches", {}): continue
            h.setdefault("coaches", {})[label] = row["coach"]
            report["treinadores_do_artigo"].append(f"{comp_id} {label} {row['club']}: {row['coach']}")
