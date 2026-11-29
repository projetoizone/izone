"use strict";
import { EventEmitter } from "./spelling/utils/EventEmitter.js";
import { ScoringStrategy } from "./spelling/scoring/ScoringStrategy.js";
import { SpeechService } from "./spelling/speech/SpeechService.js";
import { BrailleRenderer } from "./spelling/braille/BrailleRenderer.js";
import { GameController } from "./spelling/ui/GameController.js";
import { BrailleAlphabet } from "./spelling/braille/BrailleAlphabet.js";
import { SpellingChallenge } from "./spelling/challenge/SpellingChallenge.js";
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
 * Desafios
 * -------------------------------------------------------------------------- */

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
