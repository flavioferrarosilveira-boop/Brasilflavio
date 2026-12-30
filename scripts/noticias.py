"""Notícias de economia dos últimos 30 dias, só de órgãos públicos → data/noticias.json.
Guarda título, data, fonte e endereço; o texto fica no site de quem publicou."""
import html, re, time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from comum import BRT, agora, baixar, baixar_json, gravar, ler

DIAS = 30
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".replace("ç", "c").split()
SITES = {"Agência Brasil": "https://agenciabrasil.ebc.com.br/", "Banco Central": "https://www.bcb.gov.br/", "IBGE": "https://agenciadenoticias.ibge.gov.br/",
         "Ministério do Desenvolvimento e Indústria": "https://www.gov.br/mdic/", "Câmara dos Deputados": "https://www.camara.leg.br/", "Senado Federal": "https://www12.senado.leg.br/"}
# a primeira regra que combina decide o assunto; sem assunto econômico, a notícia fica de fora
TEMAS = [("Bolsa e dólar", r"d[óo]lar|\bbolsa(?! fam)(?!s)|ibovespa|c[âa]mbio\b|cota[çc][ãa]o de moedas"), ("Preços e inflação", r"infla[çc]|ipca|igp-m|inpc|pre[çc]os?\b|cesta b|gasolina|diesel|conta de luz|bandeira tarif|custos? da constru"),
         ("Emprego e renda", r"empreg[ao]|desemprego|desocupa|sal[áa]rio|sal[áa]rial|trabalhador|\btrabalho\b|caged|fgts|\brenda\b|\binss\b|aposentad|\bmei\b|13º|d[ée]cimo terceiro|escala [56]x|jornada|bolsa fam|abono"),
         ("Juros, bancos e Pix", r"\bjuros|selic|copom|\bpix\b|cr[ée]dito|\bbancos?\b|banc[áa]ri|\bbc\b|\bcmn\b|\bbrb\b|empr[ée]stimo|poupan[çc]|open finance|consignado|\blc[ia]\b|ativos virtuais|tokeniz|endivid|desenrola|sistema financeiro|fintech|\bcaixa\b"),
         ("Comércio exterior", r"exporta|importa[çcd]|importados|balan[çc]a|com[ée]rcio (ext|entre|com )|tarifa[çs]|mercosul|uni[ãa]o europeia|antidumping|setor externo|contas externas|comex|zona franca|livre com[ée]rcio"),
         ("Impostos e contas públicas", r"impost|tribut|\bir\b|receita(s)?\b|fiscal|fiscais|or[çc]ament|\bldo\b|d[ií]vida|tesouro|arrecada|isen[çc]|contas (p[úu]blicas|de 20)|gasto|\bibs\b|\bcbs\b|cnpj|precat|super[áa]vit|d[ée]ficit|arcabou|simples\b|equipe econ|ministro da fazenda|ministro .*trabuco|teto|pauta-bomba|pautas-bomba"),
         ("Produção e empresas", r"\bpib\b|ind[úu]stri|\bagro|\bsafra|\bservi[çc]os\b|varejo|\bcom[ée]rcio\b|vendas|petr[óo]leo|petrobras|\benergia|empresas?\b|empreended|constru[çc][ãa]o civil|\babate|turis(mo|tas)|investiment|produ[çc][ãa]o|leil[ãa]o|leil[õo]es|setor a[ée]reo|minera[çl]|\bportos?\b|rodovias?\b|infraestrutura|concorr[êe]ncia|economia\b|econ[ôo]mic")]
FORA = re.compile(r"^([áa]udio|v[íi]deo)|agenda semanal|mega-sena|loteria|lotof[áa]cil|sorteio|sorteia|workshop|semin[áa]rio|webin[áa]r|concurso|edital|subportal|identidade visual|ambiente beta|homologa[çc][ãa]o|participa d|palestra|"
                  r"audi[êe]ncia p[úu]blica|consulta p[úu]blica|orienta[çc][õo]es sobre|disponibiliza|padroniza|manual|curso\b|capacita|servidor(es)?\b|corregedoria|museu|imprensa$|alfandeg|aduaneir[ao] apreend|apreend|opera[çc][ãa]o", re.I)


def tema(t):
    return next((n for n, r in TEMAS if re.search(r, t, re.I)), None)


