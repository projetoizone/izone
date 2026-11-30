// Desenha celula Braille no DOM.
export class BrailleRenderer {
  #container;
  #alphabet;

   constructor(container, alphabet) {
      this.#container = container;
      this.#alphabet = alphabet;
   }

   render(text) {
      this.#container.replaceChildren();

      for (const character of text.toLowerCase()) {
         if (character === " ") {
           this.#container.appendChild(this.#spaceElement());
           continue;
         }

         const cell = this.#alphabet.cellFor(character);
         this.#container.appendChild(
            cell
              ? this.#cellElement(character, cell)
              // Não inventamos uma representação para caracteres ainda não suportados.
              : this.#unsupportedElement(character)
         );
      }
   }

   #cellElement(character, cell) {
     const element = document.createElement("div");
     element.className = "braille-cell";
     element.setAttribute("role", "img");
     element.setAttribute("aria-label", `${character}: pontos ${cell.dots.join(", ")}`);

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

   #unsupportedElement(character) {
      const element = document.createElement("span");
      element.textContent = character;
      element.setAttribute("role", "img");
      element.setAttribute("aria-label", `${character}: representação Braille indisponível`);
      return element;
   }
}