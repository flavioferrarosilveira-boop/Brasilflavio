"""A economia por setor: peso no PIB, crescimento, emprego, renda e detalhe de cada ramo (tudo do IBGE)."""
from comum import agora, gravar, numero

PIB = [  # id, nome, grande setor (None = é o próprio total)
    ("90687", "Agropecuária", None), ("90691", "Indústria", None), ("90696", "Serviços", None),
    ("90692", "Mineração e petróleo", "Indústria"), ("90693", "Indústria de transformação", "Indústria"),
    ("90695", "Energia, água e esgoto", "Indústria"), ("90694", "Construção", "Indústria"),
    ("90697", "Comércio", "Serviços"), ("90698", "Transporte e correio", "Serviços"), ("90699", "Informação e comunicação", "Serviços"),
    ("90700", "Bancos e seguros", "Serviços"), ("90702", "Atividades imobiliárias", "Serviços"), ("90701", "Outros serviços", "Serviços"),
    ("90703", "Governo, saúde e educação públicas", "Serviços")]
VALOR_ADICIONADO = "90705"

EMPREGO = {"47947": "Agropecuária", "47948": "Indústria", "47949": "Construção", "47950": "Comércio e oficinas", "56622": "Transporte e correio",
           "56623": "Hotéis e restaurantes", "56624": "Tecnologia, bancos e serviços a empresas", "60032": "Governo, saúde e educação",
           "56627": "Outros serviços", "56628": "Trabalho doméstico"}
INDUSTRIA = {"129315": "Mineração e petróleo", "129317": "Alimentos", "129318": "Bebidas", "129319": "Fumo", "129320": "Têxteis", "129321": "Roupas",
             "129322": "Couro e calçados", "129323": "Madeira", "129324": "Celulose e papel", "129325": "Gráficas", "129326": "Combustíveis e biocombustíveis",
             "56689": "Produtos químicos", "129330": "Remédios", "129331": "Borracha e plástico", "129332": "Cimento, vidro e cerâmica", "129333": "Metalurgia",
             "129334": "Produtos de metal", "129335": "Eletrônicos e informática", "129336": "Material elétrico", "129337": "Máquinas e equipamentos",
             "129338": "Veículos", "129339": "Aviões, navios e trens", "129340": "Móveis", "129341": "Produtos diversos", "129342": "Manutenção de máquinas"}
SERVICOS = {"56692": "Hotéis", "56693": "Restaurantes", "31396": "Outros serviços às famílias", "39321": "Telecomunicações", "39322": "Tecnologia da informação",
            "31398": "Audiovisual e notícias", "31400": "Serviços técnicos e profissionais", "56694": "Aluguel de bens", "56695": "Apoio a empresas",
            "56696": "Transporte de cargas por estrada", "56697": "Ônibus e transporte de passageiros", "56698": "Trens, metrô e dutos", "31423": "Transporte por água", "31424": "Transporte aéreo",
            "31425": "Armazéns e correio", "56700": "Apoio a serviços financeiros", "56701": "Serviços imobiliários", "56699": "Esgoto, lixo e reciclagem", "56702": "Outros serviços"}
COMERCIO = {"90671": "Combustíveis", "90672": "Supermercados e alimentos", "90673": "Roupas e calçados", "31555": "Móveis", "31556": "Eletrodomésticos",
            "103155": "Farmácias e cosméticos", "103156": "Livros e papelaria", "103157": "Informática e escritório", "103158": "Outros artigos pessoais",
            "103159": "Veículos e peças", "2762": "Material de construção", "56741": "Atacado de alimentos"}
