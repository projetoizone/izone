// Usa a voz da barra de acessibilidade (accessibility.js): mesma velocidade e
// idioma da leitura do site, sem cortar o "Ouvir página".
export class SpeechService {
   static NO_SPEECH =
     "A leitura em voz alta não é suportada neste navegador, então não é possível ouvir a palavra.";

   #onStatus;
   #onError;
   #currentUtterance = null;

   // onStatus(texto): aviso visual de que a palavra está tocando
   // onError(texto): mensagem a mostrar para a pessoa
   constructor({ onStatus, onError }) {
     this.#onStatus = onStatus;
     this.#onError = onError;
   }

   get supported() {
     return "speechSynthesis" in window;
   }

   // fala o texto; devolve a fala, ou null quando o navegador não tem voz
   say(text) {
     return window.izone?.speak?.(text) || null;
   }

   // Fala a palavra da rodada mostrando na tela que ela está tocando: quem está
   // com o som baixo ou desligado vê que o clique funcionou. O aviso é só visual
   // (aria-hidden), para o leitor de tela não falar por cima da palavra; os erros
   // vão para o feedback, que é lido.
   speakWord(word) {
      const utterance = this.say(word);
      if (!utterance) {
        this.#onError(SpeechService.NO_SPEECH);
        return false;
      }
     
      // só apaga o aviso se nenhuma fala mais nova o tiver mostrado de novo
      this.#currentUtterance = utterance;
      this.#onStatus("Tocando a palavra…");
      const done = () => {
        if (this.#currentUtterance === utterance) this.#onStatus("");
      };
     
      utterance.addEventListener("end", done);
      utterance.addEventListener("error", event => {
        done();
        // "interrupted" e "canceled": outra fala tomou o lugar desta, não é um erro
        if (event.error === "interrupted" || event.error === "canceled") return;
        // o Chrome não deixa falar antes de a pessoa interagir com a página
        this.#onError(
          event.error === "not-allowed"
            ? "Selecione “Ouvir palavra novamente” para ouvir a palavra."
            : "Não foi possível tocar a palavra. Verifique o volume e tente de novo."
        );
      });
      return true;
   }
}