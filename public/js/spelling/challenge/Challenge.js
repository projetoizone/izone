// Classe abstrata: define o contrato comum dos modos de desafio do jogo.
export class Challenge {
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
    get level() { return this.#data.level || "facil"; }

    get mode() {
        throw new Error("mode deve ser implementado pela subclasse.");
    }

    get prompt() {
        throw new Error("prompt deve ser implementado pela subclasse.");
    }

    get brailleDescription() {
        throw new Error("brailleDescription deve ser implementado pela subclasse.");
    }

    get mirrorsInput() { return false; }
    get initialBrailleText() { return ""; }
    get revealsBrailleLetters() { return true; }
    get autoSpeakOnStart() { return false; }

    hearPrompt(_alphabet) {
        throw new Error("hearPrompt() deve ser implementado pela subclasse.");
    }

    check(_answer) {
        throw new Error("check() deve ser implementado pela subclasse.");
    }
}
