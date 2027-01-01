"""Aba Religião: Censo Demográfico do IBGE → data/religiao.json.

Tudo é de pessoas de 10 anos ou mais, a base do Censo 2022, para os anos poderem ser comparados.
O IBGE publica 2022 em grupos grandes. O detalhe (ateus, budistas, judeus...) está nos microdados de acesso controlado:
aqui entram os números que a Folha de S.Paulo tirou deles, em DETALHE."""
from datetime import date

from comum import agora, gravar, ler

API = "https://servicodados.ibge.gov.br/api/v3/agregados/"
GRUPOS = {"catolica": 95263, "evangelica": 95277, "espirita": 2826, "afro": 2827, "indigena": 95274, "outras": 95275, "sem": 2836, "naosabe": 12890, "naodisse": 2837}
SEXO, IDADE, COR, ESTUDO = {"homens": 4, "mulheres": 5}, {"10 a 14": 1142, "15 a 19": 1143, "20 a 24": 1144, "25 a 29": 1145, "30 a 39": 3299, "40 a 49": 3300, "50 a 59": 3301, "60 a 69": 3520, "70 a 79": 95252, "80 ou mais": 2503}, {
    "Branca": 2776, "Preta": 2777, "Amarela": 2778, "Parda": 2779, "Indígena": 2780}, {"Não completou o fundamental": 9493, "Completou o fundamental": 9494, "Completou o médio": 9495, "Completou a faculdade": 99713}
# Censo 2022 em detalhe, em pessoas. Números arredondados, como saíram na reportagem.
DETALHE = {"ano": 2022, "fonte": "https://jornaldebrasilia.com.br/noticias/brasil/novos-dados-do-censo-2022-revelam-um-brasil-87-cristao-ateus-triplicam/", "pessoas": {
    "100430": 386e3, "2803": 21e3, "95265": 14.3e6, "95264": 5.6e6, "igreja_indigena": 139, "12891": 3.9e6, "2824": 1.2e6, "100423": 148e3, "95267": 276e3, "2829": 1.4e6, "2828": 448.5e3, "100424": 100e3, "100425": 6.7e3, "95269": 197e3,
    "100426": 41.2e3, "95273": 167e3, "ayahuasca": 14e3, "12885": 1.7e6, "12886": 881e3, "12889": 132e3}, "partes": {"121096": 15.6}}


def valores(d):
    """[(categorias pedidas, código do lugar, ano, número)]. '-' é zero; '...' e 'X' são dado ausente."""
    r = []
    for x in d[0]["resultados"]:
        c = tuple(next(iter(k["categoria"])) for k in x["classificacoes"])
        for s in x["series"]:
            for ano, v in s["serie"].items():
                r.append((c, s["localidade"]["id"], int(ano), 0 if v == "-" else float(v) if v.replace(".", "", 1).isdigit() else None))
    return r


def confere(g, total, onde):
    """Os grupos têm de somar o total. Os resultados são de amostra, com arredondamento de poucas pessoas."""
    if any(g.get(k) is None for k in ("catolica", "evangelica", "sem")) or abs(sum(v or 0 for v in g.values()) - total) > max(20, total * .0005):
        raise RuntimeError(f"os grupos não somam o total: {onde}")


def dez_ou_mais(v, ano, partes):
    """Todas as idades menos as crianças de 0 a 9 anos, somando as partes de cada grupo."""
    s = {}
    for c, _, y, n in v:
        if y == ano and n is not None:
            k = next((partes[x] for x in c if x in partes), "total")
            s[k] = s.get(k, 0) + (-n if "1140" in c or "1141" in c else n)
    if set(s) != {"total", *partes.values()}:
        raise RuntimeError(f"{ano}: faltam grupos")
    return s


