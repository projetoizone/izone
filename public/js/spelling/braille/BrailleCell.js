// Uma celula Braille: 6 pontos numerados 1-3 (coluna esquerda) e 4-6 (direita).
export class BrailleCell {
   #dots;

   constructor(dots = []) {
      for (const dot of dots) {
         if (!Number.isInteger(dot) || dot < 1 || dot > 6) {
            throw new RangeError(`Ponto Braille inválido: ${dot}`);
         }
      }
      this.#dots = new Set(dots);
   }

   get dots() {
     return [...this.#dots].sort((a, b) => a - b);
   }

   has(dot) {
     return this.#dots.has(dot);
   }

   // Caractere Unicode da celula (bloco Braille Patterns, U+2800–U+283F).
   toUnicode() {
     const mask = this.dots.reduce((m, dot) => m | (1 << (dot - 1)), 0);
     return String.fromCodePoint(0x2800 + mask);
   }
}