def limpo(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", html.unescape(t or ""))).replace("\u200b", "")).strip()


def rss(texto):
    """[(título, endereço, data)] de RSS 2.0, RSS 1.0 ou Atom."""
    if "<!DOCTYPE" in texto[:2000].upper() or "<!ENTITY" in texto.upper():
        raise RuntimeError("arquivo de notícias em formato inesperado")
    nome, saida = lambda e: e.tag.split("}")[-1], []
    for i in ET.fromstring(texto.lstrip("\ufeff").strip().encode()).iter():
        if nome(i) not in ("item", "entry"):
            continue
        c = {}
        for e in i:
            c.setdefault(nome(e), e.get("href") if nome(e) == "link" and e.get("href") else e.text)
        saida.append((limpo(c.get("title")), (c.get("link") or "").strip(), quando(c.get("pubDate") or c.get("date") or c.get("updated"))))
    return saida


def quando(t):
    t = (t or "").strip()
    try:
        d = parsedate_to_datetime(t) if re.match(r"[A-Z][a-z]{2},", t) else datetime.fromisoformat(t.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    return (d if d.tzinfo else d.replace(tzinfo=BRT)).astimezone(BRT)


def local(t, forma):
    return datetime.strptime(t, forma).replace(tzinfo=BRT)


def agencia_brasil(desde, conhecidos):
    """Páginas da editoria Economia, até passar do limite ou encontrar uma página inteira já guardada."""
    saida = rss(baixar("https://agenciabrasil.ebc.com.br/rss/economia/feed.xml"))  # os destaques só saem aqui
    for p in range(40):
        t = baixar(f"https://agenciabrasil.ebc.com.br/economia?page={p}")
        l = re.findall(r'<a href="(/[\w-]+/noticia/[^"]+)" class="titulo-noticia">(.*?)</a>.*?<span class="data">\D*?(\d\d/\d\d/\d{4}) - (\d\d:\d\d)', t, re.S)
        novos = [(limpo(n), "https://agenciabrasil.ebc.com.br" + u, local(f"{d} {h}", "%d/%m/%Y %H:%M")) for u, n, d, h in l]
        if not novos:
            if p == 0:
                raise RuntimeError("a página de economia mudou de formato")
            break
        saida += novos
        if min(x[2] for x in novos) < desde or all(x[1] in conhecidos for x in novos):
            break
        time.sleep(1)
    return saida


def mdic(desde, _):
    saida, erro = [], None
    for ano, mes in sorted({(d.year, d.month) for d in (desde, agora())}, reverse=True):
        try:
            saida += rss(baixar(f"https://www.gov.br/mdic/pt-br/assuntos/noticias/{ano}/{MESES[mes - 1]}/RSS"))
        except RuntimeError as e:
            erro = e
    if not saida:
        raise RuntimeError(f"{erro}")
    return saida


def banco_central(desde, _):
    return [(n, re.sub(r"(?<!:)//", "/", u), d) for a in sorted({desde.year, agora().year}) for f in ("notasImprensa", "noticias") for n, u, d in rss(baixar(f"https://www.bcb.gov.br/api/feed/sitebcb/sitefeeds/{f}?ano={a}"))]


def ibge(desde, _):
    l = baixar_json("https://servicodados.ibge.gov.br/api/v3/noticias/?tipo=noticia&qtd=80")["items"]
    # as datas da tarde vêm em relógio de 12 horas; só o dia é confiável
    return [(limpo(x["titulo"]), x["link"].replace("http://", "https://"), local(x["data_publicacao"][:10], "%d/%m/%Y")) for x in l]


FONTES = [("Agência Brasil", agencia_brasil), ("Banco Central", banco_central), ("IBGE", ibge), ("Ministério do Desenvolvimento e Indústria", mdic),
          ("Câmara dos Deputados", lambda *_: rss(baixar("https://www.camara.leg.br/noticias/rss/dinamico/ECONOMIA"))),
          ("Senado Federal", lambda *_: rss(baixar("https://www12.senado.leg.br/noticias/feed/todasnoticias/RSS")))]


def juntar(guardadas, novas, hoje):
    """Uma lista só, sem repetição, da mais nova para a mais antiga e com no máximo 30 dias."""
    desde, por_url, titulos, saida = hoje - timedelta(days=DIAS), {x["url"]: x for x in guardadas}, set(), []
    por_url |= {x["url"]: x for x in novas}
    for x in sorted(por_url.values(), key=lambda x: (x["data"], x["titulo"]), reverse=True):
        d, chave = quando(x["data"]), (x["fonte"], x["titulo"].lower())
        if d.date() < desde.date() or d > hoje + timedelta(days=1) or chave in titulos or not x["url"].startswith(SITES.get(x["fonte"], "-")):
            continue
        titulos.add(chave)
        saida.append(x)
    return saida


def coletar(status):
    r, hoje = ler("noticias.json") or {}, agora()
    lista, desde = r.get("lista", []), hoje - timedelta(days=DIAS)
    for fonte, f in FONTES:
        try:
            novas, lidas = [], f(desde, {x["url"] for x in lista})
            if not lidas:
                raise RuntimeError("nenhuma notícia lida")
            for titulo, url, data in lidas:
                t = tema(titulo) or ("Juros, bancos e Pix" if fonte == "Banco Central" else None)
                if titulo and data and url.startswith(SITES[fonte]) and not FORA.search(titulo) and t:
                    novas.append({"titulo": titulo[:220], "url": url, "data": data.isoformat(timespec="minutes"), "fonte": fonte, "tema": t})
            lista = juntar(lista, novas, hoje)
            status(f"Notícias: {fonte}", True, f"{sum(x['fonte'] == fonte for x in lista)} nos últimos {DIAS} dias")
        except Exception as e:  # noqa: BLE001
            status(f"Notícias: {fonte}", False, str(e) or repr(e))
    r = {"gerado_em": hoje.isoformat(timespec="minutes"), "dias": DIAS, "lista": [x for x in juntar(lista, [], hoje) if not FORA.search(x["titulo"])]}
    gravar("noticias.json", r)
