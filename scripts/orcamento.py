"""Cada pagamento do governo federal por ministério, tipo e ação, com a Presidência em detalhe, viagens e cartão corporativo.
Os arquivos de viagens e do cartão trazem nomes e CPFs: aqui só se somam totais por órgão, nada pessoal é guardado."""
import csv, io, re, shutil, tempfile, time, zipfile
from collections import Counter, defaultdict
from datetime import date, timedelta
from comum import agora, gravar, ler
from gastos import inflacao_media
from programas import abrir, linhas_zip, numero

CGU = "https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/"
RELER = 7  # dias: os meses já publicados ainda recebem correções
PRES, CARTAO_INICIO = "20000", "202501"
NOMES = {"20000": "Presidência da República", "22000": "Agricultura e Pecuária", "24000": "Ciência, Tecnologia e Inovação", "25000": "Fazenda", "25201": "Banco Central", "26000": "Educação",
         "28000": "Desenvolvimento, Indústria, Comércio e Serviços", "30000": "Justiça e Segurança Pública", "32000": "Minas e Energia", "33000": "Previdência Social", "35000": "Relações Exteriores",
         "36000": "Saúde", "37000": "Controladoria-Geral da União", "39000": "Transportes", "40000": "Trabalho e Emprego", "41000": "Comunicações", "42000": "Cultura", "44000": "Meio Ambiente e Mudança do Clima",
         "46000": "Gestão e Inovação em Serviços Públicos", "47000": "Planejamento e Orçamento", "49000": "Desenvolvimento Agrário e Agricultura Familiar", "51000": "Esporte", "52000": "Defesa",
         "53000": "Integração e Desenvolvimento Regional", "54000": "Turismo", "55000": "Desenvolvimento e Assistência Social", "56000": "Cidades", "58000": "Pesca e Aquicultura", "63000": "Advocacia-Geral da União",
         "65000": "Mulheres", "67000": "Igualdade Racial", "68000": "Portos e Aeroportos", "69000": "Empreendedorismo e Microempresa", "81000": "Direitos Humanos e Cidadania", "84000": "Povos Indígenas"}
# elemento de despesa -> tipo de gasto em linguagem comum
TIPOS = {"Salários dos servidores civis": "04 11 16 17 34 96", "Salários dos militares": "12", "Aposentadorias e pensões de servidores e militares": "01 03 59", "Contribuição do governo como patrão": "07 13 47",
         "Alimentação, transporte, farda e outros auxílios a servidores": "08 19 46 49 95", "Aposentadorias e pensões do INSS": "53 54 55 56", "Auxílio-doença e outros benefícios do INSS": "57 58", "BPC (idosos e pessoas com deficiência)": "06",
         "Bolsa Família e outros auxílios a famílias": "48", "Seguro-desemprego e abono salarial": "10", "Bolsas de estudo e pesquisa": "18 20", "Juros da dívida": "21 22 23 24 25", "Pagamento da dívida": "71 72 73 74 75",
         "Repasses obrigatórios a estados e municípios": "81", "Repasses para saúde, educação e convênios": "41 42 43 70 85", "Empréstimos que o governo faz": "63 66", "Cobertura de prejuízo do Banco Central": "26", "Subsídios a combustíveis, crédito e remédios": "45",
         "Dinheiro posto em fundos e empresas": "65 84", "Empresas contratadas": "35 36 37 39", "Informática": "40", "Remédios, vacinas, combustível e outros materiais": "30 32 62", "Equipamentos e veículos": "52", "Obras e imóveis": "51 61",
         "Viagens: passagens e diárias": "14 15 33", "Decisões da Justiça": "91", "Contas de anos anteriores": "92", "Indenizações e devoluções": "86 93 94"}
