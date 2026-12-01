// Liga eventos do DOM -> modelo e eventos do modelo -> tela.
export class GameController {
    #game;
    #view;
    #speech;
    #alphabet;
    #scoringFactories;

    #progressStore

    constructor({game, view, speech, alphabet, scoringFactories, progressStore}) {
        this.#game = game;
        this.#view = view;
        this.#speech = speech;
        this.#alphabet = alphabet;
        this.#scoringFactories = scoringFactories;

        this.#progressStore = progressStore

        // sem voz no navegador não dá para ouvir a palavra; o botão fica desativado,
        // como o "Ouvir página"
        if (!speech.supported) {
            view.setHearTitle("Leitura em voz alta não é suportada neste navegador");
        }

        game.on("roundStarted", challenge => this.#onRoundStarted(challenge));
        game.on("answered", result => this.#onAnswered(result));

        // O Braille acompanha a resposta digitada.
        view.onInput(text => {
            if (this.#game.current?.mirrorsInput) {
                view.renderBraille(text, {revealLetters: true});
            }
        });
        view.onHear(() => this.#hearAgain());
        view.onSubmit(answer => this.#submit(answer));
        view.onNext(() => this.#loadRound(true));

        view.onModeChange(mode => {
            this.#game.setMode(mode);
            this.#loadRound(true);
        });
        view.onLevelChange(level => {
            this.#game.setLevel(level);
            this.#loadRound(true);
        });
        view.onScoringChange(key => {
            const factory = this.#scoringFactories[key];
            if (factory) this.#game.setScoring(factory());
        });
    }

    // Inicia a primeira rodada.
    start() {
        const initialProgress = this.#progressStore?.load();
        if (initialProgress) {
            this.#view.showProgress(initialProgress);
            this.#game.seedRecentWords(initialProgress.recent_words);
        }
        this.#game.setMode(this.#view.selectedMode);
        this.#game.setLevel(this.#view.selectedLevel);
        this.#loadRound(false);
    }

    // startedByUser: a rodada foi pedida pelo botão "Próxima palavra" ou
    // "Tentar novamente". Na primeira rodada, ao abrir a página, o foco não muda.
    async #loadRound(startedByUser) {
        const view = this.#view;

        view.setAnswerEnabled(false);
        view.setHearEnabled(false);
        view.hideNext();
        view.hideLearning();
        view.showFeedback("Carregando palavra do dicionário...");

        try {
            if (this.#game.current) {
                await this.#game.nextRound(); // dispara "roundStarted"
            } else {
                await this.#game.startRound(); // dispara "roundStarted"
            }

            view.setAnswerEnabled(true);
            if (startedByUser) view.focusAnswerIfLost();
        } catch (error) {
            console.error(error);

            view.showFeedback(error.message);
            view.showNext("Tentar novamente");
            if (startedByUser) view.focusNextIfLost();
        } finally {
            view.setHearEnabled(this.#speech.supported);
        }
    }

    #onRoundStarted(challenge) {
        const view = this.#view;
        const cue = challenge.hearPrompt(this.#alphabet);

        this.#view.resetForRound();
        view.showInstructions(challenge.prompt);
        view.showBrailleDescription(challenge.brailleDescription);
        view.setHearLabel(cue.buttonLabel);
        view.renderBraille(challenge.initialBrailleText, {
            revealLetters: challenge.revealsBrailleLetters,
        });

        if (challenge.autoSpeakOnStart) {
            view.showFeedback("Ouça a palavra e digite sua resposta.");
            this.#speech.speakWord(cue.text);
        } else {
            view.showFeedback("Observe as células em Braille e digite a palavra.");
        }
    }

    #hearAgain() {
        if (!this.#game.current) return;

        const cue = this.#game.current.hearPrompt(this.#alphabet);
        this.#speech.speakWord(cue.text);
    }

    #submit(answer) {
        const result = this.#game.checkAnswer(answer);

        if (result.status === "invalid") {
            this.#view.showFeedback("Esta rodada já foi concluída ou ainda não começou.");
        }
        // "correct" e "incorrect" chegam pelo evento "answered"
    }

    #onAnswered(result) {
        const view = this.#view;

        if (result.status === "correct") {
            view.showFeedback(`Correto! Você ganhou ${result.points} pontos.`);
            view.showScore(result.score, result.streak);
            view.renderBraille(result.challenge.word, {revealLetters: true});
            view.showLearning(result.challenge);
            view.showNext("Próxima palavra");
            view.setAnswerEnabled(false);
            // a resposta foi desativada com o foco nela; o próximo passo é a próxima palavra
            view.focusNextIfLost();

            this.#speech.say(`Correto! A palavra é ${result.challenge.word}.`);
            this.#saveProgress(result);
        } else {
            view.showScore(this.#game.score, result.streak);
            view.showFeedback("Ainda não está correto. Tente novamente.");

            this.#speech.say("Resposta incorreta. Tente novamente.");
        }
    }

    async #saveProgress(result) {
        if (!this.#progressStore) return;
        try {
            const updated = await this.#progressStore.saveRound({
                points: result.points,
                sessionScore: result.score,
                streak: result.streak,
                mode: result.challenge.mode,
                level: result.challenge.level,
                word: result.challenge.word,
            });
            this.#view.showProgress(updated);
        } catch (error) {
            console.error(error);
        }
    }
}
