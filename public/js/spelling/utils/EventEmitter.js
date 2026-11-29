// Observer: quem quiser saber o que acontece no jogo se inscreve com on().
export class EventEmitter {
   #listeners = new Map();

   on(event, listener) {
      if (!this.#listeners.has(event)) this.#listeners.set(event, new Set());
      this.#listeners.get(event).add(listener);
      return () => this.#listeners.get(event).delete(listener); // cancela a inscrição
   }

   emit(event, payload) {
      for (const listener of this.#listeners.get(event) ?? []) listener(payload);
   }
}