TIPO = {c: n for n, l in TIPOS.items() for c in l.split()}
REFIN = ("76", "77")  # dívida antiga trocada por dívida nova
# unidade gestora da Presidência -> parte
PARTES = [("INTELIGENCIA", "Agência Brasileira de Inteligência (Abin)"), ("EMPRESA BRASIL DE COMUNICACAO", "Empresa Brasil de Comunicação (TV Brasil, Agência Brasil e rádios)"), ("COMUNICACAO SOCIAL", "Secretaria de Comunicação Social"),
          ("PECULIARIDADES", "Secretaria de Administração: “peculiaridades”"), ("SECRETARIA DE ADMINISTRACAO", "Secretaria de Administração: salários, palácios e apoio"), ("SEGURANCA INSTITUCIONAL", "Gabinete de Segurança Institucional"),
          ("IMPRENSA NACIONAL", "Imprensa Nacional (Diário Oficial)"), ("JUVENTUDE", "Secretaria Nacional da Juventude"), ("SECRETARIA GERAL", "Secretaria-Geral"), ("PARCERIAS", "Programa de Parcerias de Investimentos"),
          ("VICE-PRESIDENCIA", "Vice-Presidência"), ("INSTITUCIONAIS", "Secretaria de Relações Institucionais"), ("COP", "Organização da COP30")]


def parte(ug):
    return next((n for c, n in PARTES if c in ug), "Outras partes")