SAFRA = {"39428": "Grãos, total", "39443": "Soja", "39441": "Milho, 1ª safra", "39442": "Milho, 2ª safra", "39432": "Arroz", "39445": "Trigo",
         "39429": "Algodão", "39454": "Café arábica", "39455": "Café canéfora", "39456": "Cana-de-açúcar", "39436": "Feijão, 1ª safra", "39437": "Feijão, 2ª safra", "39438": "Feijão, 3ª safra", "39444": "Sorgo", "39430": "Amendoim, 1ª safra",
         "39467": "Mandioca", "39463": "Laranja", "39449": "Banana", "39470": "Tomate", "39450": "Batata, 1ª safra", "39458": "Cebola", "39471": "Uva", "39464": "Maçã", "39460": "Fumo", "39453": "Cacau", "39469": "Sisal"}


def montar_pib(valor, cresc):
    """Peso, crescimento e contribuição de cada setor. valor e cresc: {id: {trimestre: número}}."""
    tri = max(t for t in cresc["90691"] if cresc["90691"][t] is not None)
    ano_antes = f"{int(tri[:4]) - 1}{tri[4:]}"
    soma = lambda i, fim: sum([v for t, v in sorted(valor[i].items()) if t <= fim][-4:])
    itens = []
    for i, nome, pai in PIB:
        g = cresc[i].get(tri)
        itens.append({"nome": nome, "pai": pai, "valor": round(soma(i, tri)), "peso": round(soma(i, tri) / soma(VALOR_ADICIONADO, tri) * 100, 2),
                      "cresc": g, "cresc_ant": cresc[i].get(ano_antes),
                      # quanto o setor somou ao crescimento: peso de um ano antes vezes o crescimento
                      "contrib": None if g is None else round(soma(i, ano_antes) / soma(VALOR_ADICIONADO, ano_antes) * g, 3),
                      "serie": dict(sorted(cresc[i].items())[-32:]) if pai is None else None})
    return {"periodo": tri, "total": cresc[VALOR_ADICIONADO].get(tri), "itens": itens}


def coletar(consulta, status):
    """consulta(tabela, variavel, periodos, classe, categorias, extra, contem) -> {id: {periodo: número}}"""
    r = {"gerado_em": agora().isoformat(timespec="minutes")}
    ids = [i for i, _, _ in PIB] + [VALOR_ADICIONADO]
    r["pib"] = montar_pib(consulta(1846, 585, -9, 11255, ids, None, "correntes"),
                          consulta(5932, 6562, -36, 11255, ids, None, "quatro trimestres"))
    gente = consulta(5434, 4090, -5, 888, EMPREGO, None, "ocupadas")
    renda = consulta(5442, 5932, -5, 888, EMPREGO, None, "habitualmente")
    p = max(gente["47947"])
    a = f"{int(p[:4]) - 1}{p[4:]}"
    r["emprego"] = {"periodo": p, "itens": [{"nome": n, "pessoas": [gente[i].get(p), gente[i].get(a)], "renda": [renda[i].get(p), renda[i].get(a)]}
                                           for i, n in EMPREGO.items()]}
    for chave, tab, var, cls, cats, extra in (("industria", 8888, 11603, 544, INDUSTRIA, None),
                                              ("servicos", 8688, 11625, 12355, SERVICOS, "11046[56726]"),
                                              ("comercio", 8883, 11710, 85, COMERCIO, "11046[56736]")):
        d = consulta(tab, var, -1, cls, cats, extra, "acumulada no ano")
        r[chave] = {"periodo": max(max(s) for s in d.values()), "tabela": tab,
                    "itens": [{"nome": n, "valor": next(iter(d[i].values()))} for i, n in cats.items() if i in d and next(iter(d[i].values())) is not None]}
    s = consulta(6588, 35, -13, 48, SAFRA, None, "produção")
    p = max(s["39428"])
    a = f"{int(p[:4]) - 1}{p[4:]}"
    r["safra"] = {"periodo": p, "tabela": 6588, "itens": [{"nome": n, "ton": [s[i].get(p), s[i].get(a)]} for i, n in SAFRA.items() if s[i].get(p)]}
    gravar("setores.json", r)
    status("IBGE: economia por setor", True, f"PIB {r['pib']['periodo']}, indústria {r['industria']['periodo']}, safra {p}")
