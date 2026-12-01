# Relatório de Conceitos de POO Aplicados

Este relatório analisa onde e por que os quatro pilares da Programação Orientada a Objetos (**encapsulamento**, **herança**, **polimorfismo** e **abstração**) foram aplicados no módulo **Soletrando e Braille**, bem como onde foram **deliberadamente evitados**.

## 1. Encapsulamento

**Onde foi aplicado:**
- Campos privados `#` em todas as classes de `public/js/spelling/`, impedindo mutação direta do estado interno (`BrailleCell.#dots`, `SpellingGame.#score`, `SpellingGame.#streak`, `SpellingGame.#recentWords`, `Challenge.#data`).
- Cópias defensivas na entrada e na saída dos objetos: `BrailleCell.dots` devolve `[...this.#dots].sort(...)`, `Challenge` congela os dados com `Object.freeze({ ...data })` e `SpellingGame.startRound()` envia `[...this.#recentWords]` para evitar que o serviço externo altere o histórico interno.
- Regra de domínio encapsulada no modelo Django `SpellingProgress.record_solve()` (`apps/spelling/models.py`), que concentra a atualização de pontuação, recordes, contadores e registro deduplicado de `MasteredWord` dentro do próprio objeto persistido.

```js
// public/js/spelling/braille/BrailleCell.js
export class BrailleCell {
    #dots;
    
    constructor(dots = []) {
        for (const dot of dots) {
            if (!Number.isInteger(dot) || dot < 1 || dot > 6) {
                throw new RangeError(`Ponto Braille inválido: ${dot}`);
            }
        }
        this.#dots = new Set(dots);
    }
    
    get dots() {
        return [...this.#dots].sort((a, b) => a - b);
    }
    ...
}
```

Por que foi aplicado: garante que invariantes (pontos válidos entre 1 e 6, pontuação alterada apenas por `checkAnswer()`, imutabilidade dos dados do desafio) não possam ser violadas por código externo.

## 2. Herança
**Onde foi aplicada:**
- `SpellingChallenge` e `BrailleReadingChallenge` estendem `Challenge` (`public/js/spelling/challenge/`), herdando os dados congelados da palavra (word, definition, example, level) e especializando o comportamento de cada modo.
- FixedScoring e StreakScoring estendem ScoringStrategy (`public/js/spelling/scoring/`).
- LocalProgressStore e ApiProgressStore estendem ProgressStore (`public/js/spelling/progress/`).
- SpellingGame estende EventEmitter (`public/js/spelling/game/SpellingGame.js`) para herdar o mecanismo de publicação/assinatura de eventos (on / emit).
- No backend Django, `GameView(TemplateView)`, `ProgressView(View)` e os modelos `SpellingProgress(models.Model)` / `MasteredWord(models.Model)` herdam o ciclo de requisição e persistência do framework.

```js
// public/js/spelling/challenge/BrailleReadingChallenge.js
export class BrailleReadingChallenge extends Challenge {
    get mode() { return "braille-reading"; }
    ...
    get initialBrailleText() { return this.word; }
    get revealsBrailleLetters() { return false; }
    ...
}
```

Por que foi aplicada: evita duplicar o armazenamento imutável do desafio e o mecanismo de eventos em cada classe, além de explicitar na hierarquia de tipos quais classes podem substituir umas às outras.

## 3. Polimorfismo
**Onde foi aplicado:**
- Entre modos de desafio: `GameController` não contém nenhum `if (mode === "braille-reading")`. Ao iniciar a rodada, ele simplesmente consulta `challenge.prompt`, `challenge.initialBrailleText`, `challenge.revealsBrailleLetters`, `challenge.autoSpeakOnStart`, `challenge.hearPrompt(this.#alphabet)` e `challenge.mirrorsInput`. Cada subclasse de `Challenge` responde à sua maneira.
- Entre estratégias de pontuação: `SpellingGame.checkAnswer()` chama `this.#scoring.pointsFor({ level, streak, hadErrors, mode })` sem saber se está usando `FixedScoring` ou `StreakScoring`.
- Entre repositórios de progresso: `GameController` chama `this.#progressStore.load()` e `saveRound(...)` de forma idêntica para usuários logados (`ApiProgressStore`) e anônimos (`LocalProgressStore`).

```js
// public/js/spelling/ui/GameController.js
const cue = challenge.hearPrompt(this.#alphabet);
...
view.showInstructions(challenge.prompt);
...
view.setHearLabel(cue.buttonLabel);
view.renderBraille(challenge.initialBrailleText, {
    revealLetters: challenge.revealsBrailleLetters,
});
```

Por que foi aplicado: permite trocar regras de pontuação, adicionar novos modos de Braille ou alterar o armazenamento sem modificar `SpellingGame` nem `GameController`

## 4. Abstração
**Onde foi aplicada:**
- Contratos abstratos em JS: como JavaScript não possui palavra-chave abstract nem interface, `Challenge` impede instanciação direta com `if (new.target === Challenge) throw new TypeError(...)`, e `Challenge`, `ScoringStrategy` e `ProgressStore` lançam `Error` nos métodos não sobrescritos.
- Abstração do Braille: `BrailleCell` abstrai a representação matemática dos 6 pontos e a codificação Unicode (0x2800 + mask), enquanto `BrailleAlphabet` esconde a tabela da Grafia Braille Portuguesa atrás de `cellFor()` e `describeWord()`.
- Abstração do DOM em `GameView`: o restante do sistema interage com intenções (`showFeedback`, `onSubmit`, `renderBraille`) em vez de seletores CSS ou nós HTML.

## 5. Onde POO foi deliberadamente NÃO aplicada
Tão importante quanto usar orientação a objetos é evitar abstrações artificiais onde funções simples ou dados estáticos resolvem melhor o problema:
1. `TextNormalizer` (`public/js/spelling/utils/TextNormalizer.js`): implementada apenas com o método estático `normalize(text)`. Não há estado por instância, portanto instanciar `new TextNormalizer()` ou criar uma hierarquia de normalizadores acrescentaria cerimônia sem ganho prático.
2. Raiz de composição (`public/js/game.js`): escrita como um script procedural curto que instancia as dependências e chama `new GameController(...).start()`. Envolver essas 30 linhas em uma classe `GameApp` não traria reuso nem testabilidade adicional.
3. Cliente da API e banco de palavras no backend (`apps/spelling/dicionario_aberto.py` e `apps/spelling/word_bank.py`): optou-se por módulos Python com funções coesas (`pick_word`, `definition`, `challenge`) e uma exceção de domínio (`DicionarioError`), em vez de classes `WordRepository` ou `DicionarioClient` sem estado mutável, seguindo o mesmo estilo adotado nos demais serviços do iZone (`dictionary.py` e `wikipedia.py`).
4. Letras da tabela Braille (`BrailleAlphabet.#DOTS`): as 38 letras (26 base + 12 acentuadas/ç) são entradas congeladas em um objeto literal (`Object.freeze`), criando instâncias de `BrailleCell` sob demanda. Criar uma classe ou registro em banco para cada letra seria over-engineering para um alfabeto fixo.
5. View `challenge(request)` em `apps/spelling/views.py`: mantida como function-based view com `@require_GET` porque atende apenas um método HTTP simples de leitura, enquanto `ProgressView` usou class-based View por tratar GET e POST no mesmo endpoint.
