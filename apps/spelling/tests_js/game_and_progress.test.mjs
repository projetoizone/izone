import test from "node:test";
import assert from "node:assert/strict";

import {EventEmitter} from "../../../public/js/spelling/utils/EventEmitter.js";
import {BrailleAlphabet} from "../../../public/js/spelling/braille/BrailleAlphabet.js";
import {SpellingChallenge} from "../../../public/js/spelling/challenge/SpellingChallenge.js";
import {BrailleReadingChallenge} from "../../../public/js/spelling/challenge/BrailleReadingChallenge.js";
import {FixedScoring} from "../../../public/js/spelling/scoring/FixedScoring.js";
import {StreakScoring} from "../../../public/js/spelling/scoring/StreakScoring.js";
import {SpellingGame} from "../../../public/js/spelling/game/SpellingGame.js";
import {LocalProgressStore} from "../../../public/js/spelling/progress/LocalProgressStore.js";
import {ApiProgressStore} from "../../../public/js/spelling/progress/ApiProgressStore.js";
import {GameController} from "../../../public/js/spelling/ui/GameController.js";

test("EventEmitter entrega payloads e permite cancelar inscrição", () => {
    const emitter = new EventEmitter();
    const received = [];
    const off = emitter.on("answered", value => received.push(value));

    emitter.emit("answered", 1);
    off();
    emitter.emit("answered", 2);

    assert.deepEqual(received, [1]);
});

test("SpellingGame gerencia rodadas, sequência, troca de estratégia e histórico", async () => {
    const calls = [];
    const service = {
        async next(params) {
            calls.push(params);
            const word = params.level === "medio" ? "café" : "casa";
            return new SpellingChallenge({word, definition: "Def.", example: "", level: params.level});
        },
    };

    const game = new SpellingGame({service, scoring: new StreakScoring()});
    assert.deepEqual(game.checkAnswer("casa"), {status: "invalid"});
    assert.throws(() => game.setScoring({}), TypeError);

    const events = [];
    game.on("roundStarted", c => events.push(["start", c.word]));
    game.on("answered", r => events.push(["answer", r.status, r.score ?? null]));

    game.seedRecentWords(["livro"]);
    await game.startRound();
    assert.deepEqual(calls[0].exclude, ["livro"]);

    const wrong = game.checkAnswer("errada");
    assert.equal(wrong.status, "incorrect");
    assert.equal(game.streak, 0);

    // Como errou na rodada, acerta mas streak não sobe
    const solvedAfterError = game.checkAnswer("casa");
    assert.equal(solvedAfterError.status, "correct");
    assert.equal(solvedAfterError.points, 10);
    assert.equal(game.streak, 0);
    assert.deepEqual(game.checkAnswer("casa"), {status: "invalid"});

    // Próxima rodada sem erros aumenta streak e aceita troca de Strategy em tempo de execução
    game.setLevel("medio");
    await game.nextRound();
    assert.ok(calls[1].exclude.includes("casa"));
    const clean = game.checkAnswer("café");
    assert.equal(clean.points, 15);
    assert.equal(game.streak, 1);

    game.setScoring(new FixedScoring(10));
    await game.nextRound();
    const fixedResult = game.checkAnswer("café");
    assert.equal(fixedResult.points, 10);
    assert.equal(game.streak, 2);
    assert.equal(game.bestStreak, 2);
    assert.equal(events[0][0], "start");
});

test("LocalProgressStore persiste estatísticas e lida com JSON inválido", async () => {
    const memory = new Map();
    const fakeStorage = {
        getItem: key => memory.get(key) ?? null,
        setItem: (key, value) => memory.set(key, value),
    };

    const store = new LocalProgressStore(fakeStorage, "test-key");
    assert.equal(store.load().total_score, 0);

    memory.set("test-key", "{invalido");
    assert.equal(store.load().words_solved, 0);

    await store.saveRound({points: 15, sessionScore: 15, streak: 1, mode: "braille-reading", word: "Casa"});
    const after = await store.saveRound({points: 10, sessionScore: 25, streak: 2, mode: "spelling", word: "casa"});

    assert.equal(after.total_score, 25);
    assert.equal(after.best_session_score, 25);
    assert.equal(after.best_streak, 2);
    assert.equal(after.words_solved, 2);
    assert.equal(after.braille_words_solved, 1);
    assert.equal(after.mastered_count, 1);
    assert.deepEqual(after.recent_words, ["casa"]);
});

