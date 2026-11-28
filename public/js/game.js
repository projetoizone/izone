"use strict";

/* =============================================================================
 * Jogo de soletração com Braille — versão TAPOO
 *
 * Refatoração pura: o comportamento é o mesmo do game.js original.
 *
 * Organização:
 *   Utilitários ....... TextNormalizer, EventEmitter (Observer)
 *   Braille ........... BrailleAlphabet, BrailleCell, BrailleRenderer
 *   Desafios .......... Challenge (abstrata) -> SpellingChallenge, ChallengeService
 *   Pontuação ......... ScoringStrategy -> FixedScoring (Strategy)
 *   Voz ............... SpeechService
 *   Modelo ............ SpellingGame (emite eventos)
 *   Interface ......... GameView (DOM) e GameController (liga tudo)
 *
 * A palavra vem do servidor, que consulta o Dicionário Aberto
 * (apps/spelling/dicionario_aberto.py).
 * ========================================================================== */


/* ----------------------------------------------------------------------------
 * Utilitários
 * -------------------------------------------------------------------------- */

class TextNormalizer {
  // NFC une letra + acento combinante; depois, minúsculas pt-BR.
   static normalize(text) {
      return text.normalize("NFC").toLocaleLowerCase("pt-BR");
   }
}

// Observer: quem quiser saber o que acontece no jogo se inscreve com on().
class EventEmitter {
   #listeners = new Map();

   on(event, listener) {
      if (!this.#listeners.has(event)) this.#listeners.set(event, new Set());
      this.#listeners.get(event).add(listener);
      return () => this.#listeners.get(event).delete(listener); // cancela a inscrição
   }

   emit(event, payload) {
      for (const listener of this.#listeners.get(event) ?? []) listener(payload);
   }
}


/* ----------------------------------------------------------------------------
 * Braille
 * -------------------------------------------------------------------------- */

// Uma cela Braille: 6 pontos numerados 1-3 (coluna esquerda) e 4-6 (direita).
class BrailleCell {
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

   has(dot) {
     return this.#dots.has(dot);
   }

   // Caractere Unicode da cela (bloco Braille Patterns, U+2800–U+283F).
   toUnicode() {
     const mask = this.dots.reduce((m, dot) => m | (1 << (dot - 1)), 0);
     return String.fromCodePoint(0x2800 + mask);
   }
}

// Tabela de pontos por letra. Cria as celas e diz o que é suportado.
class BrailleAlphabet {
   static #DOTS = Object.freeze({
      a: [1],
      b: [1, 2],
      c: [1, 4],
      d: [1, 4, 5],
      e: [1, 5],
      f: [1, 2, 4],
      g: [1, 2, 4, 5],
      h: [1, 2, 5],
      i: [2, 4],
      j: [2, 4, 5],
      k: [1, 3],
      l: [1, 2, 3],
      m: [1, 3, 4],
      n: [1, 3, 4, 5],
      o: [1, 3, 5],
      p: [1, 2, 3, 4],
      q: [1, 2, 3, 4, 5],
      r: [1, 2, 3, 5],
      s: [2, 3, 4],
      t: [2, 3, 4, 5],
      u: [1, 3, 6],
      v: [1, 2, 3, 6],
      w: [2, 4, 5, 6],
      x: [1, 3, 4, 6],
      y: [1, 3, 4, 5, 6],
      z: [1, 3, 5, 6]
  });

   isSupported(character) {
      return this.cellFor(character) !== null;
   }

  // Devolve uma BrailleCell, ou null se o caractere ainda não é suportado.
   cellFor(character) {
      const dots = BrailleAlphabet.#DOTS[character];
      return dots ? new BrailleCell(dots) : null;
   }
}

// Desenha celas Braille no DOM.
class BrailleRenderer {
  #container;
  #alphabet;

   constructor(container, alphabet) {
      this.#container = container;
      this.#alphabet = alphabet;
   }

