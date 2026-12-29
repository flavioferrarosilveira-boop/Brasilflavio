"""Leitor do banco do Sinesp (Ministério da Justiça): planilha de 750 mil linhas, lida em pedaços para caber na memória."""
import html
import re
import zipfile
from datetime import date, timedelta

CEL = re.compile(r'<c r="([A-Z]+)\d+"([^>]*)>(?:<is><t[^>]*>([^<]*)</t></is>|(?:<f>[^<]*</f>)?<v>([^<]*)</v>)')
VAZIOS = ("", "0", None)


def textos(z):
    """Tabela de textos repetidos, usada só em alguns anos."""
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    t = z.read("xl/sharedStrings.xml").decode("utf-8")
    return [html.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", s))) for s in re.findall(r"<si>(.*?)</si>", t, re.S)]


def linhas(arquivo):
    with zipfile.ZipFile(arquivo) as z:
        rep, resto, cab = textos(z), "", None
        with z.open("xl/worksheets/sheet1.xml") as f:
            import codecs
            dec = codecs.getincrementaldecoder("utf-8")()
            while True:
                b = f.read(1 << 22)
                partes = (resto + dec.decode(b, not b)).split("</row>")
                resto = partes.pop()
                for p in partes:
                    r = {}
                    for col, atr, txt, v in CEL.findall(p):
                        r[col] = rep[int(v)] if 't="s"' in atr else html.unescape(txt) if txt else v
                    if cab is None:
                        cab = {c: n for c, n in r.items()}
                    elif r:
                        yield {cab[c]: v for c, v in r.items() if c in cab}
                if not b:
                    return


def mes(v):
    if "-" in v:
        return v[:7]
    return (date(1899, 12, 30) + timedelta(days=int(float(v)))).isoformat()[:7]


def somar(arquivo):
    """{evento: {uf: {mês: [vítimas, ocorrências, peso]}}} e as mortes por cidade {(uf, cidade): {mês: vítimas}}."""
    r, cidade, meses = {}, {}, {}
    for x in linhas(arquivo):
        vals = [x.get("total_vitima"), x.get("total"), x.get("total_peso")]
        d = x["data_referencia"]
        m = meses.get(d) or meses.setdefault(d, mes(d))
        q = r.setdefault(x["evento"], {}).setdefault(x["uf"], {}).setdefault(m, [0, 0, 0])
        for i, v in enumerate(vals):
            if v not in VAZIOS:
                q[i] += float(v)
                if i == 0 and x["evento"] in MORTES:
                    k = x["uf"], x["municipio"]
                    c = cidade.setdefault(k, {})
                    c[m] = c.get(m, 0) + float(v)
    return r, cidade


MORTES = ("Homicídio doloso", "Feminicídio", "Roubo seguido de morte (latrocínio)", "Lesão corporal seguida de morte")
