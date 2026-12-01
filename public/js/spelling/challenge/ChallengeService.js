import { SpellingChallenge } from "./SpellingChallenge.js";
import { BrailleReadingChallenge } from "./BrailleReadingChallenge.js";

// Busca desafios no servidor e instancia a subclasse de Challenge correspondente ao modo.
export class ChallengeService {
    static LOAD_ERROR = "Não foi possível carregar uma palavra. Tente novamente.";

    static #MODES = Object.freeze({
        spelling: SpellingChallenge,
        "braille-reading": BrailleReadingChallenge,
    });

    #url;

    constructor(url) {
        this.#url = url;
    }

    async next({ mode = "spelling", level = "facil", exclude = [] } = {}) {
        const params = new URLSearchParams({ nivel: level });
        if (exclude.length > 0) {
            params.set("evitar", exclude.join(","));
        }
        const separator = this.#url.includes("?") ? "&" : "?";
        const requestUrl = `${this.#url}${separator}${params.toString()}`;

        let response;
        try {
            response = await fetch(requestUrl);
        } catch {
            throw new Error(ChallengeService.LOAD_ERROR);
        }

        const data = await response.json().catch(() => ({}));

        if (!response.ok || typeof data.word !== "string") {
            throw new Error(data.error || ChallengeService.LOAD_ERROR);
        }

        const ChallengeClass = ChallengeService.#MODES[mode] ?? SpellingChallenge;
        return new ChallengeClass(data);
    }
}
