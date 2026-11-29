import { EventEmitter } from "../utils/EventEmitter.js";
import { FixedScoring } from "../scoring/FixedScoring.js";

/* ----------------------------------------------------------------------------
 * Modelo do jogo
 *
 * Não conhece o DOM. Eventos emitidos:
 *   "roundStarted" -> Challenge
 *   "answered"     -> { status: "correct" | "incorrect", ... }
 * -------------------------------------------------------------------------- */


export class SpellingGame extends EventEmitter {
   #service;
   #scoring;
   #score = 0;
   #round = 0;
   #current = null;
   #answered = false;

   constructor({ service, scoring = new FixedScoring(10) }) {
     super();
     this.#service = service;
     this.#scoring = scoring;
   }

   get score() { return this.#score; }
   get round() { return this.#round; }
   get current() { return this.#current; }

   async startRound() {
     this.#current = await this.#service.next();
     this.#answered = false;
     this.emit("roundStarted", this.#current);
     return this.#current;
   }

   async nextRound() {
     this.#round += 1;
     return this.startRound();
   }

   checkAnswer(answer) {
      if (!this.#current || this.#answered) {
        return { status: "invalid" };
      }
     
      if (this.#current.check(answer)) {
         this.#score += this.#scoring.pointsFor();
         this.#answered = true;
         
         return this.#publish({
           status: "correct",
           score: this.#score,
           challenge: this.#current
         });
      }
     
      return this.#publish({
        status: "incorrect",
        challenge: this.#current
      });
   }

   #publish(result) {
     this.emit("answered", result);
     return result;
   }
}