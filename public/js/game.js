"use strict";
import {SpeechService} from "./spelling/speech/SpeechService.js";
import {GameController} from "./spelling/ui/GameController.js";
import {BrailleAlphabet} from "./spelling/braille/BrailleAlphabet.js";
import {ChallengeService} from "./spelling/challenge/ChallengeService.js";
import {FixedScoring} from "./spelling/scoring/FixedScoring.js";
import {StreakScoring} from "./spelling/scoring/StreakScoring.js";
import {SpellingGame} from "./spelling/game/SpellingGame.js";
import {GameView} from "./spelling/ui/GameView.js";
import {ApiProgressStore} from "./spelling/progress/ApiProgressStore.js";
import {LocalProgressStore} from "./spelling/progress/LocalProgressStore.js";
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
 * Montagem
 * -------------------------------------------------------------------------- */

const alphabet = new BrailleAlphabet();
const view = new GameView(document, alphabet);

const speech = new SpeechService({
    onStatus: text => view.showHearStatus(text),
    onError: text => view.showFeedback(text)
});

const scoringFactories = {
    streak: () => new StreakScoring(),
    fixed: () => new FixedScoring(10),
};

const game = new SpellingGame({
    service: new ChallengeService(view.challengeUrl),
    scoring: (scoringFactories[view.selectedScoring] ?? scoringFactories.streak)(),
    mode: view.selectedMode,
    level: view.selectedLevel,
});

function readInitialProgress() {
    const el = document.getElementById("initial-progress");
    if (!el) return null;
    try {
        return JSON.parse(el.textContent);
    } catch {
        return null;
    }
}

const progressStore = window.user?.is_authenticated && view.progressUrl
    ? new ApiProgressStore({
        url: view.progressUrl,
        csrfToken: window.csrftoken || "",
        initialData: readInitialProgress(),
    })
    : new LocalProgressStore();

new GameController({
    game,
    view,
    speech,
    alphabet,
    scoringFactories,
    progressStore,
}).start();