# ---- nomes das ações: vêm em maiúsculas e sem acento ----
ACENTOS = dict(x.split(":") for x in """a:à assistencia:assistência saude:saúde educacao:educação basica:básica basico:básico publica:pública publico:público publicas:públicas publicos:públicos credito:crédito credito:crédito economica:econômica
economico:econômico ciencia:ciência cientifica:científica cientificas:científicas tecnologica:tecnológica tecnologicas:tecnológicas tecnologico:tecnológico previdencia:previdência municipios:municípios familias:famílias familia:família
beneficiarias:beneficiárias beneficiarios:beneficiários beneficio:benefício beneficios:benefícios obrigatorios:obrigatórios medica:médica medico:médico odontologica:odontológica petroleo:petróleo gas:gás natural:natural energia:energia
eletrica:elétrica eletrico:elétrico auxilio:auxílio temporario:temporário servicos:serviços servico:serviço atencao:atenção primaria:primária media:média farmacia:farmácia farmaceutica:farmacêutica aquisicao:aquisição salario:salário
agropecuario:agropecuário agropecuaria:agropecuária agroindustria:agroindústria agrario:agrário agraria:agrária fisicas:físicas juridicas:jurídicas juridica:jurídica judicial:judicial politica:política politicas:políticas nivel:nível niveis:níveis
patrimonio:patrimônio indigena:indígena indigenas:indígenas ambito:âmbito orgaos:órgãos orgao:órgão uniao:união nao:não sao:são regiao:região regioes:regiões pais:país paises:países exercito:exército aerea:aérea aereo:aéreo area:área areas:áreas
veiculos:veículos trafego:tráfego transito:trânsito policia:polícia seguranca:segurança ministerio:ministério hidrica:hídrica hidricos:hídricos hidrico:hídrico aguas:águas agua:água rodoviario:rodoviário rodoviaria:rodoviária infancia:infância
emergencia:emergência emergencias:emergências agencia:agência agencias:agências industria:indústria comercio:comércio turistica:turística turisticos:turísticos cafe:café credito:crédito codigo:código estagio:estágio diario:diário
climaticas:climáticas mudanca:mudança mudancas:mudanças ibero:ibero estatistica:estatística estatisticas:estatísticas geograficas:geográficas geografico:geográfico quilometros:quilômetros habitacao:habitação urbanistico:urbanístico forcas:forças forca:força
estrategicos:estratégicos estrategica:estratégica estrategico:estratégico nautica:náutica portuaria:portuária portuario:portuário portuarios:portuários aeroportuaria:aeroportuária ferroviaria:ferroviária ferroviario:ferroviário maritima:marítima
negocios:negócios nucleo:núcleo nuclear:nuclear fundiaria:fundiária territorio:território territorios:territórios orcamento:orçamento orcamentario:orçamentário orcamentaria:orçamentária cambio:câmbio monetaria:monetária tributaria:tributária
audiovisual:audiovisual historico:histórico artistico:artístico artistica:artística acoes:ações direitos:direitos crianca:criança criancas:crianças adolescencia:adolescência violencia:violência mulheres:mulheres cidadaos:cidadãos cidadao:cidadão
exercicio:exercício exercicios:exercícios contribuicao:contribuição ate:até alem:além apos:após tambem:também indice:índice inicio:início unica:única unico:único unidade:unidade onus:ônus residuos:resíduos solidos:sólidos semiarido:semiárido
farmaceuticos:farmacêuticos imunobiologicos:imunobiológicos medicamentos:medicamentos doencas:doenças hematologicas:hematológicas virus:vírus vigilancia:vigilância sanitaria:sanitária sanitario:sanitário fiscalizacao:fiscalização juros:juros
divida:dívida mobiliaria:mobiliária imobiliario:imobiliário imoveis:imóveis pratica:prática praticas:práticas logistica:logística logistico:logístico tecnica:técnica tecnico:técnico tecnicos:técnicos bilingue:bilíngue conferencia:conferência
eletronica:eletrônica eletronico:eletrônico radiodifusao:radiodifusão telecomunicacoes:telecomunicações espaco:espaço espacos:espaços projetos:projetos inteligencia:inteligência transparencia:transparência residencia:residência residencias:residências
alimentar:alimentar nutricional:nutricional excelencia:excelência ciencias:ciências cota:cota quotas:cotas transferencia:transferência transferencias:transferências sentencas:sentenças licenca:licença proprios:próprios proprio:próprio
minimo:mínimo minima:mínima maximo:máximo genero:gênero etnico:étnico tradicionais:tradicionais ecologica:ecológica biologica:biológica biologicos:biológicos quimica:química fisica:física fisico:físico energetica:energética mineracao:mineração
aeronautica:aeronáutica aeronautico:aeronáutico caca:caça acougue:açougue anuencia:anuência consorcio:consórcio consorcios:consórcios sergipe:Sergipe catastrofes:catástrofes calamidade:calamidade hospitalar:hospitalar basicas:básicas
estudio:estúdio premio:prêmio premios:prêmios experiencia:experiência memoria:memória especifica:específica especificas:específicas especifico:específico oleo:óleo producao:produção rodoviarias:rodoviárias comunitarias:comunitárias
comunitaria:comunitária voluntaria:voluntária voluntarias:voluntárias organica:orgânica universitario:universitário universitarios:universitários auxilios:auxílios indenizacoes:indenizações reposicao:reposição autarquias:autarquias pecuaria:pecuária
propr:propr dialogo:diálogo democratico:democrático contemporanea:contemporânea juizo:juízo amazonia:Amazônia brasil:Brasil norte:Norte nordeste:Nordeste federal:federal ltda:Ltda petrobras:Petrobras bndes:BNDES fies:Fies fgts:FGTS sus:SUS
fgi:FGI fgo:FGO fpm:FPM fpe:FPE fno:FNO fne:FNE fco:FCO fundeb:Fundeb pronaf:Pronaf pronampe:Pronampe sinapir:Sinapir mcti:MCTI cern:Cern acu:Açu proagro:Proagro fnde:FNDE cnpq:CNPq capes:Capes rgps:RGPS peac:PEAC pac:PAC icms:ICMS ipi:IPI cf:CF df:DF fx:FX ibge:IBGE incra:Incra ibama:Ibama inpe:INPE
funai:Funai fiocruz:Fiocruz mei:MEI onu:ONU oei:OEI unesco:Unesco ii:II iii:III iv:IV manaus:Manaus
gestao:gestão conservacao:conservação prontidao:prontidão critico:crítico criticos:críticos aereos:aéreos emprestimo:empréstimo emprestimos:empréstimos justica:justiça viaria:viária penitenciario:penitenciário penitenciaria:penitenciária
vitalicia:vitalícia bonus:bônus extraordinario:extraordinário demografico:demográfico basicos:básicos sentenca:sentença especificos:específicos inseguranca:insegurança aquaviaria:aquaviária caminhoes:caminhões agronegocio:agronegócio
incendio:incêndio incendios:incêndios regulatoria:regulatória estrategicas:estratégicas cientifico:científico cientificos:científicos olimpico:olímpico paralimpico:paralímpico politico:político politicos:políticos vitimas:vítimas contraidas:contraídas
poupanca:poupança permanencia:permanência fisica:física aperfeicoamento:aperfeiçoamento estatisticos:estatísticos geocientificos:geocientíficos trafico:tráfico ilicito:ilícito didaticos:didáticos pedagogicos:pedagógicos governanca:governança
aerodromos:aeródromos previdenciaria:previdenciária previdenciarias:previdenciárias precos:preços preco:preço prognosticos:prognósticos laudemio:laudêmio energetico:energético arquivistico:arquivístico ciberseguranca:cibersegurança
iberoamerica:Ibero-América desempenho:desempenho plurietnicos:pluriétnicos legislacao:legislação itaipu:Itaipu embrapa:Embrapa embratur:Embratur telebras:Telebras farias:Farias recife:Recife suape:Suape dourados:Dourados caetite:Caetité barreiras:Barreiras
jaguaribe:Jaguaribe piranhas:Piranhas apodi:Apodi santana:Santana hamburgo:Hamburgo sao:são turistica:turística mobiliario:mobiliário predio:prédio predios:prédios escolar:escolar onibus:ônibus camara:câmara conteudo:conteúdo periodo:período
cooperacao:cooperação combustiveis:combustíveis sustentavel:sustentável municipal:municipal relatorio:relatório necessarias:necessárias necessarios:necessários prestacao:prestação agropecuarios:agropecuários exportacao:exportação""".split())
SUFIXOS = [("coes", "ções"), ("cao", "ção"), ("soes", "sões"), ("sao", "são"), ("encias", "ências"), ("encia", "ência"), ("ancias", "âncias"), ("ancia", "ância"), ("arios", "ários"), ("arias", "árias"), ("orios", "órios"), ("orias", "orias"),
           ("orio", "ório"), ("ivel", "ível"), ("iveis", "íveis"), ("aveis", "áveis"), ("avel", "ável"), ("ologicas", "ológicas"), ("ologico", "ológico"), ("ologica", "ológica"), ("ogicos", "ógicos"), ("ais", "ais"), ("cipio", "cípio")]
