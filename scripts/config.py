"""O que é coletado. bom: 1 = subir é bom, -1 = subir é ruim, 0 = sem julgamento.
tipo: taxa (compara em p.p.), soma (acumulado do ano), indice (média do ano), nivel (variação %).
peso: participação na nota geral (0 = só exibe). limiar: variação mínima para não ser "estável"."""


def s(codigo, grupo, nome, unidade, tipo, bom, peso, explica, casas=1, freq="M", **k):
    return dict(codigo=codigo, grupo=grupo, nome=nome, unidade=unidade, tipo=tipo, bom=bom, peso=peso,
                explica=explica, casas=casas, freq=freq, **k)


SGS = {
    "ibcbr": s(24363, "Atividade", "Atividade econômica (IBC-Br)", "índice", "indice", 1, 2, "Termômetro mensal do Banco Central que antecipa o PIB."),
    "pib_12m": s(4382, "Atividade", "PIB em 12 meses", "R$ mi", "nivel", 0, 0, "Tudo o que o país produziu em 12 meses, a preços correntes.", 0, destaque=True),
    "confianca": s(4393, "Atividade", "Confiança do consumidor", "pontos", "indice", 1, 1, "Acima de 100, otimismo; abaixo, pessimismo."),
    "ipca_12m": s(13522, "Preços e juros", "Inflação em 12 meses (IPCA)", "%", "taxa", -1, 2, "Meta contínua de 3%, com tolerância de 1,5% a 4,5%.", 2, meta=[1.5, 4.5, 3.0]),
    "ipca_mes": s(433, "Preços e juros", "Inflação do mês (IPCA)", "%", "taxa", 0, 0, "Variação dos preços no mês.", 2),
    "selic": s(432, "Preços e juros", "Taxa Selic", "% a.a.", "taxa", -1, 1, "Juro básico. Alto, encarece crédito, investimento e dívida pública.", 2, "D", inicio="01/01/2019"),
    "dolar": s(1, "Preços e juros", "Dólar", "R$", "nivel", 0, 0, "Alta encarece importados, mas ajuda exportadores.", 2, "D", inicio="01/01/2019", destaque=True),
    "desemprego": s(24369, "Emprego e renda", "Desemprego", "%", "taxa", -1, 2, "Parcela de quem procura trabalho e não encontra (PNAD Contínua)."),
    "emprego_formal": s(28763, "Emprego e renda", "Empregos com carteira", "vínculos", "nivel", 1, 1, "Estoque de empregos formais (Novo Caged).", 0, limiar=0.5),
    "primario": s(5793, "Contas públicas", "Resultado primário em 12 meses", "% do PIB", "taxa", 1, 2, "Receitas menos despesas, sem juros. Negativo é déficit.", 2, fator=-1, zero=True),
    "nominal": s(5727, "Contas públicas", "Resultado nominal em 12 meses", "% do PIB", "taxa", 1, 1, "Resultado com os juros da dívida. Negativo é déficit.", 2, fator=-1, zero=True),
    "juros_divida": s(5760, "Contas públicas", "Juros da dívida em 12 meses", "% do PIB", "taxa", -1, 0, "Quanto o setor público gasta só com juros. Não entra na nota porque já está no resultado nominal.", 2),
    "divida_bruta": s(13762, "Contas públicas", "Dívida bruta do governo", "% do PIB", "taxa", -1, 2, "Quanto o governo deve em relação ao tamanho da economia.", 1, limiar=0.5),
    "exportacoes": s(22708, "Setor externo", "Exportações", "US$ mi", "soma", 1, 1, "Vendas de bens ao exterior.", 0),
    "importacoes": s(22709, "Setor externo", "Importações", "US$ mi", "soma", 0, 0, "Compras de bens do exterior. Alta pode ser indústria comprando máquinas ou produto nacional perdendo espaço.", 0),
    "balanca": s(22707, "Setor externo", "Balança comercial", "US$ mi", "soma", 1, 1, "Exportações menos importações de bens.", 0, zero=True),
    "conta_corrente": s(23079, "Setor externo", "Transações correntes em 12 meses", "% do PIB", "taxa", 1, 1, "Saldo do país com o exterior: comércio, serviços e rendas.", 2, zero=True),
    "idp": s(22885, "Investimento", "Investimento estrangeiro direto", "US$ mi", "soma", 1, 1, "Dinheiro de fora aplicado em empresas no Brasil.", 0),
    "reservas": s(3546, "Setor externo", "Reservas internacionais", "US$ mi", "nivel", 1, 1, "Colchão em moeda forte contra crises.", 0),
    "inadimplencia": s(21082, "Crédito", "Inadimplência", "%", "taxa", -1, 1, "Crédito com atraso acima de 90 dias."),
    "credito_pib": s(20622, "Crédito", "Crédito total", "% do PIB", "taxa", 0, 0, "Tamanho do crédito em relação à economia."),
    "endividamento": s(29037, "Crédito", "Endividamento das famílias", "% da renda", "taxa", -1, 1, "Dívida das famílias em relação à renda de 12 meses."),
}


