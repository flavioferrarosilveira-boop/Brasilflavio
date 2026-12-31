# Criar uma aba

Exemplo com `clima` / "Clima". Conteúdo: 1. Coleta · 2. Tela · 3. Ligações · 4. Funções prontas · 5. Cuidados.

## 1. Coleta: `scripts/clima.py`

```python
"""Aba Clima: o que mede e de onde vem → data/clima.json."""
from comum import baixar_json, gravar, ler

def coletar(status):
    try:
        dados = baixar_json("https://…")
        if not dados.get("itens"):            # confere antes de gravar por cima
            raise RuntimeError("a fonte mudou de formato")
        gravar("clima.json", {"mes": "2026-11", "fonte": "https://…", "itens": dados["itens"]})
        status("Órgão: o que foi lido", True, "novembro de 2026")
    except Exception as e:
        status("Órgão: o que foi lido", False, str(e) or repr(e))
```

- Uma chamada de `status` por fonte: é o que aparece na aba Fontes.
- Confira soma, mês e formato antes de gravar. Planilha oficial muda sem aviso.
- Com várias fontes, parta de `ler("clima.json", {})` e troque só a parte que funcionou.
- `comum.baixar` tenta de novo e desiste de servidor fora do ar. A coleta toda tem 8 minutos.

## 2. Tela: `assets/clima.js`

```js
"use strict";
function climaResumo() { const C = D.clima; if (!C) return null; return `Frase com o número principal e o período.`; }
function clima() {
  const C = D.clima; if (!C) return [h("h1", {}, "Clima"), vazio()];
  return [h("h1", {}, "Clima"), h("p", { class: "guia" }, "O que a aba responde, em uma frase."),
    irPara([["cli-a", "Parte A"], ["cli-b", "Parte B"]]),
    h("h2", { id: "cli-a" }, "Parte A"), h("div", { class: "grade kpi" }, cartaz("Nome", "42", "nov 2026")),
    bloco("Título do gráfico", "O que mede, unidade e período.", barras({ titulo: "…", fmt: v => nf(v), itens: [{ nome: "Brasil", valor: 1, destaque: true }] })),
    h("p", { class: "fraco peq" }, "Fonte: ", elo("Órgão", C.fonte), ".")];
}
```

A função devolve a lista de elementos; `null` é ignorado. Estado de seletor fica em `let` fora da função e a tela se redesenha com `desenhar(false)`.

## 3. Ligações (todas são necessárias)

| Arquivo | O que fazer |
|---|---|
| `assets/app.js` | item em `ABAS`; frase curta em `SOBRE`; função em `TELAS`; nome do JSON na lista de carga do fim do arquivo; item na lista de resumos da Visão geral |
| `index.html` | `assets/clima.js` antes de `app.js` |
| `scripts/coletar.py` | `import` e linha em `blocos` |
| `scripts/teste_avaliacao.py` | testes do leitor: formato certo, formato quebrado e conta principal |
| `README.md` | linha na tabela de abas |

## 4. Funções prontas

- Texto e número: `valor(v, "R$ mi")`, `nf(v, casas)`, `pctS(v)`, `dt("2026-12-31")`, `mesAno("2026-11")`, `ult(objeto)`, `nomes(lista)`.
- Blocos: `h(tag, atributos, …filhos)`, `cartaz`, `bloco`, `tabela(cab, linhas, "estreita")`, `elo`, `irPara`, `vazio`, `bandeira("Brasil")`.
- Gráficos: `linhas({titulo, rotulos, series: [{nome, cor, valores}], fmt, tickX})` e `barras({titulo, itens, fmt})`; já trazem dica ao tocar e, nas linhas, a tabela.
- Escolha: `seletor(rótulo, opções, atual, aoMudar)` e `so(escolha, aviso, () => …)`, que só mostra depois de escolher.
- Mapa: `mapaBrasil`.
- Cores: `--s1` verde, `--s2` âmbar, `--s3` azul, `--s4` roxo. Bom e ruim têm cores próprias (`--bomtx`, `--ruimtx`) e sempre vêm com sinal ou palavra, nunca só cor.

## 5. Cuidados

- Nada de dois eixos no mesmo gráfico. Marcas finas; legenda a partir de duas séries.
- Tabela só de texto corta no celular: use `ul.lista`.
- Compare dinheiro de anos diferentes sem a inflação. Compare países em % do PIB, por pessoa ou pela paridade do poder de compra.
- Compare com o mesmo período do ano anterior, não com o mês anterior.
- O que a conta deixa de fora precisa estar escrito perto do número.
- Imagens: só de uso livre, com crédito. Pessoas são identificadas pelo cadastro (nome completo e código no Wikidata), nunca pela aparência; sem certeza, mostre as iniciais.
