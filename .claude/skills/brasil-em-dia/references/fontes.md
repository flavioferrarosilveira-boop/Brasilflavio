# Fontes e armadilhas

O módulo de cada assunto em `scripts/` tem os endereços exatos. Esta lista diz onde olhar e o que já deu problema.

| Assunto | Fonte | Módulo | Atenção |
|---|---|---|---|
| Séries nacionais | Banco Central (SGS, Focus) | `config.py`, `coletar.py` | |
| PIB, preços, emprego, estados | IBGE (agregados) | `coletar.py`, `inflacao.py`, `setores.py`, `ramos.py` | 403 significa excesso de pedidos: espere |
| Contas de governos | Tesouro (Siconfi) | `contas.py`, `prefeituras.py`, `arrecadacao.py` | Até 1 ou 2 pedidos por segundo |
| Gasto federal | Portal da Transparência | `orcamento.py`, `poderes.py`, `programas.py` | Arquivos com nomes e CPFs: só totais |
| Dívida pública | Tesouro (relatório mensal) | `divida.py` | O FMI soma também os títulos no Banco Central: número maior |
| Comércio exterior | MDIC (Comex Stat) | `coletar.py`, `brics.py`, `mercosul.py` | Poucos pedidos |
| Emprego com carteira | Ministério do Trabalho (Novo Caged) | `caged.py`, `genero.py` | Lê os relatórios publicados; confira a soma |
| Empresas | Mapa de Empresas | `empresas.py` | Nomes de porte já vieram trocados na fonte |
| Países | FMI e Banco Mundial | `comum.fmi`, `bancos.py`, `dieta.py`, `salario.py` | |
| Leis | Diário Oficial, Câmara, Senado, assembleias | `atos.py`, `senado.py`, `assembleias.py` | Só algumas assembleias publicam dados legíveis |
| Autoridades | Diário Oficial, Câmara, Senado, Wikidata e Commons | `estrutura.py`, `pessoas.json` | Ver abaixo |
| Religião | IBGE (Censo), tabelas 9537, 6417, 10199, 1206, 2103 e 137 | `religiao.py` | Ver abaixo |
| Segurança, ciência, turismo, notícias, commodities | vários | módulo de mesmo nome | |

## Diário Oficial (ministros e STF)

- São três seções de pessoal: `do2`, `do2e` (extra) e `do2esp` (especial). A posse de um governo sai na especial; sem ela, a árvore perde o ministério inteiro.
- O índice do dia corta o texto: abra o decreto.
- O mesmo nome varia nos acentos. "Designar" é substituto em férias, não troca. "Interinamente" não conta como troca.
- Saída de poucos dias, para votar no Congresso, com volta da mesma pessoa, não é troca. A equipe do começo de cada governo também não.
- O Wikidata serve para foto e nascimento, não para dizer quem está no cargo de ministro: fica atrasado.
- O site do STF recusa robôs. A presidência do Supremo é mantida à mão em `scripts/pessoas.json` (campo `stf_presidente`, com validade).

## Censo (religião)

- O Censo 2022 só perguntou a religião a quem tem 10 anos ou mais. Compare sempre com a mesma idade em 2000 e 2010.
- O IBGE publica 2022 em nove grupos. O detalhe (ateus, budistas, judeus...) só existe nos microdados de acesso controlado: os números vêm de reportagem e ficam em `DETALHE`, escritos à mão. Ao sair outro Censo, refaça.
- Não há número por igreja evangélica em 2022, por decisão do IBGE. O último é de 2010, e as subdivisões dos evangélicos não são comparáveis entre os dois.

## Limites conhecidos

- Commons e Wikidata respondem 429 quando há muitos pedidos: pare e deixe o resto para a próxima coleta.
- Os sites que devolvem 403 a robôs ficam de fora. Não simule navegador nem use outro caminho para o mesmo conteúdo.
- Numa sessão na nuvem, o acesso depende dos endereços liberados. Um site bloqueado ali pode funcionar no robô do GitHub; confirme pela aba Fontes depois de publicar.
