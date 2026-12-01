# Relatório de boas práticas

## Conteúdo

1. [Introdução](#1-introdução)
2. [Princípios SOLID](#2-princípios-solid)
3. [Encapsulamento e imutabilidade](#3-encapsulamento-e-imutabilidade)
4. [Separação de responsabilidades](#4-separação-de-responsabilidades)
5. [Baixo acoplamento e coesão](#5-baixo-acoplamento-e-coesão)
6. [Reuso de código](#6-reuso-de-código)
7. [Tratamento de erros](#7-tratamento-de-erros)
8. [Nomenclatura](#8-nomenclatura)
9. [Acessibilidade como requisito de design](#9-acessibilidade-como-requisito-de-design)
10. [Organização em módulos](#10-organização-em-módulos)
11. [Comentários e documentação](#11-comentários-e-documentação)

## 1. Introdução

O jogo de soletração do projeto iZone tem o objetivo de ensinar Braille. O servidor sorteia uma palavra do Dicionário Aberto, o jogador ouve a palavra, digita a resposta e vê, ao mesmo tempo, as celulas Braille correspondentes ao que está digitando.

O game.js original era um único script, com funções soltas, variáveis globais de DOM e apenas uma classe (SpellingGame). Ele foi refatorado para orientação a objetos e depois separado em módulos ES (módulos ECMA Script), com uma classe por arquivo. A refatoração foi feita sem alterar o comportamento do jogo: os textos, a pontuação, o foco e as mensagens de erro continuam os mesmos do original.

Este relatório indica, para cada prática, a classe ou o módulo em que ela foi aplicada. Os nomes de arquivo seguem a estrutura de pastas adotada em js/spelling/ (um arquivo por classe, com o nome da classe).

### Visão Geral das classes

| Camada | Classes |
|---|---|
| Utilitários | `TextNormalizer`, `EventEmitter` |
| Braille | `BrailleCell`, `BrailleAlphabet`, `BrailleRenderer` |
| Desafios | `Challenge`, `ChallengeService`, `SpellingChallenge`, `BrailleReadingChallenge` |
| Pontuação | `ScoringStrategy`, `FixedScoring`, `StreakScoring`|
| Voz | `SpeechService` |
| Modelo de jogo | `SpellingGame` |
| Interface | `GameView`, `GameController` |
| Montagem | `game.js` (entrada) |
| Persistência | `ProgressStore`, `LocalProgressStore`, `ApiProgressStore` |

## 2. Princípios SOLID

### 2.1 Responsabilidade Única

No código original, o mesmo arquivo misturava a requisição ao servidor (`getNextChallenge`), a voz (`speak` e `speakWord`), o desenho do Braille (`renderBraille`), as regras do jogo (`SpellingGame`) e a manipulação do DOM. Na versão refatorada, cada classe tem um único motivo para mudar:

- `BrailleAlphabet`: só guarda a tabela de pontos de cada letra e cria as celas.
 	
- `BrailleCell`: representa uma célula de seis pontos.
 	
- `BrailleRenderer`: só desenha celas no DOM.
 	
- `ChallengeService`: só conversa com o servidor.
 	
- `SpeechService`: só cuida da voz.
 	
- `SpellingGame`: só guarda as regras e o estado (pontuação, rodada, desafio atual), sem tocar no DOM.
 	
- `GameView`: só lê e escreve elementos da página.
 	
- `GameController`: só liga eventos da tela ao modelo e o modelo à tela.

### 2.2 Aberto para extensão, fechado para modificação

`SpellingGame` trabalha com `Challenge` e `ScoringStrategy` sem conhecer as subclasses. Para criar um novo modo de jogo (por exemplo, ler Braille e digitar a palavra), basta uma nova subclasse de `Challenge` que implemente `check()`. Para criar uma nova regra de pontos, basta uma subclasse de `ScoringStrategy`, passada no construtor em game.js:

`new SpellingGame({ service, scoring: new FixedScoring(10) })`

Nenhuma dessas mudanças exige alterar `SpellingGame`. Essa extensibilidade foi exercitada na prática com a adição de `BrailleReadingChallenge` (novo modo de leitura Braille), `StreakScoring` (pontuação por dificuldade e sequência) e das implementações `LocalProgressStore` e `ApiProgressStore` sob `ProgressStore`, sem precisar alterar a lógica de rodadas de `SpellingGame`.

### 2.3 Substituição de Liskov

`SpellingChallenge` cumpre o contrato de `Challenge`: `check(answer)` recebe uma string e devolve um booleano. Em `SpellingGame.checkAnswer`, a chamada `this.#current.check(answer)` funciona sem saber qual subclasse está por trás. O mesmo vale para `FixedScoring` em relação a `ScoringStrategy`, cujo método `pointsFor()` devolve um número. Os métodos das classes abstratas lançam erro quando não são implementados, o que evita uma subclasse incompleta passar despercebida.

### 2.4 Segregação de interfaces

JavaScript não tem interfaces, mas os contratos foram mantidos pequenos:

- `ScoringStrategy` exige um único método, `pointsFor()`.
 	
- `Challenge` expõe apenas leitores (`word`, `definition`, `example`) e `check()`.
 	
- `SpeechService` exige no construtor só dois callbacks, `onStatus` e `onError`.
 	
- `GameView` oferece métodos de intenção (`onSubmit`, `onInput`, `onHear`, `onNext`) em vez de entregar elementos do DOM ao controlador.

### 2.5 Inversão de dependência

- `SpellingGame` recebe service e scoring pelo construtor. Ele não cria o `ChallengeService` nem chama fetch diretamente

- `SpeechService` não conhece o DOM: recebe `onStatus` e `onError` e quem decide o que mostrar é `game.js`.

- `GameController` recebe `game`, `view`, `speech`, `alphabet`, `scoringFactories` e `progressController` já prontos.

- O arquivo `game.js` é a raiz de composição: é o único lugar que cria as instâncias concretas e as conecta.

## 3. Encapsulamento e imutabilidade

- **Campos privados (#)** em todas as classes. Exemplo: `BrailleCell.#dots` só é acessado por dots (que devolve uma nova lista ordenada), `has()` e `toUnicode()`. Em `SpellingGame`, `#score`, `#current` e `#answered` só são lidos de fora por getters, e somente `checkAnswer()` altera a pontuação.
 	
- **Imutabilidade**: `Challenge` guarda os dados com `Object.freeze({ ...data })`, e a tabela de letras de `BrailleAlphabet` é congelada. Além disso, `SpellingGame.startRound()` envia uma cópia defensiva (`exclude: [...this.#recentWords]`) para impedir vazamento de referência da lista privada de histórico (bug detectado e corrigido pelos testes unitários em JS).
 	
- **Validação no construtor**: `BrailleCell` lança `RangeError` se um ponto não for um inteiro de 1 a 6, e `Challenge` impede a instanciação direta com `new.target`.

## 4. Separação de responsabilidades

| Papel | Classes |
| --- | --- |
| Modelo | `SpellingGame`, `Challenge`, `BrailleCell`, `BrailleAlphabet` e `ScoringStrategy` |
| Visão | `GameView`, `BrailleRenderer` |
| Controlador | `GameController` |
| Serviços | `ChallengeService`, `SpeechService` |
| Persistência | `ProgressStore`, `LocalProgressStore`, `ApiProgressStore`|

`SpellingGame` não acessa document em nenhum momento, e `GameView` não contém regra de jogo. Dentro do Braille, os dados (`BrailleAlphabet`) ficam separados do desenho (`BrailleRenderer`), o que permite mudar um sem mexer no outro.

## 5. Baixo acoplamento e coesão

**Acoplamento**: O modelo avisa o resto do sistema por eventos, usando o padrão Observer (`EventEmitter`): `SpellingGame` emite `roundStarted` e `answered`, e o `GameController` se inscreve com `on()`. O modelo não conhece o controlador. As dependências seguem uma única direção: o controlador depende do modelo, da visão e da voz, e o modelo depende do serviço, da pontuação e do desafio. Não há dependência circular entre os módulos.

**Coesão**: Cada classe trata de um único assunto. `SpeechService`, por exemplo, concentra tudo o que é voz: a verificação de suporte (supported), o `say()`, o `speakWord()` e o tratamento dos erros de fala. Antes, essa lógica estava espalhada entre funções soltas e variáveis globais (`currentUtterance`, `canSpeak`).

## 6. Reuso de código

- `TextNormalizer.normalize()` concentra a normalização de texto. Antes, as mesmas chamadas de normalize e `toLocaleLowerCase("pt-BR")` eram escritas duas vezes dentro de `checkAnswer`, uma para a resposta e outra para a palavra esperada. Agora `SpellingChallenge.check()` e `BrailleReadingChallenge.check()` chama o método para os dois lados.
 	
- `GameView.#focusIfLost()` é compartilhado por `focusAnswerIfLost()` e `focusNextIfLost()`.
 	
- `SpeechService.say()` é usado por `speakWord()` e pelo `GameController` nas falas de acerto e de erro.
 	
- **Mensagens e valores fixos viraram constantes nomeadas**: `ChallengeService.LOAD_ERROR` e `SpeechService.NO_SPEECH`.

## 7. Tratamento de erros

Os erros são tratados nos pontos em que o sistema encontra o que vem de fora (rede, voz, entrada do jogador), com mensagens escritas para serem mostradas na página. Os detalhes técnicos vão só para o console.

| Borda | Onde | Tratamento |
| --- | --- | --- |
| Rede e servidor | `ChallengeService.next()` | try/catch no fetch (vira LOAD_ERROR); `response.json().catch(() => ({}))` para resposta que não é JSON; valida `response.ok` e `typeof data.word === "string"`; usa a mensagem do servidor (data.error) quando existe |
| Exibição da falha | `GameController.#loadRound()` | try/catch/finally: mostra error.message, oferece o botão "Tentar novamente", registra com `console.error` e restaura o botão de ouvir no finally |
| Voz indisponível ou com erro | `SpeechService.speakWord()` | sem voz, mostra NO_SPEECH; no evento error, ignora interrupted e canceled (outra fala assumiu), trata not-allowed com mensagem própria e usa uma mensagem genérica para os demais |
| Resposta fora de hora | `SpellingGame.checkAnswer()`| devolve `{ status: "invalid" }` quando não há desafio ou a rodada já foi respondida; o controlador mostra a mensagem, sem lançar exceção |
| Dado inválido | `BrailleCell` (construtor) | RangeError para ponto fora de 1 a 6 |
| Caractere sem Braille | `BrailleRenderer.#unsupportedElement()` | não inventa uma representação; mostra o caractere com aria-label informando que não há Braille disponível |
| Uso incorreto de classe abstrata | `Challenge` e `ScoringStrategy` | erro explícito ao instanciar Challenge diretamente ou ao chamar um método não implementado |
| Persistência local | `LocalProgressStore`| `try/catch` em `JSON.parse` e `setItem` para lidar com armazenamento corrompido ou bloqueado|
| API de progresso | `ProgressView.post` em `apps/spelling/views.py`| exige usuário autenticado (`401`), valida JSON, limita `points <= 50` (rejeitando booleanos disfarçados de `int`), valida `mode` e tamanho de `word` (`400`)|

## 8. Nomenclatura

- **Classes** em PascalCase e com sufixo que indica o papel: ChallengeService, 	BrailleRenderer, GameView, 	GameController, ScoringStrategy.
 	
- **Métodos** em camelCase e começando com verbo: startRound, checkAnswer, 	speakWord, renderBraille, showFeedback.
 	
- **Eventos de interface** com prefixo on: onSubmit, onInput, 	onHear, onNext; e métodos privados de reação como #onRoundStarted e #onAnswered.
 	
- **Constantes** em UPPER_SNAKE_CASE: LOAD_ERROR, 	NO_SPEECH.
 	
- **Idioma**: identificadores em inglês e textos mostrados ao jogador em português.

## 9. Acessibilidade como requisito de design

Como o projeto trata de Braille, a acessibilidade foi tratada como requisito, e não como detalhe:

- `BrailleRenderer.#cellElement()` usa `role="img"` e aria-label 	descrevendo a letra e os pontos (por exemplo, "b: pontos 1, 2"), e marca cada ponto com aria-hidden, para o leitor de tela não ler cada um separadamente.
 	
- `GameView.#focusIfLost()` só move o foco quando ele foi perdido, para não tirar a pessoa do lugar em que ela está na página.
 	
- O aviso "Tocando a palavra…" (showHearStatus) é apenas visual, para não competir com o leitor de tela, enquanto os erros vão para o #feedback, que é lido.

## 10. Organização em módulos

- Um arquivo 	por classe, com o nome da classe, agrupados por assunto em subpastas (braille, 	challenge, scoring, speech, game, ui, 	utils).
 	
- Exports nomeados e imports com caminho relativo e extensão .js.
 	
- game.js como único ponto de entrada, carregado com type="module".
 	
- Sem dependência circular entre os módulos.

## 11. Comentários e documentação

Os comentários no código explicam o porquê das decisões. Exemplos: o motivo de não inventar Braille para caracteres não suportados, o motivo de o aviso de voz ser só visual, e o motivo de tratar o erro not-allowed do Chrome com uma mensagem específica. O arquivo de entrada traz um cabeçalho com a organização das camadas, e o diagrama de classes (UML) acompanha este relatório.



















