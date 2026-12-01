// Desenha celula Braille no DOM.
export class BrailleRenderer {
    #container;
    #alphabet;

    constructor(container, alphabet) {
        this.#container = container;
        this.#alphabet = alphabet;
    }

    render(text, { revealLetters = true } = {}) {
        this.#container.replaceChildren();
        let cellNumber = 0;

        for (const character of
            String(text).normalize("NFC").toLocaleLowerCase("pt-BR")) {
            if (character === " ") {
                this.#container.appendChild(this.#spaceElement());
                continue;
            }

            cellNumber += 1;
            const cell = this.#alphabet.cellFor(character);
            this.#container.appendChild(
                cell
                    ? this.#cellElement(character, cell, { revealLetters, cellNumber })
                    : this.#unsupportedElement(character, { revealLetters, cellNumber })
            );
        }
    }

    #cellElement(character, cell, { revealLetters, cellNumber }) {
        const element = document.createElement("div");
        element.className = "braille-cell";
        element.setAttribute("role", "img");

        const label = revealLetters
            ? `${character}: pontos ${cell.dots.join(", ")}`
            : `Célula ${cellNumber}: pontos ${cell.dots.join(", ")}`;
        element.setAttribute("aria-label", label);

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

    #unsupportedElement(character, { revealLetters, cellNumber }) {
        const element = document.createElement("span");
        element.textContent = revealLetters ? character : "?";
        element.setAttribute("role", "img");
        element.setAttribute("aria-label", revealLetters
            ? `${character}: representação Braille indisponível`
            : `Célula ${cellNumber}: representação Braille indisponível`
        );
        return element;
    }
}