def i(tabela, variavel, contem, grupo, nome, unidade, tipo, bom, peso, explica, casas=1, freq="T", **k):
    return dict(tabela=tabela, variavel=variavel, contem=contem, grupo=grupo, nome=nome, unidade=unidade, tipo=tipo, bom=bom,
                peso=peso, explica=explica, casas=casas, freq=freq, **k)


_Q = "acumulada em quatro trimestres"
IBGE = {
    "pib_4t": i(5932, 6562, _Q, "Atividade", "Crescimento do PIB em 4 trimestres", "%", "taxa", 1, 3, "Crescimento real da economia em um ano.", classe="11255[90707]", zero=True),
    "pib_agro": i(5932, 6562, _Q, "Atividade", "PIB da agropecuária", "%", "taxa", 0, 0, "Crescimento real em 4 trimestres.", classe="11255[90687]", zero=True),
    "pib_industria": i(5932, 6562, _Q, "Atividade", "PIB da indústria", "%", "taxa", 0, 0, "Crescimento real em 4 trimestres.", classe="11255[90691]", zero=True),
    "pib_servicos": i(5932, 6562, _Q, "Atividade", "PIB dos serviços", "%", "taxa", 0, 0, "Crescimento real em 4 trimestres.", classe="11255[90696]", zero=True),
    "fbcf": i(5932, 6562, _Q, "Investimento", "Crescimento do investimento", "%", "taxa", 1, 1, "Máquinas, construção e inovação (formação bruta de capital fixo).", classe="11255[93406]", zero=True),
    "pib_pc": i(6784, 9812, "per capita", "Atividade", "PIB per capita", "R$", "nivel", 0, 0, "Produção do ano dividida pela população.", 0, "A", n=15, destaque=True),
    "investimento": i(6727, 2517, "Taxa de investimento", "Investimento", "Taxa de investimento", "% do PIB", "taxa", 1, 1, "Parte do PIB aplicada em máquinas, obras e inovação."),
    "renda": i(6390, 5933, "real", "Emprego e renda", "Renda média do trabalho", "R$", "nivel", 1, 1, "Rendimento médio mensal, já descontada a inflação.", 0, "M", n=130),
}

UFS = {c: tuple(v.split("|")) for c, v in {
    "11": "RO|Rondônia|Norte", "12": "AC|Acre|Norte", "13": "AM|Amazonas|Norte", "14": "RR|Roraima|Norte", "15": "PA|Pará|Norte",
    "16": "AP|Amapá|Norte", "17": "TO|Tocantins|Norte", "21": "MA|Maranhão|Nordeste", "22": "PI|Piauí|Nordeste", "23": "CE|Ceará|Nordeste",
    "24": "RN|Rio Grande do Norte|Nordeste", "25": "PB|Paraíba|Nordeste", "26": "PE|Pernambuco|Nordeste", "27": "AL|Alagoas|Nordeste",
    "28": "SE|Sergipe|Nordeste", "29": "BA|Bahia|Nordeste", "31": "MG|Minas Gerais|Sudeste", "32": "ES|Espírito Santo|Sudeste",
    "33": "RJ|Rio de Janeiro|Sudeste", "35": "SP|São Paulo|Sudeste", "41": "PR|Paraná|Sul", "42": "SC|Santa Catarina|Sul",
    "43": "RS|Rio Grande do Sul|Sul", "50": "MS|Mato Grosso do Sul|Centro-Oeste", "51": "MT|Mato Grosso|Centro-Oeste",
    "52": "GO|Goiás|Centro-Oeste", "53": "DF|Distrito Federal|Centro-Oeste"}.items()}