# ações cujo nome oficial não diz o que são
ACOES = {"20TP": "Salários dos servidores civis", "2867": "Salários dos militares", "0181": "Aposentadorias e pensões de servidores", "2000": "Funcionamento: contas, limpeza, contratos e manutenção", "212B": "Auxílios a servidores: alimentação, transporte e creche",
         "09HB": "Contribuição do governo para a previdência dos servidores", "2004": "Plano de saúde dos servidores", "2017": "Publicidade e comunicação do governo", "4641": "Campanhas de utilidade pública", "20B5": "TV Brasil, rádios e Agência Brasil",
         "2684": "Ações de inteligência", "2804": "Publicação do Diário Oficial", "4693": "Segurança do presidente e do vice", "217Y": "Políticas para a juventude", "216H": "Auxílio-moradia", "2E24": "Participação social e diálogo com a sociedade",
         "21EP": "Salários de quem trabalha no exterior", "15R5": "Sistema de proteção dos palácios", "0022": "Decisões da Justiça contra estatais", "00W7": "Contribuição à Organização dos Estados Ibero-americanos", "00XD": "Fundo global contra a desinformação sobre o clima",
         "21GZ": "Organização da COP30", "216X": "Conselhos e comissões da Presidência", "2866": "Ações de caráter sigiloso", "21AE": "Ampliação do sinal de TV e rádio", "00X6": "Empréstimos para obras de saúde, educação e segurança", "00QF": "Fundo de apoio a concessões e parcerias",
         "0045": "Fundo de Participação dos Municípios (FPM)", "0044": "Fundo de Participação dos Estados (FPE)", "8442": "Bolsa Família", "8585": "Hospitais, exames e cirurgias do SUS (média e alta complexidade)", "219A": "Postos de saúde e saúde da família",
         "0581": "Abono salarial", "00H4": "Seguro-desemprego"}
MENORES = {"de", "da", "do", "das", "dos", "e", "a", "o", "em", "no", "na", "para", "por", "com", "ao", "aos", "as", "os"}


