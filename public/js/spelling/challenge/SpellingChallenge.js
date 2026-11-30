import { Challenge } from "./Challenge.js";
import { TextNormalizer } from "../utils/TextNormalizer.js";

// Ouve a palavra e digita.
export class SpellingChallenge extends Challenge {
   check(answer) {
      return TextNormalizer.normalize(answer.trim())
        === TextNormalizer.normalize(this.word);
   }
}