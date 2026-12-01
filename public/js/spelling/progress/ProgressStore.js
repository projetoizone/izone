export const EMPTY_PROGRESS = Object.freeze({
    total_score: 0,
    best_session_score: 0,
    best_streak: 0,
    words_solved: 0,
    braille_words_solved: 0,
    mastered_count: 0,
    recent_words: [],
});

// Contrato abstrato de persistência de progresso (Repository/Strategy).
export class ProgressStore {
    load() {
        throw new Error("load() deve ser implementado pela subclasse.");
    }

    async saveRound(_entry) {
        throw new Error("saveRound() deve ser implementado pela subclasse.");
    }
}