def nome_acao(cod, t):
    if cod in ACOES:
        return ACOES[cod]
    t = re.sub(r"\s*\((LEI|CF|MP|MEDIDA|DECRETO|EC|LC|ART)[^)]*(\)|$)", "", t).strip().lower()
    t = re.sub(r"\s*-\s*nacional$", "", t)

    def palavra(m):
        p = m[0]
        if p in MENORES:
            return p
        if p in ACENTOS:
            return ACENTOS[p]
        return next((p[:-len(a)] + b for a, b in SUFIXOS if p.endswith(a) and len(p) > len(a) + 1), p)
    t = re.sub(r"[a-zà-ú]+", palavra, t)
    t = re.sub(r"\b(?<!para )(?<!com )(?<!contra )(?<!sobre )(?<!r )(a(?! \S*s\b)|as(?= \S*s\b)) (?=(?:%s)\b)" % FEMININAS, lambda m: {"a": "à", "as": "às"}[m[1]] + " ", t)
    for a, b in PROPRIOS:
        t = t.replace(a, b)
    t = re.sub(r"\b[a-z]{2}/[a-z]{2}\b|\b(?:br|ef)-(?=\d)|(?<=/)(?:%s)\b" % UF, lambda m: m[0].upper(), t)
    t = re.sub(r"\(([a-z-]{2,8})\)|(?<= - )([a-z]{2,6})$", lambda m: m[0].upper(), t)
    return t[:1].upper() + t[1:]


UF = "ac|al|am|ap|ba|ce|df|es|go|ma|mg|ms|mt|pa|pb|pe|pi|pr|rj|rn|ro|rr|rs|sc|se|sp|to"
# palavras femininas que pedem crase depois de "a": "atenção primária à saúde"
FEMININAS = ("saúde|educação|agricultura|produção|importação|exportação|população|pesquisa|cultura|gestão|família|famílias|infância|violência|moradia|habitação|informação|implantação|implementação|execução|política|criança|mulher|mulheres|rede|ciência|participação|"
             "justiça|erosão|conservação|erradicação|mudança|iniciativas|iniciativa|criminalidade|organização|corte|pessoa|microempresas|inovação|sanidade|água|lavagem|crimes contra|comercialização|infraestrutura|defesa|criação|cooperativas|empresas|pessoas")
PROPRIOS = [("são francisco", "São Francisco"), ("porto alegre", "Porto Alegre"), ("feira de Santana", "Feira de Santana"), ("novo Hamburgo", "Novo Hamburgo"), ("nações unidas", "Nações Unidas"), ("bolsa família", "Bolsa Família"), ("cadastro único", "Cadastro Único"),
            ("minha casa, minha vida", "Minha Casa, Minha Vida"), ("farmácia popular", "Farmácia Popular"), ("bolsa verde", "Bolsa Verde"), ("aldir blanc", "Aldir Blanc"), ("distrito federal", "Distrito Federal"), ("(ct-verde amarelo)", "(CT-Verde Amarelo)"),
            ("lgbtqia+", "LGBTQIA+"), ("esocial", "eSocial"), ("criança feliz", "Criança Feliz"), ("união", "União"), ("porto do Recife", "Porto do Recife"), ("porto de Suape", "Porto de Suape")]


def somar_mes(linhas, s):
    """Junta em s o que foi pago no mês, em R$, com os pagamentos de contas de anos anteriores."""
    for x in linhas:
        v = numero(x["Valor Pago (R$)"]) + numero(x["Valor Restos a Pagar Pagos (R$)"])
        el = x["Código Elemento de Despesa"]
        if not v:
            continue
        if el in REFIN:
            s["refin"][""] += v
            continue
        if x["Código Modalidade da Despesa"] == "91":  # um órgão federal pagando a outro
            s["intra"][""] += v
            continue
        o, t = x["Código Órgão Superior"], TIPO.get(el, "Outros gastos")
        ac = (x["Código Ação"], x["Nome Ação"])
        s["total"][""] += v
        s["orgao"][o] += v
        s["tipo"][t] += v
        s["orgao_tipo"][(o, t)] += v
        s["orgao_acao"][(o, *ac)] += v
        s["nome"].setdefault(o, x["Nome Órgão Superior"])
        if x["Código Autor Emenda"].strip() not in ("", "-1", "-2", "-3", "0"):
            s["emenda"][""] += v
        if o == PRES:
            if x["Código Grupo de Despesa"] == "5":  # empréstimos e fundos passam pela Presidência, mas não são custo dela
                s["pres_fundo"][ac] += v
            else:
                s["pres_parte"][parte(x["Nome Unidade Gestora"])] += v
                s["pres_tipo"][t] += v
                s["pres_acao"][ac] += v


