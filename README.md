# Brasil em Dia: indicadores de evolução econômica

Painel da economia do Brasil e dos estados, atualizado três vezes por dia (depois das 5h, das 12h e das 18h40 de Brasília) com dados oficiais.

| Aba | O que mostra |
|---|---|
| Visão geral | Se o país está avançando, com o que melhorou e o que piorou |
| Este ano × ano anterior | Cada indicador contra o mesmo período do ano anterior |
| Próximos 4 anos | Projeções do mercado (Focus) e do FMI, e o diário desde 27/12/2026 |
| Estrutura do governo | Árvore com presidente, ministros, Congresso e STF, com fotos, e quantas trocas houve por ano |
| Religião | Todas as religiões do país, segundo o Censo do IBGE: Brasil, estados, idade, sexo, cor e estudo |
| Dívida pública | Tamanho, juros, por que cresce, efeito na economia, donos dos títulos e G20 |
| Aeroespacial | Gasto público com foguetes, satélites e bases, ano a ano e em outros países |
| Gasto do governo | Para onde vai o dinheiro federal: saúde, educação, Previdência, juros e demais áreas |
| Contas dos estados | Dívida, servidores, resultado, investimento, ICMS e gasto por área de cada estado |
| Pobreza e fome | Pobreza, extrema pobreza, fome e desigualdade por estado |
| Bolsa e risco-país | Ibovespa, nota de crédito do Brasil, juros de 10 anos e o antigo EMBI+ |
| Estados | Mapa, ranking, estados mais pobres e ficha de cada um |
| Inflação | Alta e peso de cada grupo, preços do dia a dia, busca por produto e regiões |
| Emprego | Contratações, demissões e vagas com carteira por setor e por estado (Novo Caged) |
| Setores | Agropecuária, indústria e serviços: peso, crescimento, emprego, salário e cada ramo |
| Cesta básica | Preço nas capitais, peso no salário mínimo e custo da comida na América do Sul, Mercosul, G20 e BRICS |
| Salário mínimo | Evolução desde 1994, inflação, cesta básica e o mínimo de outros países com a paridade do poder de compra |
| Reforma tributária | O que sai e o que entra, etapas até 2033, alíquotas de 2027, devolução a famílias de baixa renda e novidades do dia |
| Mercosul | Comércio do Brasil com os sócios, economia de cada membro e situação do bloco |
| Comércio exterior | Importação e exportação por país, produto e estado |
| Brasil no G20 | Posição do Brasil entre os 19 países do G20, com a União Europeia como referência |
| Indicadores | Histórico de todas as séries |
| Leis e atos | Diário Oficial, Câmara e Senado (com placar), por tema econômico, e medidas provisórias em vigor |
| Leis nos estados | Projetos com tema econômico nas assembleias que publicam dados legíveis |
| Fontes e método | Cálculo da nota e situação de cada coleta |

## Como funciona

`.github/workflows/atualizar.yml` roda `scripts/coletar.py`, grava os arquivos em `data/` e publica no GitHub Pages. Se uma fonte falhar, o último dado válido é mantido.

Fontes: Banco Central (SGS e Focus), IBGE, Receita Federal, Tesouro Nacional (Siconfi), MDIC (Comex Stat), Diário Oficial da União, Câmara dos Deputados, Senado Federal, B3, Ipeadata, FMI e Banco Mundial.

Para incluir um indicador, acrescente uma linha em `scripts/config.py`.

## Rodar no computador

```bash
python scripts/coletar.py
```

```bash
python -m http.server 8000
```
