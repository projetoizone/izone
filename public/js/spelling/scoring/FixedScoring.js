import { ScoringStrategy } from "./ScoringStrategy.js";

// Cada acerto vale sempre o mesmo número de pontos (10, como no original).
export class FixedScoring extends ScoringStrategy {
   #points;

   constructor(points = 10) {
      super();
      this.#points = points;
   }

   pointsFor() {
      return this.#points;
   }
}