def soma_vazia():
    s = defaultdict(Counter)
    s["nome"] = {}
    return s


def ano_mes(hoje, folga=5):
    """Último mês fechado, com alguns dias de folga para o portal completar os lançamentos."""
    d = (hoje.date() - timedelta(days=folga)).replace(day=1) - timedelta(days=1)
    return d.year, d.month


def despesas(r, ipca, hoje):
    ano, mes = ano_mes(hoje)
    mes = min(mes, max((int(d[5:7]) for d, _ in ipca if d[:4] == str(ano)), default=0))  # sem a inflação do mês não há comparação
    if not mes:
        ano, mes = ano - 1, 12
    g = r.get("despesas", {})
    if (g.get("ano"), g.get("mes")) == (ano, mes) and (hoje.date() - date.fromisoformat(g["lido_em"])).days < RELER:
        return f"janeiro a {mes:02d}/{ano}"
    par = []
    for a in (ano, ano - 1):
        s = soma_vazia()
        for m in range(1, mes + 1):
            with abrir(f"{CGU}despesas-execucao/{a}{m:02d}_Despesas.zip") as f:
                antes = s["total"][""]
                somar_mes(linhas_zip(io.BytesIO(f.read())), s)
            if s["total"][""] - antes < 1e11:
                raise RuntimeError(f"o mês {m:02d}/{a} veio incompleto")
        par.append(s)
    a, b = par
    mi = lambda v: round(v / 1e6, 2)
    dois = lambda k: [mi(a[k][""]), mi(b[k][""])]
    # inclui o que só existiu no ano anterior, para a soma dos dois anos fechar com o total
    mapa = lambda k, piso=1e4: {n: [mi(a[k][n]), mi(b[k][n])] for n in sorted({*a[k], *b[k]}, key=lambda n: -a[k][n]) if max(a[k][n], b[k][n]) >= piso}

    def acoes(k, antes, n):
        """Junta ações de mesmo nome; o código liga os dois anos."""
        j = {}
        for (c, t), v in k.items():
            x = j.setdefault(nome_acao(c, t), [0, 0])
            x[0] += v
        velho = Counter()
        for (c, t), v in antes.items():
            velho[nome_acao(c, t)] += v
        return [[t, mi(v[0]), mi(velho[t])] for t, v in sorted(j.items(), key=lambda q: -q[1][0])[:n] if v[0] >= 1e4]
    so = lambda s, o: Counter({(c, t): v for (q, c, t), v in s["orgao_acao"].items() if q == o})
    r["despesas"] = {
        "ano": ano, "mes": mes, "inflacao": round(inflacao_media(ipca, ano, mes), 5), "lido_em": hoje.date().isoformat(), "total": dois("total"), "refin": dois("refin"), "emendas": dois("emenda"), "tipos": mapa("tipo"),
        "orgaos": [{"cod": o, "nome": NOMES.get(o) or a["nome"][o], "valor": [mi(v), mi(b["orgao"][o])], "tipos": {t: [mi(x), mi(b["orgao_tipo"][(o, t)])] for (q, t), x in a["orgao_tipo"].most_common() if q == o and x >= 1e4},
                    "acoes": acoes(so(a, o), so(b, o), 12)} for o, v in a["orgao"].most_common() if o and v > 0],
        "presidencia": {"partes": mapa("pres_parte"), "tipos": mapa("pres_tipo"), "acoes": acoes(a["pres_acao"], b["pres_acao"], 40), "fundos": acoes(a["pres_fundo"], b["pres_fundo"], 9)}}
    return f"janeiro a {mes:02d}/{ano}"


