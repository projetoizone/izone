import { Challenge } from "./Challenge.js";
import { TextNormalizer } from "../utils/TextNormalizer.js";

// Modo 1: ouve a palavra em voz alta, soletra e vê o Braille acompanhar a digitação.
export class SpellingChallenge extends Challenge {
    get mode() { return "spelling"; }
    get prompt() { return "Ouça a palavra e digite sua grafia."; }
    get brailleDescription() {
        return "Os pontos preenchidos formam cada letra da sua resposta.";
    }

    get mirrorsInput() { return true; }
    get initialBrailleText() { return ""; }
    get revealsBrailleLetters() { return true; }
    get autoSpeakOnStart() { return true; }

    hearPrompt() {
        return {
            text: this.word,
            buttonLabel: "Ouvir palavra novamente",
        };
    }

    check(answer) {
        return TextNormalizer.normalize(answer.trim())
            === TextNormalizer.normalize(this.word);
    }
}
