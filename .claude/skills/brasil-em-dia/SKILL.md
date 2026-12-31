---
name: brasil-em-dia
description: Mantém e amplia o site Brasil em Dia (painel público da economia e do governo do Brasil, no GitHub Pages, atualizado por robô com dados oficiais). Use sempre que o pedido envolver esse site ou o repositório Brasilflavio, mesmo sem citar o nome - criar ou mudar uma aba, incluir indicador, país, estado ou gráfico, mexer no menu, no design ou na Visão geral, conferir por que não atualizou, corrigir uma fonte que falhou, publicar ou explicar um número do painel. Use também para montar um painel parecido com dados oficiais brasileiros (IBGE, Banco Central, Tesouro, Diário Oficial).
---

# Brasil em Dia

Site: https://flavioferrarosilveira-boop.github.io/Brasilflavio/
Repositório: `flavioferrarosilveira-boop/Brasilflavio`, ramo único e padrão `claude/sweet-carson-kgxj48`.

O painel mostra o país "como se a pessoa fosse o governante": o que melhorou, o que piorou e por quê. Quem pede não é da área técnica e costuma ler no celular. Responda em português do Brasil, curto, em linguagem comum, sem nomes de arquivos nem de ferramentas.

## Regras que valem sempre

1. **Nunca inventar dado.** Todo número vem de fonte oficial ou reconhecida, com link, dizendo o que mede e de que período é. Sem fonte, a tela avisa que falta. Estimativa e projeção aparecem com esse nome. Se um número não puder ser conferido, diga isso na resposta.
2. **Tudo se atualiza sozinho.** Dado novo entra pelo robô, não digitado na página. Quando algo só puder ser mantido à mão, avise a pessoa e diga até quando vale.
3. **Fonte que falha não apaga nada.** Fica o último dado válido, e a aba Fontes mostra a falha.
4. **Nenhuma lista abre com um lugar já escolhido.** O seletor começa em "Escolha…", porque abrir em São Paulo incomodou.
5. **Menu:** Visão geral, Estrutura do governo, depois os assuntos em ordem alfabética; Leis nos estados, Leis e atos e Fontes ficam no fim. O código já ordena.
6. **O design atual fica.** Cores da bandeira, sóbrio, com bandeiras ao lado de estados e países. Dois redesenhos foram recusados. Não troque o visual sem pedido e evite cara de modelo pronto de inteligência artificial.
7. **Fácil de achar e sem excesso de detalhe.** Comece a aba pela resposta, em uma frase. O detalhe vai dentro de "Ver…".
8. **Não contornar bloqueio de site,** limite de acesso nem verificação de segurança. Procure outra fonte oficial ou diga o que faltou. Nunca grave nomes, CPFs ou linhas de pessoas comuns: só totais.
9. **Só diga que está pronto depois de ver no ar.** Publicar leva alguns minutos.

## Como o site é feito

- `scripts/coletar.py` chama um módulo por assunto (`scripts/<assunto>.py`), que grava `data/<assunto>.json`. Só a biblioteca padrão do Python.
- `scripts/config.py` lista os indicadores simples: para mais um, basta uma linha.
- `index.html` carrega os arquivos de `assets/`, sem etapa de montagem. `app.js` tem o menu e a Visão geral; cada aba grande tem o próprio arquivo. Todos dividem o mesmo espaço de nomes, então nome repetido quebra o site inteiro.
- `.github/workflows/atualizar.yml` coleta, testa, grava em `data/` e publica. Só o que está em `data/` é salvo pelo robô.
- `scripts/precisa.py` decide se é hora de coletar (depois de 5h, 12h e 18h40 de Brasília).

## Passo a passo de uma mudança

1. Atualize a cópia: `git pull --no-rebase --no-edit`. O robô grava dados várias vezes por dia.
2. Leia uma aba parecida antes de escrever. `assets/divida.js` com `scripts/divida.py` é um bom modelo.
3. Para aba nova ou fonte nova, leia `references/nova-aba.md`: lista todos os pontos de ligação e as funções prontas. Para saber onde buscar um dado e quais armadilhas cada fonte tem, leia `references/fontes.md`.
4. Confira tudo:
   ```bash
   node .claude/skills/brasil-em-dia/scripts/verificar.js
   ```
   Roda os testes, procura nomes repetidos no código e abre todas as abas no celular e no computador, atrás de erro, tela vazia, `NaN` e texto que passa da largura.
   Se a skill estiver instalada fora do repositório, use o caminho dela e rode na raiz do repositório.
5. Fotografe a aba alterada e **olhe as imagens**, no celular, no escuro e no computador. O conferidor não vê texto espremido, linha torta nem frase errada:
   ```bash
   node .claude/skills/brasil-em-dia/scripts/verificar.js --fotos <aba> <pasta-temporaria>
   ```
6. Releia cada frase contra os números. Uma explicação plausível pode estar errada: "ano de eleição tem mais trocas" caiu ao comparar 2021 com 2022.
7. Publique: commit, `git pull --no-rebase --no-edit`, push no ramo. Se houver conflito em `data/*.json`, resolva o arquivo e conclua a junção. Não abra pull request sem pedido.
8. Espere a publicação terminar, abra o endereço público e confira a aba e `data/status.json`.
9. Responda com o link da aba (`#nome`), o que ela mostra, os números principais e o que tem limite.

## Quando "não atualizou"

Veja `gerado_em` em `data/status.json` no site e as execuções do fluxo com `event=schedule`. O GitHub atrasa os horários marcados: aqui já foram de 4 a 7 horas. Por isso o robô tenta duas vezes por hora. Lembre que cada dado tem seu ritmo: o dólar é diário, a inflação mensal, o PIB trimestral. Fonte com falha isolada costuma voltar na coleta seguinte; compare com as anteriores no histórico de `data/status.json` antes de mudar o código.
