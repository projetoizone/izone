import {EMPTY_PROGRESS, ProgressStore} from "./ProgressStore.js";

// Persistência na conta do estudante via endpoint Django (/spelling/api/progresso).
export class ApiProgressStore extends ProgressStore {
    #url;
    #csrfToken;
    #snapshot;

    constructor({url, csrfToken, initialData = null}) {
        super();
        this.#url = url;
        this.#csrfToken = csrfToken;
        this.#snapshot = initialData ? {...EMPTY_PROGRESS, ...initialData} : {...EMPTY_PROGRESS};
    }

    load() {
        return {
            ...this.#snapshot,
            recent_words: [...(this.#snapshot.recent_words || [])],
        };
    }

    async saveRound({points, sessionScore, streak, mode, level, word}) {
        const response = await fetch(this.#url, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": this.#csrfToken,
            },
            body: JSON.stringify({
                points,
                session_score: sessionScore,
                streak,
                mode,
                level,
                word,
            }),
        });

        if (!response.ok) {
            throw new Error("Não foi possível salvar seu progresso na conta.");
        }

        this.#snapshot = await response.json();
        return this.load();
    }
}