   render(text) {
      this.#container.replaceChildren();

      for (const character of text.toLowerCase()) {
         if (character === " ") {
           this.#container.appendChild(this.#spaceElement());
           continue;
         }

         const cell = this.#alphabet.cellFor(character);
         this.#container.appendChild(
            cell
              ? this.#cellElement(character, cell)
              // Não inventamos uma representação para caracteres ainda não suportados.
              : this.#unsupportedElement(character)
         );
      }
   }

   #cellElement(character, cell) {
     const element = document.createElement("div");
     element.className = "braille-cell";
     element.setAttribute("role", "img");
     element.setAttribute("aria-label", `${character}: pontos ${cell.dots.join(", ")}`);

      for (let dot = 1; dot <= 6; dot++) {
         const point = document.createElement("span");
         point.className = "braille-dot";
         point.classList.toggle("active", cell.has(dot));
         point.setAttribute("aria-hidden", "true");
         element.appendChild(point);
      }
      return element;
   }

   #spaceElement() {
      const space = document.createElement("span");
      space.className = "word-space";
      space.setAttribute("aria-hidden", "true");
      return space;
   }

   #unsupportedElement(character) {
      const element = document.createElement("span");
      element.textContent = character;
      element.setAttribute("role", "img");
      element.setAttribute("aria-label", `${character}: representação Braille indisponível`);
      return element;
   }
}


/* ----------------------------------------------------------------------------
 * Desafios
 * -------------------------------------------------------------------------- */

// Classe abstrata: um desafio guarda os dados da palavra e sabe conferir a resposta.
// Novos modos (ler Braille, escrever Braille) viram novas subclasses.
class Challenge {
  #data;

   constructor(data) {
      if (new.target === Challenge) {
        throw new TypeError("Challenge é abstrata: use uma subclasse.");
      }
      this.#data = Object.freeze({ ...data });
   }