# ---- viagens ----
def somar_viagens(linhas, meses):
    """{órgão: [viagens, diárias, passagens e outros gastos já sem as devoluções, em R$]} das viagens realizadas que começaram até o mês."""
    r = defaultdict(lambda: [0, 0.0, 0.0])
    for x in linhas:
        d = x["Período - Data de início"]
        if x["Situação"] != "Realizada" or not d or int(d[3:5]) > meses:
            continue
        k = r[x["Código do órgão superior"]]
        k[0] += 1
        k[1] += numero(x["Valor diárias"])
        k[2] += numero(x["Valor passagens"]) + numero(x["Valor outros gastos"]) - numero(x["Valor devolução"])
    return r


def viagens(r, hoje):
    ano, mes = ano_mes(hoje)
    g = r.get("viagens", {})
    if (g.get("ano"), g.get("mes")) == (ano, mes) and (hoje.date() - date.fromisoformat(g["lido_em"])).days < RELER:
        return f"janeiro a {mes:02d}/{ano}"

    def ler_ano(a):
        for i in range(25):  # o nome do arquivo leva a data da última edição
            d = (hoje.date() - timedelta(days=i)).strftime("%Y%m%d")
            try:
                f = abrir(f"{CGU}viagens/{a}_{d}_Viagens.zip")
                break
            except OSError:
                continue
        else:
            raise RuntimeError("nenhuma edição recente do arquivo de viagens")
        with f, tempfile.TemporaryFile() as t:
            shutil.copyfileobj(f, t)
            z = zipfile.ZipFile(t)
            nome = next(n for n in z.namelist() if n.endswith("_Viagem.csv"))
            return somar_viagens(csv.DictReader(io.TextIOWrapper(z.open(nome), "cp1252", errors="replace"), delimiter=";"), mes)
    a, b = ler_ano(ano), ler_ano(ano - 1)
    if sum(x[0] for x in a.values()) < 10000 * mes:
        raise RuntimeError("o arquivo de viagens veio incompleto")
    v = lambda x: [x[0], round(x[1] / 1e6, 3), round(x[2] / 1e6, 3)]
    r["viagens"] = {"ano": ano, "mes": mes, "lido_em": hoje.date().isoformat(), "orgaos": {k: [v(x), v(b[k])] for k, x in sorted(a.items(), key=lambda q: -q[1][1] - q[1][2]) if k}}
    return f"janeiro a {mes:02d}/{ano}"


# ---- cartão corporativo ----
def somar_cartao(linhas):
    """{órgão: [R$ mil no total, R$ mil em compras sob sigilo]}"""
    r = defaultdict(lambda: [0.0, 0.0])
    for x in linhas:
        v = numero(x["VALOR TRANSAÇÃO"]) / 1e3
        k = r[x["CÓDIGO ÓRGÃO SUPERIOR"]]
        k[0] += v
        if "sigilo" in (x["TRANSAÇÃO"] + x["NOME FAVORECIDO"] + x["NOME PORTADOR"]).lower():
            k[1] += v
    return {k: [round(x, 1) for x in v] for k, v in r.items()}


def cartao(r, hoje):
    m, c = CARTAO_INICIO, r.setdefault("cartao", {})
    fim = hoje.strftime("%Y%m")
    while m < fim:
        if m not in c:
            try:
                with abrir(f"{CGU}cpgf/{m}_CPGF.zip") as f:
                    c[m] = somar_cartao(linhas_zip(io.BytesIO(f.read())))
            except OSError as e:
                if getattr(e, "code", 0) not in (403, 404) or m < (hoje.date() - timedelta(days=100)).strftime("%Y%m"):
                    raise
                break  # a fatura mais nova ainda não saiu
            time.sleep(.5)
        m = f"{int(m[:4]) + 1}01" if m[4:] == "12" else str(int(m) + 1)
    return f"até {max(c)}"


def coletar(ipca, status):
    r, hoje = ler("orcamento.json") or {}, agora()
    for nome, fn in (("Portal da Transparência: despesas por ministério", lambda: despesas(r, ipca, hoje)), ("Portal da Transparência: cartão corporativo", lambda: cartao(r, hoje)), ("Portal da Transparência: viagens a serviço", lambda: viagens(r, hoje))):
        try:
            status(nome, True, fn())
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(nome, False, str(e) or repr(e))
        r["gerado_em"] = hoje.isoformat(timespec="minutes")
        gravar("orcamento.json", r)
