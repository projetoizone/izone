import { EventEmitter } from "../utils/EventEmitter.js";
import { FixedScoring } from "../scoring/FixedScoring.js";
import { ScoringStrategy } from "../scoring/ScoringStrategy.js";

/* ----------------------------------------------------------------------------
 * Modelo do jogo
 *
 * Não conhece o DOM. Eventos emitidos:
 *   "roundStarted" -> Challenge
 *   "answered"     -> { status: "correct" | "incorrect", ... }
 * -------------------------------------------------------------------------- */


export class SpellingGame extends EventEmitter {
    static #MAX_HISTORY = 15;

    #service;
    #scoring;
    #score = 0;
    #round = 0;
    #streak = 0;
    #bestStreak = 0;
    #roundHadError = false;
    #current = null;
    #answered = false;
    #mode = "spelling";
    #level = "facil";
    #recentWords = [];

    constructor({ service, scoring = new FixedScoring(10), mode = "spelling", level = "facil" }) {
        super();
        this.#service = service;
        this.setScoring(scoring);
        this.#mode = mode;
        this.#level = level;
        // this.#scoring = scoring;
    }

    get score() { return this.#score; }
    get round() { return this.#round; }
    get streak() { return this.#streak; }
    get bestStreak() { return this.#bestStreak; }
    get current() { return this.#current; }
    get mode() { return this.#mode; }
    get level() { return this.#level; }

    setMode(mode) { this.#mode = mode; }
    setLevel(level) { this.#level = level; }

    setScoring(scoring) {
        if (!(scoring instanceof ScoringStrategy)) {
            throw new TypeError("A pontuação precisa estender ScoringStrategy.");
        }
        this.#scoring = scoring;
    }

    async startRound() {
        this.#current = await this.#service.next({
            mode: this.#mode,
            level: this.#level,
            exclude: [...this.#recentWords],
        });
        this.#rememberWord(this.#current.word);
        this.#answered = false;
        this.#roundHadError = false;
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
            this.#streak = this.#roundHadError ? 0 : this.#streak + 1;
            this.#bestStreak = Math.max(this.#bestStreak, this.#streak);

            const points = this.#scoring.pointsFor({
                level: this.#current.level,
                streak: this.#streak,
                hadErrors: this.#roundHadError,
                mode: this.#current.mode,
            });

            this.#score += points;
            this.#answered = true;

            return this.#publish({
                status: "correct",
                points,
                score: this.#score,
                streak: this.#streak,
                bestStreak: this.#bestStreak,
                challenge: this.#current,
            });
        }

        this.#roundHadError = true;
        this.#streak = 0;

        return this.#publish({
            status: "incorrect",
            streak: this.#streak,
            challenge: this.#current
        });
    }

    #rememberWord(word) {
        this.#recentWords.push(word);
        if (this.#recentWords.length > SpellingGame.#MAX_HISTORY) {
            this.#recentWords.shift();
        }
    }

    #publish(result) {
        this.emit("answered", result);
        return result;
    }

    seedRecentWords(words = []) {
        for (const word of words) {
            if (typeof word === "string" && word.trim() && !this.#recentWords.includes(word)) {
                this.#rememberWord(word);
            }
        }
    }
}
