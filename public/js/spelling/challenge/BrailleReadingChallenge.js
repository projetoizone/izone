import { Challenge } from "./Challenge.js";
import { TextNormalizer } from "../utils/TextNormalizer.js";

// Modo 2: exibe a palavra em células Braille e o jogador decifra a grafia.
export class BrailleReadingChallenge extends Challenge {
    get mode() { return "braille-reading"; }
    get prompt() {
        return "Leia as células em Braille (ou ouça os pontos) e digite a palavra correspondente.";
    }
    get brailleDescription() {
        return "Células de 6 pontos da palavra do desafio (1-2-3 à esquerda, 4-5-6 à direita).";
    }

    get mirrorsInput() { return false; }
    get initialBrailleText() { return this.word; }
    get revealsBrailleLetters() { return false; }
    get autoSpeakOnStart() { return false; }

    hearPrompt(alphabet) {
        return {
            text: alphabet.describeWord(this.word),
            buttonLabel: "Ouvir pontos em Braille",
        };
    }

    check(answer) {
        return TextNormalizer.normalize(answer.trim())
            === TextNormalizer.normalize(this.word);
    }
}