def u(tabela, variavel, contem, periodos, nome, unidade, casas, bom, tipo, freq, explica, **k):
    return dict(tabela=tabela, variavel=variavel, contem=contem, periodos=periodos, nome=nome, unidade=unidade, casas=casas,
                bom=bom, tipo=tipo, freq=freq, explica=explica, **k)


IBGE_UF = {
    "renda_pc": u(7533, 10816, "per capita", -3, "Renda por pessoa", "R$", 0, 1, "valor", "A", "Renda domiciliar por pessoa, já descontada a inflação.", classe="1019[49243]"),
    "pib": u(5938, 37, "Produto Interno Bruto", -3, "PIB do estado", "R$ bi", 1, 0, "valor", "A", "Produção total do estado, a preços correntes.", fator=1e-6),
    "populacao": u(6579, 9324, "População", -3, "População", "habitantes", 0, 0, "valor", "A", "Estimativa do IBGE."),
    "desemprego": u(4099, 4099, "desocupação", -5, "Desemprego", "%", 1, -1, "taxa", "T", "Taxa de desocupação no trimestre."),
    "salario": u(5436, 5933, "todos os trabalhos", -5, "Renda do trabalho", "R$", 0, 1, "valor", "T", "Rendimento médio mensal, já descontada a inflação.", classe="2[6794]"),
    "gini": u(7435, 10681, "Gini", -2, "Desigualdade (Gini)", "pontos", 3, -1, "valor", "A", "Vai de 0 (igualdade total) a 1 (desigualdade total)."),
    "comercio": u(8881, 11710, "acumulada no ano", -1, "Vendas do comércio no ano", "%", 1, 1, "crescimento", "Y", "Volume de vendas do varejo ampliado contra o mesmo período do ano anterior.", classe="11046[56736]"),
    "industria": u(8888, 11603, "acumulada no ano", -1, "Produção industrial no ano", "%", 1, 1, "crescimento", "Y", "Produção contra o mesmo período do ano anterior. O IBGE só mede alguns estados.", classe="544[129314]"),
}

FOCUS = {
    "pib": dict(indicador="PIB Total", nome="Crescimento do PIB", unidade="%", casas=2, bom=1),
    "ipca": dict(indicador="IPCA", nome="Inflação (IPCA)", unidade="%", casas=2, bom=-1),
    "selic": dict(indicador="Selic", nome="Taxa Selic no fim do ano", unidade="% a.a.", casas=2, bom=-1),
    "cambio": dict(indicador="Câmbio", nome="Dólar no fim do ano", unidade="R$", casas=2, bom=0),
    "primario": dict(indicador="Resultado primário", nome="Resultado primário", unidade="% do PIB", casas=2, bom=1),
    "divida": dict(indicador="Dívida bruta do governo geral", nome="Dívida bruta do governo", unidade="% do PIB", casas=1, bom=-1),
    "balanca": dict(indicador="Balança comercial", detalhe="Saldo", nome="Balança comercial", unidade="US$ bi", casas=1, bom=1),
    "conta": dict(indicador="Conta corrente", nome="Conta corrente", unidade="US$ bi", casas=1, bom=1),
    "idp": dict(indicador="Investimento direto no país", nome="Investimento estrangeiro direto", unidade="US$ bi", casas=1, bom=1),
}

