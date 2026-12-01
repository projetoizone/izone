import { ScoringStrategy } from "./ScoringStrategy.js";

// Pontuação por dificuldade, bônus no modo Ler Braille e sequência de acertos sem erro.
export class StreakScoring extends ScoringStrategy {
    static #DEFAULT_LEVEL_POINTS = Object.freeze({
        facil: 10,
        medio: 15,
        dificil: 20,
        aleatorio: 15,
    });

    #levelPoints;
    #streakBonus;
    #maxStreakBonus;
    #brailleBonus;

    constructor({
                    levelPoints = StreakScoring.#DEFAULT_LEVEL_POINTS,
                    streakBonus = 2,
                    maxStreakBonus = 10,
                    brailleBonus = 5,
                } = {}) {
        super();
        this.#levelPoints = levelPoints;
        this.#streakBonus = streakBonus;
        this.#maxStreakBonus = maxStreakBonus;
        this.#brailleBonus = brailleBonus;
    }

    pointsFor({
                  level = "facil",
                  streak = 0,
                  hadErrors = false,
                  mode = "spelling",
              } = {}) {
        const base = this.#levelPoints[level] ?? 10;
        const modeExtra = mode === "braille-reading" ? this.#brailleBonus : 0;
        const streakExtra = hadErrors
            ? 0
            : Math.min(Math.max(streak - 1, 0) * this.#streakBonus, this.#maxStreakBonus);

        return base + modeExtra + streakExtra;
    }
}
