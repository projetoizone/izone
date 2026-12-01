import { EMPTY_PROGRESS, ProgressStore } from "./ProgressStore.js";

// Fallback para visitantes não autenticados: salva o progresso no navegador.
export class LocalProgressStore extends ProgressStore {
    static #MAX_RECENT = 15;

    #storage;
    #key;

    constructor(storage = window.localStorage, key = "izone-spelling-progress") {
        super();
        this.#storage = storage;
        this.#key = key;
    }

    load() {
        try {
            const raw = this.#storage?.getItem(this.#key);
            if (!raw) return { ...EMPTY_PROGRESS, recent_words: [] };
            const parsed = JSON.parse(raw);
            return this.#normalize(parsed);
        } catch {
            return { ...EMPTY_PROGRESS, recent_words: [] };
        }
    }

    async saveRound({ points, sessionScore, streak, mode, word }) {
        const current = this.load();
        const cleanedWord = String(word || "").trim().toLocaleLowerCase("pt-BR");

        const masteredSet = new Set(current.mastered_words || current.recent_words);
        if (cleanedWord) masteredSet.add(cleanedWord);

        const recent = current.recent_words.filter(item => item !== cleanedWord);
        if (cleanedWord) recent.unshift(cleanedWord);

        const updated = {
            total_score: current.total_score + Math.max(0, Number(points) || 0),
            best_session_score: Math.max(current.best_session_score, Number(sessionScore) || 0),
            best_streak: Math.max(current.best_streak, Number(streak) || 0),
            words_solved: current.words_solved + 1,
            braille_words_solved: current.braille_words_solved + (mode === "braille-reading" ? 1 : 0),
            mastered_words: [...masteredSet],
            mastered_count: masteredSet.size,
            recent_words: recent.slice(0, LocalProgressStore.#MAX_RECENT),
        };

        try {
            this.#storage?.setItem(this.#key, JSON.stringify(updated));
        } catch {
            // Armazenamento indisponível ou bloqueado; mantém o estado em memória.
        }

        return this.#normalize(updated);
    }

    #normalize(data) {
        const masteredWords = Array.isArray(data?.mastered_words) ? data.mastered_words : [];
        const recentWords = Array.isArray(data?.recent_words) ? data.recent_words : [];
        return {
            total_score: Number(data?.total_score) || 0,
            best_session_score: Number(data?.best_session_score) || 0,
            best_streak: Number(data?.best_streak) || 0,
            words_solved: Number(data?.words_solved) || 0,
            braille_words_solved: Number(data?.braille_words_solved) || 0,
            mastered_words: masteredWords,
            mastered_count: Number(data?.mastered_count) || masteredWords.length,
            recent_words: recentWords,
        };
    }
}
