# Padrões de projeto e trade-offs

## 1. Introdução

Este catálogo descreve os padrões de projeto aplicados na refatoração do jogo de
soletração. Para cada padrão, indica-se o problema que ele resolveu no projeto, as alternativas consideradas, o motivo da escolha e os trade-offs, com trechos reais do código.

A refatoração foi feita sem mudar o comportamento do jogo (ver o relatório de boas
práticas). Por isso, os padrões foram usados para organizar o código que já existia, e não
para acrescentar funcionalidades.

Os padrões utilizados são Observer e Strategy, que são padrões de projeto clássicos
(catálogo GoF), e MVC, que é um padrão de arquitetura: ele organiza o código em
camadas, e não resolve um problema de uma única classe como os outros dois. Os três
foram vistos em aula. A injeção de dependência e outras técnicas de organização do
código aparecem no relatório de boas práticas, e não neste catálogo.

## 2. Resumo dos padrões utilizados

| Padrão | Problema no projeto | Alternativa considerada | Trade-off da escolha
| --- | --- | --- | --- |
| Observer (`EventEmitter`, `SpellingGame`,
`GameController`) | O modelo precisa avisar a tela quando uma rodada começa e quando há uma resposta, sem
conhecer o DOM | Modelo chamando a vista direto; callbacks no construtor; `EventTarget` nativo | Desacopla o modelo da tela e aceita vários ouvintes, mas o fluxo fica indireto e os nomes de evento são
strings sem checagem |
| Strategy (`ScoringStrategy`, `FixedScoring`) | A regra de pontuação (`score += 10`) estava fixa dentro da classe do jogo | Constante numérica; `if/else` por dificuldade;
passar uma função | Permite trocar a regra sem alterar
SpellingGame , mas hoje há uma só implementação: mais
estrutura do que a necessidade atual |
| MVC ( `SpellingGame` , `GameView` , `GameController` ) | Regras, DOM e eventos estavam misturados num script só | Manter o script
procedural; framework | Cada parte pode mudar sozinha, mas há mais classes e arquivos, e o controlador assume
o fluxo de soletração |

## 3. Detalhamento dos padrões utilizados

### 3.1 Observer

**Onde**: `EventEmitter` (utilitário), `SpellingGame` (publica os eventos) e `GameController` (se inscreve).

**Problema**: Quando uma rodada começa ou o jogador responde, a tela precisa mudar
(mostrar feedback, pontuação, botão de próxima palavra). No script original, o tratador do
formulário lia o resultado de checkAnswer e mexia no DOM diretamente. A lógica do jogo
e a tela ficavam presas uma à outra.

**Solução no código**
```js
// EventEmitter
emit(event, payload) {
for (const listener of this.#listeners.get(event) ?? []) listener(payload);
}
// SpellingGame (publica)
this.emit("roundStarted", this.#current);
// GameController (assina)
game.on("roundStarted", challenge => this.#onRoundStarted(challenge));
game.on("answered", result => this.#onAnswered(result));
```
**Por que foi escolhido**: Um emissor próprio tem cerca de 15 linhas, não depende do DOM,
entrega o dado direto ao ouvinte e deixa o padrão explícito no código, o que ajuda na
disciplina.

**Trade-offs**

- Ganho: o modelo não conhece o controlador e pode ter vários ouvintes.

- Custos: o fluxo fica indireto, e é mais difícil seguir o caminho de uma ação lendo o
código; os nomes dos eventos são strings. Um erro de digitação não gera erro, o ouvinte simplesmente nunca é chamado; checkAnswer tanto devolve o resultado quanto emite o evento. O retorno só é
usado de fato para o caso invalid , o que cria dois caminhos para a mesma informação;

- Observação: on() devolve uma função para cancelar a inscrição, mas o projeto ainda
não a usa.

### 3.2 Strategy

**Onde**: `ScoringStrategy` (contrato), `FixedScoring` (implementação) e `SpellingGame` (quem usa).

**Problema**: No código original, a regra de pontos estava escrita dentro da classe do jogo (`this.score += 10`). Mudar a regra significava editar SpellingGame.

**Solução no código**

```js
// antes (game.js original)
this.score += 10;
// depois
class FixedScoring extends ScoringStrategy {
#points;
constructor(points = 10) { super(); this.#points = points; }
pointsFor() { return this.#points; }
}
// SpellingGame
this.#score += this.#scoring.pointsFor();
// game.js
scoring: new FixedScoring(10)
```

**Por que foi escolhido**: O padrão deixa o contrato explícito ( pointsFor ), exercita
abstração e polimorfismo e prepara o jogo para novas regras sem alterar SpellingGame .

**Trade-offs**:

- Ganho: respeita o princípio aberto/fechado e a regra pode ser testada isoladamente.
- Custos: duas classes para algo que antes era um número. Com uma única implementação, o padrão está à frente da necessidade atual; `pointsFor()` hoje não recebe nenhum dado. Uma regra com penalidade por
erro exigiria mudar a assinatura e o que o jogo repassa.

### 3.3 MVC

**Onde**: model ( SpellingGame e as classes de domínio), view ( GameView ,
BrailleRenderer ) e controller ( GameController ).
**Problema**: O script original juntava, no mesmo arquivo, a busca no DOM, os tratadores de eventos e as regras do jogo. Só SpellingGame era classe.

**Solução no código**

```js
// GameView: só mexe no DOM
showFeedback(text) { this.#feedback.textContent = text; }
// SpellingGame: não conhece o DOM
checkAnswer(answer) { /* confere, atualiza a pontuação e emite "answered" */
}
// GameController: liga os dois
view.onSubmit(answer => this.#submit(answer));
```

**Trade-offs**

- Ganho: cada parte pode mudar ou ser testada sem as outras. O modelo roda sem DOM.

Custos: mais classes, mais arquivos e mais ligações a manter; o GameController ainda assume o fluxo de soletração (ouvir e digitar). Um
modo novo pode exigir ajustes nele; GameView tem uma API grande, com cerca de vinte métodos. Se crescer mais, pode merecer ser dividida.