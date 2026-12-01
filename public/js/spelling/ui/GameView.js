import { BrailleRenderer } from "../braille/BrailleRenderer.js";

/* ----------------------------------------------------------------------------
 * Interface (DOM)
 * -------------------------------------------------------------------------- */

// Só mexe no DOM; não tem regra de jogo.
export class GameView {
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

   // o foco so muda quando se perdeu, sem tirar a pessoa do lugar (WCAG 2.4.3)
   #focusIfLost(element) {
     const active = document.activeElement;
     const lost = !active || active === document.body
       || active.disabled || !!active.closest("[hidden]");

     if (lost) element.focus();
   }
}