// Liga eventos do DOM -> modelo e eventos do modelo -> tela.
export class GameController {
   #game;
   #view;
   #speech;

   constructor({ game, view, speech }) {
     this.#game = game;
     this.#view = view;
     this.#speech = speech;

     // sem voz no navegador não dá para ouvir a palavra; o botão fica desativado,
     // como o "Ouvir página"
     if (!speech.supported) {
       view.setHearTitle("Leitura em voz alta não é suportada neste navegador");
     }

     game.on("roundStarted", challenge => this.#onRoundStarted(challenge));
     game.on("answered", result => this.#onAnswered(result));

     // O Braille acompanha a resposta digitada.
     view.onInput(text => view.renderBraille(text));
     view.onHear(() => this.#hearAgain());
     view.onSubmit(answer => this.#submit(answer));
     view.onNext(() => this.#loadRound(true));
   }

   // Inicia a primeira rodada.
   start() {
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
     this.#view.resetForRound();
     this.#view.showFeedback("Ouça a palavra e digite sua resposta.");
     this.#speech.speakWord(challenge.word);
   }

   #hearAgain() {
      if (this.#game.current) {
        this.#speech.speakWord(this.#game.current.word);
      }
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
        view.showFeedback("Correto! Muito bem.");
        view.showScore(result.score);
        view.showLearning(result.challenge);
        view.showNext("Próxima palavra");
        view.setAnswerEnabled(false);
        // a resposta foi desativada com o foco nela; o próximo passo é a próxima palavra
        view.focusNextIfLost();

        this.#speech.say("Correto! Muito bem.");
      } else {
        view.showFeedback("Ainda não está correto. Tente novamente.");

        this.#speech.say("Resposta incorreta. Tente novamente.");
      }
   }
}