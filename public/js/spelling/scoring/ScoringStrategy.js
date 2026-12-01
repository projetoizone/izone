export class ScoringStrategy {
    pointsFor(_context = {}) {
        throw new Error("pointsFor() deve ser implementado pela subclasse.");
    }
}