   get word() { return this.#data.word; }
   get definition() { return this.#data.definition; }
   get example() { return this.#data.example; }

   check(answer) {
      throw new Error("check() deve ser implementado pela subclasse.");
   }
}

// Ouve a palavra e digita.
class SpellingChallenge extends Challenge {
   check(answer) {
      return TextNormalizer.normalize(answer.trim())
        === TextNormalizer.normalize(this.word);
   }
}

// Busca desafios no servidor e os entrega como objetos SpellingChallenge.
class ChallengeService {
  // a mensagem do erro é escrita para ser mostrada na página
  static LOAD_ERROR = "Não foi possível carregar uma palavra. Tente novamente.";

  #url;

   constructor(url) {
      this.#url = url;
   }

   async next() {
      let response;
      try {
         response = await fetch(this.#url);
      } catch {
         throw new Error(ChallengeService.LOAD_ERROR); // sem conexão com o servidor
      }

     const data = await response.json().catch(() => ({}));

      if (!response.ok || typeof data.word !== "string") {
         throw new Error(data.error || ChallengeService.LOAD_ERROR);
      }

      return new SpellingChallenge(data);
   }
}


/* ----------------------------------------------------------------------------
 * Pontuação (Strategy)
 * -------------------------------------------------------------------------- */

class ScoringStrategy {
   pointsFor() {
      throw new Error("pointsFor() deve ser implementado pela subclasse.");
   }
}

// Cada acerto vale sempre o mesmo número de pontos (10, como no original).
class FixedScoring extends ScoringStrategy {
   #points;

   constructor(points = 10) {
      super();
      this.#points = points;
   }

   pointsFor() {
      return this.#points;
   }
}


/* ----------------------------------------------------------------------------
 * Voz
 * -------------------------------------------------------------------------- */

// Usa a voz da barra de acessibilidade (accessibility.js): mesma velocidade e
// idioma da leitura do site, sem cortar o "Ouvir página".
class SpeechService {
   static NO_SPEECH =
     "A leitura em voz alta não é suportada neste navegador, então não é possível ouvir a palavra.";

   #onStatus;
   #onError;
   #currentUtterance = null;

   // onStatus(texto): aviso visual de que a palavra está tocando
   // onError(texto): mensagem a mostrar para a pessoa
   constructor({ onStatus, onError }) {
     this.#onStatus = onStatus;
     this.#onError = onError;
   }

   get supported() {
     return "speechSynthesis" in window;
   }

   // fala o texto; devolve a fala, ou null quando o navegador não tem voz
   say(text) {
     return window.izone?.speak?.(text) || null;
   }

   // Fala a palavra da rodada mostrando na tela que ela está tocando: quem está
   // com o som baixo ou desligado vê que o clique funcionou. O aviso é só visual
   // (aria-hidden), para o leitor de tela não falar por cima da palavra; os erros
   // vão para o feedback, que é lido.
   speakWord(word) {
      const utterance = this.say(word);
      if (!utterance) {
        this.#onError(SpeechService.NO_SPEECH);
        return false;
      }
     
      // só apaga o aviso se nenhuma fala mais nova o tiver mostrado de novo
      this.#currentUtterance = utterance;
      this.#onStatus("Tocando a palavra…");
      const done = () => {
        if (this.#currentUtterance === utterance) this.#onStatus("");
      };
     
      utterance.addEventListener("end", done);
      utterance.addEventListener("error", event => {
        done();
        // "interrupted" e "canceled": outra fala tomou o lugar desta, não é um erro
        if (event.error === "interrupted" || event.error === "canceled") return;
        // o Chrome não deixa falar antes de a pessoa interagir com a página
        this.#onError(
          event.error === "not-allowed"
            ? "Selecione “Ouvir palavra novamente” para ouvir a palavra."
            : "Não foi possível tocar a palavra. Verifique o volume e tente de novo."
        );
      });
      return true;
   }
}


/* ----------------------------------------------------------------------------
 * Modelo do jogo
 *
 * Não conhece o DOM. Eventos emitidos:
 *   "roundStarted" -> Challenge
 *   "answered"     -> { status: "correct" | "incorrect", ... }
 * -------------------------------------------------------------------------- */

class SpellingGame extends EventEmitter {
   #service;
   #scoring;
   #score = 0;
   #round = 0;
   #current = null;
   #answered = false;

   constructor({ service, scoring = new FixedScoring(10) }) {
     super();
     this.#service = service;
     this.#scoring = scoring;
   }

   get score() { return this.#score; }
   get round() { return this.#round; }
   get current() { return this.#current; }

   async startRound() {
     this.#current = await this.#service.next();
     this.#answered = false;
     this.emit("roundStarted", this.#current);
     return this.#current;
   }

   async nextRound() {
     this.#round += 1;
     return this.startRound();
   }

   checkAnswer(answer) {
      if (!this.#current || this.#answered) {
        return { status: "invalid" };
      }
     
      if (this.#current.check(answer)) {
         this.#score += this.#scoring.pointsFor();
         this.#answered = true;
         
         return this.#publish({
           status: "correct",
           score: this.#score,
           challenge: this.#current
         });
      }
     
      return this.#publish({
        status: "incorrect",
        challenge: this.#current
      });
   }

   #publish(result) {
     this.emit("answered", result);
     return result;
   }
}


/* ----------------------------------------------------------------------------
 * Interface (DOM)
 * -------------------------------------------------------------------------- */

// Só mexe no DOM; não tem regra de jogo.
class GameView {
   #form;
   #input;
   #feedback;
   #score;
   #nextButton;
   #learning;
   #definition;
   #example;
   #hearButton;
   #hearStatus;
   #braille;

   constructor(doc, alphabet) {
     this.#form = doc.querySelector("#answer-form");
     this.#input = doc.querySelector("#answer");
     this.#feedback = doc.querySelector("#feedback");
     this.#score = doc.querySelector("#score");
     this.#nextButton = doc.querySelector("#next-round");
     this.#learning = doc.querySelector("#learning");
     this.#definition = doc.querySelector("#definition");
     this.#example = doc.querySelector("#example");
     this.#hearButton = doc.querySelector("#hear-word");
     this.#hearStatus = doc.querySelector("#hear-status");
     this.#braille = new BrailleRenderer(doc.querySelector("#braille-display"), alphabet);
   }

   get challengeUrl() { return this.#form.dataset.challengeUrl; }

   // --- eventos do usuário ---
   onSubmit(handler) {
     this.#form.addEventListener("submit", event => {
       event.preventDefault();
       handler(this.#input.value);
     });
   }
   onInput(handler) { this.#input.addEventListener("input", () => handler(this.#input.value)); }
   onHear(handler) { this.#hearButton.addEventListener("click", handler); }
   onNext(handler) { this.#nextButton.addEventListener("click", handler); }

   // --- saída ---
   showFeedback(text) { this.#feedback.textContent = text; }
   showScore(score) { this.#score.textContent = `Pontuação: ${score}`; }
   showHearStatus(text) { this.#hearStatus.textContent = text; }
   renderBraille(text) { this.#braille.render(text); }

   showLearning(challenge) {
     this.#definition.textContent = `Definição: ${challenge.definition}`;
     this.#example.textContent = challenge.example ? `Exemplo: ${challenge.example}` : "";
     this.#learning.hidden = false;
   }
   hideLearning() { this.#learning.hidden = true; }

   showNext(label) {
     this.#nextButton.textContent = label;
     this.#nextButton.hidden = false;
   }
   hideNext() { this.#nextButton.hidden = true; }

   setAnswerEnabled(enabled) { this.#input.disabled = !enabled; }
   setHearEnabled(enabled) { this.#hearButton.disabled = !enabled; }
   setHearTitle(text) { this.#hearButton.title = text; }

   // Prepara a tela para uma palavra nova.
   resetForRound() {
     this.#input.value = "";
     this.renderBraille("");
     this.hideNext();
     this.hideLearning();
     this.setAnswerEnabled(true);
   }

   // Move o foco só quando ele se perdeu (o elemento focado sumiu ou foi
   // desativado), para não tirar o usuário do lugar em que ele está na página.
   focusAnswerIfLost() { this.#focusIfLost(this.#input); }
   focusNextIfLost() { this.#focusIfLost(this.#nextButton); }

   #focusIfLost(element) {
     const active = document.activeElement;
     const lost = !active || active === document.body
       || active.disabled || !!active.closest("[hidden]");

     if (lost) element.focus();
   }
}

// Liga eventos do DOM -> modelo e eventos do modelo -> tela.
class GameController {
   #game;
   #view;
   #speech;

   constructor({ game, view, speech }) {
     this.#game = game;
     this.#view = view;
     this.#speech = speech;

     // sem voz no navegador não dá para ouvir a palavra; o botão fica desativado,
     // como o "Ouvir página"
     if (!speech.supported) {
       view.setHearTitle("Leitura em voz alta não é suportada neste navegador");
     }

     game.on("roundStarted", challenge => this.#onRoundStarted(challenge));
     game.on("answered", result => this.#onAnswered(result));

     // O Braille acompanha a resposta digitada.
     view.onInput(text => view.renderBraille(text));
     view.onHear(() => this.#hearAgain());
     view.onSubmit(answer => this.#submit(answer));
     view.onNext(() => this.#loadRound(true));
   }

   // Inicia a primeira rodada.
   start() {
     this.#loadRound(false);
   }

   // startedByUser: a rodada foi pedida pelo botão "Próxima palavra" ou
   // "Tentar novamente". Na primeira rodada, ao abrir a página, o foco não muda.
   async #loadRound(startedByUser) {
      const view = this.#view;
      
      view.setAnswerEnabled(false);
      view.setHearEnabled(false);
      view.hideNext();
      view.hideLearning();
      
      view.showFeedback("Carregando palavra do dicionário...");
      
      try {
        if (this.#game.current) {
          await this.#game.nextRound(); // dispara "roundStarted"
        } else {
          await this.#game.startRound(); // dispara "roundStarted"
        }
       
        view.setAnswerEnabled(true);
        if (startedByUser) view.focusAnswerIfLost();
      } catch (error) {
        console.error(error);

        view.showFeedback(error.message);
        view.showNext("Tentar novamente");
        if (startedByUser) view.focusNextIfLost();
      } finally {
        view.setHearEnabled(this.#speech.supported);
      }
   }

   #onRoundStarted(challenge) {
     this.#view.resetForRound();
     this.#view.showFeedback("Ouça a palavra e digite sua resposta.");
     this.#speech.speakWord(challenge.word);
   }

   #hearAgain() {
      if (this.#game.current) {
        this.#speech.speakWord(this.#game.current.word);
      }
   }

   #submit(answer) {
     const result = this.#game.checkAnswer(answer);

      if (result.status === "invalid") {
        this.#view.showFeedback("Esta rodada já foi concluída ou ainda não começou.");
      }
     // "correct" e "incorrect" chegam pelo evento "answered"
   }

   #onAnswered(result) {
      const view = this.#view;
      
      if (result.status === "correct") {
        view.showFeedback("Correto! Muito bem.");
        view.showScore(result.score);
        view.showLearning(result.challenge);
        view.showNext("Próxima palavra");
        view.setAnswerEnabled(false);
        // a resposta foi desativada com o foco nela; o próximo passo é a próxima palavra
        view.focusNextIfLost();

        this.#speech.say("Correto! Muito bem.");
      } else {
        view.showFeedback("Ainda não está correto. Tente novamente.");

        this.#speech.say("Resposta incorreta. Tente novamente.");
      }
   }
}  


/* ----------------------------------------------------------------------------
 * Montagem
 * -------------------------------------------------------------------------- */

const alphabet = new BrailleAlphabet();
const view = new GameView(document, alphabet);

const speech = new SpeechService({
  onStatus: text => view.showHearStatus(text),
  onError: text => view.showFeedback(text)
});

const game = new SpellingGame({
  service: new ChallengeService(view.challengeUrl),
  scoring: new FixedScoring(10)
});

new GameController({ game, view, speech }).start();
