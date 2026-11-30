import { SpellingChallenge } from "./SpellingChallenge.js";
// Busca desafios no servidor e os entrega como objetos SpellingChallenge.
export class ChallengeService {
  // a mensagem do erro é escrita para ser mostrada na página
  static LOAD_ERROR = "Não foi possível carregar uma palavra. Tente novamente.";

  #url;

   constructor(url) {
      this.#url = url;
   }

   async next() {
      let response;
      try {
         response = await fetch(this.#url);
      } catch {
         throw new Error(ChallengeService.LOAD_ERROR); // sem conexão com o servidor
      }

     const data = await response.json().catch(() => ({}));

      if (!response.ok || typeof data.word !== "string") {
         throw new Error(data.error || ChallengeService.LOAD_ERROR);
      }

      return new SpellingChallenge(data);
   }
}