FMI = {
    "pib": dict(codigo="NGDPD", nome="PIB", unidade="US$ bi", casas=0, bom=1),
    "crescimento": dict(codigo="NGDP_RPCH", nome="Crescimento real do PIB", unidade="%", casas=1, bom=1),
    "pib_pc": dict(codigo="NGDPDPC", nome="PIB per capita", unidade="US$", casas=0, bom=1),
    "pib_pc_ppc": dict(codigo="PPPPC", nome="PIB per capita (poder de compra)", unidade="US$ PPC", casas=0, bom=1),
    "inflacao": dict(codigo="PCPIPCH", nome="Inflação", unidade="%", casas=1, bom=-1),
    "desemprego": dict(codigo="LUR", nome="Desemprego", unidade="%", casas=1, bom=-1),
    "divida": dict(codigo="GGXWDG_NGDP", nome="Dívida bruta do governo", unidade="% do PIB", casas=1, bom=-1),
    "conta": dict(codigo="BCA_NGDPD", nome="Conta corrente", unidade="% do PIB", casas=1, bom=1),
}
# reserva_de: só é usado se o FMI não responder
BM = {
    "pib_bm": dict(codigo="NY.GDP.MKTP.CD", reserva_de="pib", fator=1e-9, nome="PIB", unidade="US$ bi", casas=0, bom=1),
    "cresc_bm": dict(codigo="NY.GDP.MKTP.KD.ZG", reserva_de="crescimento", nome="Crescimento real do PIB", unidade="%", casas=1, bom=1),
    "pc_bm": dict(codigo="NY.GDP.PCAP.CD", reserva_de="pib_pc", nome="PIB per capita", unidade="US$", casas=0, bom=1),
    "infl_bm": dict(codigo="FP.CPI.TOTL.ZG", reserva_de="inflacao", nome="Inflação", unidade="%", casas=1, bom=-1),
    "des_bm": dict(codigo="SL.UEM.TOTL.ZS", reserva_de="desemprego", nome="Desemprego", unidade="%", casas=1, bom=-1),
    "investimento": dict(codigo="NE.GDI.FTOT.ZS", nome="Investimento", unidade="% do PIB", casas=1, bom=1),
    "idp": dict(codigo="BX.KLT.DINV.WD.GD.ZS", nome="Investimento estrangeiro recebido", unidade="% do PIB", casas=1, bom=1),
    "gini": dict(codigo="SI.POV.GINI", nome="Desigualdade (Gini)", unidade="pontos", casas=1, bom=-1),
}
# Países do G20 e mais alguns grandes, usados só para calcular a posição do Brasil no mundo.
PAISES = {"USA": "Estados Unidos", "CHN": "China", "DEU": "Alemanha", "JPN": "Japão", "IND": "Índia", "GBR": "Reino Unido",
          "FRA": "França", "ITA": "Itália", "CAN": "Canadá", "BRA": "Brasil", "RUS": "Rússia", "ESP": "Espanha", "KOR": "Coreia do Sul",
          "AUS": "Austrália", "MEX": "México", "IDN": "Indonésia", "TUR": "Turquia", "NLD": "Países Baixos", "SAU": "Arábia Saudita", "ARG": "Argentina", "ZAF": "África do Sul"}
# Os 19 países do G20. A União Europeia, também membro, aparece à parte para não contar duas vezes
# Alemanha, França e Itália. A União Africana não tem dados próprios nessas fontes.
G20 = ["ARG", "AUS", "BRA", "CAN", "CHN", "FRA", "DEU", "IND", "IDN", "ITA", "JPN", "MEX", "RUS", "SAU", "ZAF", "KOR", "TUR", "GBR", "USA"]
UE = "União Europeia (bloco)"

# Seções da nomenclatura de produtos, com nome curto (o oficial é longo demais para o gráfico)
SECOES = [("Máquinas e aparelhos", "Máquinas e eletrônicos"), ("Produtos das indústrias químicas", "Químicos, remédios e adubos"),
          ("Material de transporte", "Veículos, aviões e navios"), ("Produtos minerais", "Petróleo e minérios"), ("Metais comuns", "Metais, como aço e alumínio"),
          ("Plásticos", "Plásticos e borracha"), ("Instrumentos e aparelhos de", "Instrumentos médicos e de precisão"), ("Matérias têxteis", "Têxteis e roupas"),
          ("Produtos do reino vegetal", "Vegetais, como soja, milho e trigo"), ("Animais vivos", "Carnes, peixes e laticínios"),
          ("Gorduras", "Óleos vegetais e gorduras"), ("Produtos das ind", "Alimentos, bebidas e fumo"),
          ("Peles", "Couros e peles"), ("Madeira", "Madeira"), ("Pastas de madeira", "Celulose e papel"), ("Calçado", "Calçados"),
          ("Obras de pedra", "Vidro, cerâmica e pedras"), ("Pérolas", "Ouro e pedras preciosas"), ("Armas", "Armas e munições"),
          ("Mercadorias e produtos diversos", "Móveis, brinquedos e outros"), ("Objetos de arte", "Arte e antiguidades")]
