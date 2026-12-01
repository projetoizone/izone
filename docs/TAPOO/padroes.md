# Padrões de projeto e trade-offs

## 1. Introdução

Este catálogo descreve os padrões de projeto aplicados na refatoração do jogo de
soletração. Para cada padrão, indica-se o problema que ele resolveu no projeto, as alternativas consideradas, o motivo da escolha e os trade-offs, com trechos reais do código.

[//]: # (A refatoração foi feita sem mudar o comportamento do jogo &#40;ver o relatório de boas práticas&#41;. Por isso, os padrões foram usados para organizar o código que já existia, e não para acrescentar funcionalidades.)

O catálogo começa a partir da refatoração inicial, focada na utilização de práticas de POO para organizar o código que já existia, e depois com a evolução a partir da introdução do segundo modo (`BrailleReadingChallenge`), da segunda estratégia (`StreakScoring`) e da camada de persistência (`ProgressStore`)

Os padrões utilizados são Observer e Strategy, que são padrões de projeto clássicos
(catálogo GoF), e MVC, que é um padrão de arquitetura: ele organiza o código em
camadas, e não resolve um problema de uma única classe como os outros dois. Os três
foram vistos em aula. A injeção de dependência e outras técnicas de organização do
código aparecem no relatório de boas práticas, e não neste catálogo.

## 2. Resumo dos padrões utilizados

| Padrão | Problema no projeto | Alternativa considerada | Trade-off da escolha |
| --- | --- | --- | --- |
| Observer (`EventEmitter`, `SpellingGame`, `GameController`) | O modelo precisa avisar a tela quando uma rodada começa e quando há uma resposta, sem conhecer o DOM | Modelo chamando a vista direto; callbacks no construtor; `EventTarget` nativo | Desacopla o modelo da tela e aceita vários ouvintes, mas o fluxo fica indireto e os nomes de evento são strings sem checagem |
| Strategy (`ScoringStrategy`, `FixedScoring`, `StreakScoring`) | A regra de pontuação precisava variar entre pontuação fixa clássica e bônus por dificuldade/sequência/modo sem alterar `SpellingGame` | Constante numérica; `if/else` por modo e nível dentro de `SpellingGame`; função simples | Respeita o princípio aberto/fechado e permite trocar a regra em tempo de execução, ao custo de mais classes e de passar um objeto de contexto a `pointsFor(context)` |
| Repository / Strategy (`ProgressStore`, `LocalProgressStore`, `ApiProgressStore`) | Persistir o progresso no banco Django para usuários logados e no `localStorage` para visitantes sem acoplar o controlador à origem dos dados | `if (window.user.is_authenticated)` espalhado no `GameController`; exigir login obrigatório para jogar | Isola o acesso a API/CSRF e navegador e facilita testes unitários com dublês, mas exige manter o mesmo contrato JSON nas duas pontas |
| Factory simples / Registro (`ChallengeService.#MODES`) | Instanciar `SpellingChallenge` ou `BrailleReadingChallenge` a partir do modo selecionado sem `if/else` no controlador | Condicional no `GameController` ou no `SpellingGame` para escolher a classe | Centraliza a criação das subclasses em um mapa estático fácil de estender, assumindo que os construtores aceitam o mesmo objeto `data` |
| MVC (`SpellingGame`, `GameView`, `GameController`) | Regras, DOM e eventos estavam misturados num script só | Manter o script procedural; adotar framework de frontend | Cada camada muda e é testada isoladamente (13 testes JS sem DOM), mas aumenta a quantidade de arquivos e exige orquestração explícita no `GameController` |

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

**Onde**: `ScoringStrategy` (contrato), `FixedScoring` e `StreakScoring` (implementações) e `SpellingGame` / `GameController` (quem usa e alterna).

**Problema**: No código original, a regra de pontos estava fixa dentro da classe do jogo (`this.score += 10`). Com a evolução do módulo, passou a ser necessário oferecer tanto a pontuação fixa clássica quanto uma pontuação sensível à dificuldade da palavra, ao modo *Ler Braille* e à sequência de acertos sem erro — permitindo inclusive trocar a regra em tempo de execução pelo seletor da tela.

**Solução no código**:
```js
// ScoringStrategy (contrato)
export class ScoringStrategy {
    pointsFor(_context = {}) {
        throw new Error("pointsFor() deve ser implementado pela subclasse.");
    }
}

// FixedScoring (estratégia clássica)
export class FixedScoring extends ScoringStrategy {
    #points;
    constructor(points = 10) { super(); this.#points = points; }
    pointsFor() { return this.#points; }
}

// StreakScoring (estratégia por nível, modo e sequência)
export class StreakScoring extends ScoringStrategy {
    pointsFor({ level = "facil", streak = 0, hadErrors = false, mode = "spelling" } =
              {}) {
        const base = this.#levelPoints[level] ?? 10;
        const modeExtra = mode === "braille-reading" ? this.#brailleBonus : 0;
        const streakExtra = hadErrors 
            ? 0 
            : Math.min(Math.max(streak - 1, 0) * this.#streakBonus, this.#maxStreakBonus);
        return base + modeExtra + streakExtra;
    }
}

// SpellingGame (consome o contrato sem conhecer a subclasse)
const points = this.#scoring.pointsFor({
    level: this.#current.level, 
    streak: this.#streak, 
    hadErrors: this.#roundHadError, 
    mode: this.#current.mode,
});
this.#score += points;

// GameController (troca a estratégia em tempo de execução)
view.onScoringChange(key => {
    const factory = this.#scoringFactories[key];
    if (factory) this.#game.setScoring(factory());
});
```

**Porque foi escolhido**: Deixa o contrato explícito (pointsFor(context)), exercita abstração e polimorfismo reais e respeita o princípio aberto/fechado: nenhuma nova regra de pontuação exige alterar SpellingGame.

**Trade-offs**:

- Ganho: as duas regras são testadas isoladamente (`challenges_and_scoring.test.mjs`) e podem ser alternadas durante a mesma partida sem reiniciar o jogo.
- Custos: exige definir um objeto de contexto comum `({ level, streak, hadErrors, mode })` que `FixedScoring` ignora; regras futuras que dependam de novos dados (como tempo de resposta) ainda exigirão ampliar esse contexto no `SpellingGame`.

### 3.3 Repository

**Onde:** `ProgressStore` (contrato), `ApiProgressStore` (conta Django), `LocalProgressStore` (navegador), `game.js` (escolha na inicialização) e `GameController` (consumo).

**Problema:** Usuários autenticados devem salvar pontuação, recorde e palavras dominadas no banco de dados (`/spelling/api/progresso`), mas visitantes anônimos também precisam jogar e manter o histórico sem serem obrigados a criar conta. Espalhar `if (window.user.is_authenticated)` pelo controlador misturaria regras de fluxo com HTTP, X-CSRFToken e localStorage.

```js
// ProgressStore (contrato abstrato)
export class ProgressStore {
    load() { throw new Error("load() deve ser implementado pela subclasse."); }
    async saveRound(_entry) { throw new Error("saveRound() deve ser implementado pela subclasse."); }
}

// game.js (escolhe a implementação na composição)
const progressStore = window.user?.is_authenticated && view.progressUrl 
    ? new ApiProgressStore({
        url: view.progressUrl, 
        csrfToken: window.csrftoken || "", 
        initialData: readInitialProgress(),
    }) 
    : new LocalProgressStore();

// GameController (usa o mesmo contrato nos dois cenários)
const updated = await this.#progressStore.saveRound({
    points: result.points, 
    sessionScore: result.score, 
    streak: result.streak, 
    mode: result.challenge.mode, 
    level: result.challenge.level, 
    word: result.challenge.word,
});
this.#view.showProgress(updated);
```

**Porque foi escolhido:** Isola completamente a origem dos dados (API REST Django vs. localStorage) por trás de uma mesma interface assíncrona, permitindo testar a persistência local sem navegador (fakeStorage) e a persistência remota com fetch simulado.

**Trade-offs:**

- Ganho: `GameController` e `SpellingGame` não dependem de autenticação nem de `localStorage`, e o visitante anônimo não sofre falhas de rede nem é bloqueado por login.
- Custos: as duas implementações precisam devolver exatamente o mesmo formato de objeto (`total_score`, `best_session_score`, `best_streak`, `mastered_count`, `braille_words_solved`, `recent_words`) para não quebrar a tela.


### 3.4 Simple Factory

**Onde:** ChallengeService.#MODES (`public/js/spelling/challenge/ChallengeService.js`).

**Problema:** Ao introduzir o modo Ler em Braille (`BrailleReadingChallenge`) além de Ouvir e soletrar (`SpellingChallenge`), algum ponto do sistema precisava decidir qual subclasse de `Challenge` instanciar a partir da escolha do usuário. Colocar `if/else` no `GameController` ou no `SpellingGame` quebraria o baixo acoplamento.

**Solução no código:**

```js
export class ChallengeService {
    static #MODES = Object.freeze({
        spelling: SpellingChallenge, 
        "braille-reading": BrailleReadingChallenge,
    });
    
    async next({ mode = "spelling", level = "facil", exclude = [] } = {}) {
        // ... busca JSON em /spelling/api/desafio ...
        const ChallengeClass = ChallengeService.#MODES[mode] ?? SpellingChallenge;
        return new ChallengeClass(data);
  }
}
```

**Porque foi escolhido:** Como os dois desafios recebem o mesmo objeto data vindo do servidor, uma Simple Factory baseada em mapa estático (#MODES) resolve a criação polimórfica em duas linhas, sem a burocracia de criar uma hierarquia paralela de classes Factory Method.

**Trade-offs:**

- Ganho: `SpellingGame` e `GameController` recebem um `Challenge` pronto sem conhecer `SpellingChallenge` nem `BrailleReadingChallenge`; adicionar um terceiro modo exige apenas uma nova entrada em #MODES.
- Custos: assume que todas as subclasses de `Challenge` compartilham a mesma assinatura de construtor (`new ChallengeClass(data)`). Se um modo futuro exigir dependências extras (como um gerador local específico), será necessário evoluir para fábricas por função ou Factory Method.

### 3.5 MVC

**Onde**: model (`SpellingGame` e as classes de domínio), view (`GameView`,
`BrailleRenderer`) e controller (`GameController`).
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

- Custos: mais classes, mais arquivos e mais ligações a manter; o GameController ainda assume o fluxo de soletração (ouvir e digitar). Um modo novo pode exigir ajustes nele; GameView tem uma API grande, com cerca de vinte métodos. Se crescer mais, pode merecer ser dividida.