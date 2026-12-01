import { BrailleRenderer } from "../braille/BrailleRenderer.js";

/* ----------------------------------------------------------------------------
 * Interface (DOM)
 * -------------------------------------------------------------------------- */

// Só mexe no DOM; não tem regra de jogo.
export class GameView {
    #form;
    #input;
    #instructions;
    #brailleDescription;
    #feedback;
    #score;
    #nextButton;
    #learning;
    #definition;
    #example;
    #hearButton;
    #hearStatus;
    #modeSelect;
    #levelSelect;
    #scoringSelect;
    #braille;

    constructor(doc, alphabet) {
        this.#form = doc.querySelector("#answer-form");
        this.#input = doc.querySelector("#answer");
        this.#instructions = doc.querySelector("#instructions");
        this.#brailleDescription = doc.querySelector("#braille-description");
        this.#feedback = doc.querySelector("#feedback");
        this.#score = doc.querySelector("#score");
        this.#nextButton = doc.querySelector("#next-round");
        this.#learning = doc.querySelector("#learning");
        this.#definition = doc.querySelector("#definition");
        this.#example = doc.querySelector("#example");
        this.#hearButton = doc.querySelector("#hear-word");
        this.#hearStatus = doc.querySelector("#hear-status");
        this.#modeSelect = doc.querySelector("#game-mode");
        this.#levelSelect = doc.querySelector("#word-level");
        this.#scoringSelect = doc.querySelector("#scoring-mode");
        this.#braille = new BrailleRenderer(doc.querySelector("#braille-display"), alphabet);
    }

    get challengeUrl() { return this.#form.dataset.challengeUrl; }
    get selectedMode() { return this.#modeSelect.value; }
    get selectedLevel() { return this.#levelSelect.value; }
    get selectedScoring() { return this.#scoringSelect.value; }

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
    onModeChange(handler) { this.#modeSelect.addEventListener("change", () => handler(this.#modeSelect.value)); }
    onLevelChange(handler) { this.#levelSelect.addEventListener("change", () => handler(this.#levelSelect.value)); }
    onScoringChange(handler) { this.#scoringSelect.addEventListener("change", () => handler(this.#scoringSelect.value)); }

    // --- saída ---
    showInstructions(text) { this.#instructions.textContent = text; }
    showBrailleDescription(text) { this.#brailleDescription.textContent = text; }
    showFeedback(text) { this.#feedback.textContent = text; }
    showScore(score, streak = 0) {
        this.#score.textContent = `Pontuação: ${score} · Sequência: ${streak}`;
    }
    showHearStatus(text) { this.#hearStatus.textContent = text; }
    setHearLabel(text) { this.#hearButton.textContent = text; }
    renderBraille(text, options) { this.#braille.render(text, options); }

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
