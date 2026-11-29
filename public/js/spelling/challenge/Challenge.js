// Classe abstrata: um desafio guarda os dados da palavra e sabe conferir a resposta.
// Novos modos (ler Braille, escrever Braille) viram novas subclasses.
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

   check(answer) {
      throw new Error("check() deve ser implementado pela subclasse.");
   }
}