test("ApiProgressStore envia POST com CSRFToken e atualiza snapshot", async () => {
    const originalFetch = globalThis.fetch;
    try {
        let sentOptions = null;
        globalThis.fetch = async (_url, options) => {
            sentOptions = options;
            return {
                ok: true,
                json: async () => ({
                    total_score: 40,
                    best_session_score: 20,
                    best_streak: 2,
                    words_solved: 3,
                    braille_words_solved: 1,
                    mastered_count: 3,
                    recent_words: ["café"],
                }),
            };
        };

        const store = new ApiProgressStore({
            url: "/spelling/api/progresso",
            csrfToken: "csrf-123",
            initialData: {total_score: 25, recent_words: ["casa"]},
        });

        assert.equal(store.load().total_score, 25);

        const updated = await store.saveRound({
            points: 15,
            sessionScore: 20,
            streak: 2,
            mode: "braille-reading",
            level: "medio",
            word: "café",
        });

        assert.equal(sentOptions.headers["X-CSRFToken"], "csrf-123");
        assert.equal(updated.total_score, 40);
        assert.deepEqual(store.load().recent_words, ["café"]);
    } finally {
        globalThis.fetch = originalFetch;
    }
});

test("GameController orquestra modos Ler Braille e Soletrar sem acoplamento ao DOM", async () => {
    const handlers = {};
    const rendered = [];
    const progressShown = [];
    const spoken = [];

    const fakeView = {
        challengeUrl: "/api/desafio",
        selectedMode: "braille-reading",
        selectedLevel: "facil",
        selectedScoring: "streak",
        onInput: fn => {
            handlers.input = fn;
        },
        onHear: fn => {
            handlers.hear = fn;
        },
        onSubmit: fn => {
            handlers.submit = fn;
        },
        onNext: fn => {
            handlers.next = fn;
        },
        onModeChange: fn => {
            handlers.mode = fn;
        },
        onLevelChange: fn => {
            handlers.level = fn;
        },
        onScoringChange: fn => {
            handlers.scoring = fn;
        },
        setHearTitle() {},
        setHearLabel() {},
        setAnswerEnabled() {},
        setHearEnabled() {},
        hideNext() {},
        hideLearning() {},
        resetForRound() {},
        showInstructions() {},
        showBrailleDescription() {},
        showFeedback() {},
        showScore() {},
        showLearning() {},
        showNext() {},
        focusAnswerIfLost() {},
        focusNextIfLost() {},
        showProgress: data => progressShown.push(data),
        renderBraille: (text, opts) => rendered.push({text, opts}),
    };

    const fakeSpeech = {
        supported: true,
        say: text => spoken.push(["say", text]),
        speakWord: text => spoken.push(["speakWord", text]),
    };

    const fakeService = {
        async next({mode}) {
            const payload = {word: "casa", definition: "Lar.", example: "", level: "facil"};
            return mode === "braille-reading"
                ? new BrailleReadingChallenge(payload)
                : new SpellingChallenge(payload);
        },
    };

    let savedRound = null;
    const fakeProgressStore = {
        load: () => ({total_score: 10, recent_words: ["livro"]}),
        async saveRound(entry) {
            savedRound = entry;
            return {total_score: 25, recent_words: ["casa", "livro"]};
        },
    };

    const game = new SpellingGame({service: fakeService, scoring: new StreakScoring()});
    const controller = new GameController({
        game,
        view: fakeView,
        speech: fakeSpeech,
        alphabet: new BrailleAlphabet(),
        scoringFactories: {fixed: () => new FixedScoring(10), streak: () => new StreakScoring()},
        progressStore: fakeProgressStore,
    });

    controller.start();
    await new Promise(resolve => setTimeout(resolve, 0));

    // No modo Ler Braille: renderiza sem revelar letras e não fala a resposta no início
    assert.equal(progressShown[0].total_score, 10);
    assert.deepEqual(rendered.at(-1), {text: "casa", opts: {revealLetters: false}});
    assert.equal(spoken.length, 0);

    // Digitar no modo Ler Braille não sobrescreve as células do desafio
    const countBeforeInput = rendered.length;
    handlers.input("ca");
    assert.equal(rendered.length, countBeforeInput);

    // Acertar revela as letras em Braille e salva o progresso
    handlers.submit("casa");
    await new Promise(resolve => setTimeout(resolve, 0));
    assert.deepEqual(rendered.at(-1), {text: "casa", opts: {revealLetters: true}});
    assert.equal(savedRound.mode, "braille-reading");
    assert.equal(progressShown.at(-1).total_score, 25);
});
