import { BrailleCell } from "./BrailleCell.js";

// Tabela de pontos por letra. Cria as celulas e diz o que é suportado.
export class BrailleAlphabet {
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
        z: [1, 3, 5, 6],
        á: [1, 2, 3, 5, 6],
        à: [1, 2, 4, 6],
        â: [1, 6],
        ã: [3, 4, 5],
        é: [1, 2, 3, 4, 5, 6],
        ê: [1, 2, 6],
        í: [3, 4],
        ó: [3, 4, 6],
        ô: [1, 4, 5, 6],
        õ: [2, 4, 6],
        ú: [2, 3, 4, 5, 6],
        ç: [1, 2, 3, 4, 6],
    });

    isSupported(character) {
        return this.cellFor(character) !== null;
    }

    // Devolve uma BrailleCell, ou null se o caractere não for suportado.
    cellFor(character) {
        const normalized = String(character).normalize("NFC").toLocaleLowerCase("pt-BR");
        const dots = BrailleAlphabet.#DOTS[normalized];
        return dots ? new BrailleCell(dots) : null;
    }

    // Descreve cada célula da palavra pelos números dos pontos, sem revelar a letra.
    describeWord(word) {
        const letters = [...String(word).normalize("NFC").toLocaleLowerCase("pt-BR")];
        return letters
            .map((character, index) => {
                const cell = this.cellFor(character);
                if (!cell) return `Célula ${index + 1}: caractere não suportado`;
                return `Célula ${index + 1}: pontos ${cell.dots.join(", ")}`;
            })
            .join(". ");
    }
}