def coletar(baixar_ibge, ufs, status):
    antes = ler("religiao.json", {}) or {}
    hoje = agora().date()
    nome = "IBGE: Censo, religião"
    if antes.get("lido") and (hoje - date.fromisoformat(antes["lido"])).days < 7:  # o Censo sai a cada dez anos: uma leitura por semana basta
        return status(nome, True, f"Censo {antes['ano']}, lido em {antes['lido'][8:]}/{antes['lido'][5:7]}/{antes['lido'][:4]}")
    lista = lambda *c: ",".join(map(str, c))
    gr = {str(c): k for k, c in GRUPOS.items()}
    pega = lambda tab, var, per, lugar, cl: valores(baixar_ibge(f"{API}{tab}/periodos/{per}/variaveis/{var}?localidades={lugar}&classificacao={cl}".replace("|", "%7C").replace("[", "%5B").replace("]", "%5D")))
    try:
        r = {"lido": f"{hoje}", "brasil": {}, "uf": {}, "sexo": {}, "idade": {}, "cor": {}, "estudo": {}}
        sig = {str(c): s for c, s in ufs.items()}

        def junta(destino, chave, pares):
            g, total = {}, None
            for c, v in pares:
                if c in gr:
                    g[gr[c]] = v
                else:
                    total = v
            confere(g, total, chave)
            destino[chave] = {"total": total, **g}

        # 2022: Brasil e estados
        G = f"133[95278,{lista(*GRUPOS.values())}]"
        v = pega(9537, 140, "-1", "N1[all]|N3[all]", G + "|2[6794]|58[95253]")
        r["ano"] = ano = v[0][2]
        for lugar in {x[1] for x in v}:
            junta(r["brasil"] if lugar == "1" else r["uf"], str(ano) if lugar == "1" else sig[lugar], [(c[0], n) for c, l, _, n in v if l == lugar])
        if len(r["uf"]) != 27:
            raise RuntimeError("faltam estados")
        # quem segue cada uma
        for nome_q, tab, var, extra, cats in (("sexo", 9537, 140, "2[{}]|58[95253]", SEXO), ("idade", 9537, 140, "58[{}]|2[6794]", IDADE), ("cor", 6417, 140, "86[{}]|2[6794]", COR), ("estudo", 10199, 1643, "1568[{}]|2[6794]", ESTUDO)):
            v = pega(tab, var, str(ano), "N1[all]", G + "|" + extra.format(lista(*cats.values())))
            for rot, cod in cats.items():
                junta(r[nome_q], rot, [(next(k for k in c if k in gr or k == "95278"), n) for c, _, _, n in v if str(cod) in c])
        # 2010 em detalhe e por estado (tabela de 10 anos ou mais); 2000 pela diferença entre todos e as crianças
        v = pega(1206, 140, "2010", "N1[all]", "133[all]|464[0]|9832[0]|2[0]")
        r["detalhe2010"] = {next(k for k in c if k != "0") if any(k != "0" for k in c) else "total": n for c, _, _, n in v if n is not None}
        v = pega(1206, 140, "2010", "N3[all]", f"133[0,95263,95277,2836]|464[0]|9832[0]|2[0]")
        r["uf2010"] = {s: {"total": 0} for s in sig.values()}
        for c, l, _, n in v:
            r["uf2010"][sig[l]][next((gr[k] for k in c if k in gr), "total")] = n
        # em 2000 os evangélicos vinham só em três partes, e umbanda com candomblé, só no total dos dois
        partes = {"95263": "catolica", "95264": "evangelica", "95265": "evangelica", "95266": "evangelica", "121096": "evangelica", "2826": "espirita", "2827": "afro", "2836": "sem"}
        v = pega(2103, 93, "2000|2010", "N1[all]", f"133[0,{lista(*partes)}]|58[0,1140,1141]|1[0]|2[0]")
        r["brasil"].update({a: dez_ou_mais(v, int(a), partes) for a in ("2000", "2010")})
        v = {c[0]: n for c, _, _, n in pega(137, 93, "1991", "N1[all]", "133[0,2800,2804,2812,2821,2836]")}
        r["todas1991"] = {"total": v["0"], "catolica": v["2800"], "evangelica": v["2804"] + v["2812"] + v["2821"], "sem": v["2836"]}
        if abs(r["brasil"]["2010"]["catolica"] / r["detalhe2010"]["95263"] - 1) > .002:
            raise RuntimeError("as duas tabelas de 2010 não batem")
        r["detalhe"] = DETALHE if DETALHE["ano"] == ano else None
        gravar("religiao.json", r)
        status(nome, True, f"Censo {ano}, Brasil e 27 estados")
    except Exception as e:  # noqa: BLE001
        status(nome, False, str(e) or repr(e))
