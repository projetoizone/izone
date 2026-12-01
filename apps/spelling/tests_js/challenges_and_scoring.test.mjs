import test from "node:test";
import assert from "node:assert/strict";

import {BrailleAlphabet} from "../../../public/js/spelling/braille/BrailleAlphabet.js";
import {Challenge} from "../../../public/js/spelling/challenge/Challenge.js";
import {SpellingChallenge} from "../../../public/js/spelling/challenge/SpellingChallenge.js";
import {BrailleReadingChallenge} from "../../../public/js/spelling/challenge/BrailleReadingChallenge.js";
import {ChallengeService} from "../../../public/js/spelling/challenge/ChallengeService.js";
import {ScoringStrategy} from "../../../public/js/spelling/scoring/ScoringStrategy.js";
import {FixedScoring} from "../../../public/js/spelling/scoring/FixedScoring.js";
import {StreakScoring} from "../../../public/js/spelling/scoring/StreakScoring.js";

test("Challenge é abstrata e congela os dados recebidos", () => {
    assert.throws(() => new Challenge({word: "casa"}), TypeError);

    class IncompleteChallenge extends Challenge {
    }

    const instance = new IncompleteChallenge({word: "casa", definition: "Moradia."});
    assert.equal(instance.word, "casa");
    assert.equal(instance.level, "facil");
    assert.throws(() => instance.check("casa"), Error);
    assert.throws(() => instance.mode, Error);
});

test("SpellingChallenge e BrailleReadingChallenge respondem polimorficamente", () => {
    const alphabet = new BrailleAlphabet();
    const data = {word: "ação", definition: "Ato.", example: "", level: "medio"};

    const spelling = new SpellingChallenge(data);
    assert.equal(spelling.mode, "spelling");
    assert.equal(spelling.mirrorsInput, true);
    assert.equal(spelling.autoSpeakOnStart, true);
    assert.equal(spelling.revealsBrailleLetters, true);
    assert.equal(spelling.check("  AÇÃO "), true);
    assert.equal(spelling.check("ac\u0327a\u0303o"), true);
    assert.equal(spelling.check("casa"), false);
    assert.deepEqual(spelling.hearPrompt(alphabet), {
        text: "ação",
        buttonLabel: "Ouvir palavra novamente",
    });

    const braille = new BrailleReadingChallenge(data);
    assert.equal(braille.mode, "braille-reading");
    assert.equal(braille.mirrorsInput, false);
    assert.equal(braille.autoSpeakOnStart, false);
    assert.equal(braille.revealsBrailleLetters, false);
    assert.equal(braille.initialBrailleText, "ação");
    assert.equal(braille.check("ação"), true);

    const cue = braille.hearPrompt(alphabet);
    assert.equal(cue.buttonLabel, "Ouvir pontos em Braille");
    assert.match(cue.text, /^Célula 1: pontos 1\./);
    assert.doesNotMatch(cue.text, /ação/);
});

test("ChallengeService instancia a subclasse conforme o modo e trata falhas de rede", async () => {
    const originalFetch = globalThis.fetch;
    try {
        let requestedUrl = "";
        globalThis.fetch = async (url) => {
            requestedUrl = url;
            return {
                ok: true,
                json: async () => ({word: "café", definition: "Bebida.", example: "", level: "medio"}),
            };
        };

        const service = new ChallengeService("/spelling/api/desafio");
        const challenge = await service.next({
            mode: "braille-reading",
            level: "medio",
            exclude: ["casa", "livro"],
        });

        assert.ok(challenge instanceof BrailleReadingChallenge);
        assert.match(requestedUrl, /nivel=medio/);
        assert.match(requestedUrl, /evitar=casa%2Clivro/);

        globalThis.fetch = async () => {
            throw new Error("offline");
        };
        await assert.rejects(() => service.next(), {message: ChallengeService.LOAD_ERROR});

        globalThis.fetch = async () => ({
            ok: false,
            json: async () => ({error: "Serviço indisponível."}),
        });
        await assert.rejects(() => service.next(), {message: "Serviço indisponível."});
    } finally {
        globalThis.fetch = originalFetch;
    }
});

test("ScoringStrategy, FixedScoring e StreakScoring calculam pontos corretamente", () => {
    assert.throws(() => new ScoringStrategy().pointsFor(), Error);

    const fixed = new FixedScoring(10);
    assert.equal(fixed.pointsFor({level: "dificil", streak: 5, mode: "braille-reading"}), 10);

    const streak = new StreakScoring();
    assert.equal(streak.pointsFor({level: "facil", streak: 1, hadErrors: false, mode: "spelling"}), 10);
    assert.equal(streak.pointsFor({level: "medio", streak: 3, hadErrors: false, mode: "spelling"}), 19);
    assert.equal(streak.pointsFor({level: "dificil", streak: 10, hadErrors: false, mode: "braille-reading"}), 35);
    assert.equal(streak.pointsFor({level: "medio", streak: 3, hadErrors: true, mode: "spelling"}), 15);
});
