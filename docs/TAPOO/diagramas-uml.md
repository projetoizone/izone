# Diagramas UML

Este documento apresenta os diagramas de classes e de casos de uso do Soletrando, refletindo as classes implementadas no frontend (`public/js/spelling/` e `public/js/game.js`) e no backend (`apps/spelling/`).

## 1. Diagrama de Classes

```mermaid
classDiagram
  direction TB

  class EventEmitter {
    -Map listeners
    +on(event, listener) Function
    +emit(event, payload)
  }

  class TextNormalizer {
    +normalize(text)$ string
  }

  class BrailleCell {
    -Set~int~ dots
    +dots int[]
    +has(dot) bool
    +toUnicode() string
  }

  class BrailleAlphabet {
    -Object DOTS$
    +isSupported(character) bool
    +cellFor(character) BrailleCell
    +describeWord(word) string
  }

  class BrailleRenderer {
    -Element container
    -BrailleAlphabet alphabet
    +render(text, options)
  }

  class Challenge {
    <<abstract>>
    -Object data
    +word string
    +definition string
    +example string
    +level string
    +mode* string
    +prompt* string
    +brailleDescription* string
    +mirrorsInput bool
    +initialBrailleText string
    +revealsBrailleLetters bool
    +autoSpeakOnStart bool
    +hearPrompt(alphabet)* Object
    +check(answer)* bool
  }

  class SpellingChallenge {
    +mode string
    +prompt string
    +brailleDescription string
    +mirrorsInput bool
    +autoSpeakOnStart bool
    +hearPrompt() Object
    +check(answer) bool
  }

  class BrailleReadingChallenge {
    +mode string
    +prompt string
    +brailleDescription string
    +initialBrailleText string
    +revealsBrailleLetters bool
    +hearPrompt(alphabet) Object
    +check(answer) bool
  }

  class ChallengeService {
    +LOAD_ERROR$ string
    -Object MODES$
    -string url
    +next(options) Promise~Challenge~
  }

  class ScoringStrategy {
    <<abstract>>
    +pointsFor(context)* int
  }

  class FixedScoring {
    -int points
    +pointsFor() int
  }

  class StreakScoring {
    -Object levelPoints
    -int streakBonus
    -int maxStreakBonus
    -int brailleBonus
    +pointsFor(context) int
  }

  class ProgressStore {
    <<abstract>>
    +load()* Object
    +saveRound(entry)* Promise~Object~
  }

  class LocalProgressStore {
    -Storage storage
    -string key
    +load() Object
    +saveRound(entry) Promise~Object~
  }

  class ApiProgressStore {
    -string url
    -string csrfToken
    -Object snapshot
    +load() Object
    +saveRound(entry) Promise~Object~
  }

  class SpeechService {
    +NO_SPEECH$ string
    -Function onStatus
    -Function onError
    -SpeechSynthesisUtterance currentUtterance
    +supported bool
    +say(text) SpeechSynthesisUtterance
    +speakWord(word) bool
  }

  class SpellingGame {
    -ChallengeService service
    -ScoringStrategy scoring
    -int score
    -int round
    -int streak
    -int bestStreak
    -bool roundHadError
    -Challenge current
    -bool answered
    -string mode
    -string level
    -string[] recentWords
    +setMode(mode)
    +setLevel(level)
    +setScoring(scoring)
    +seedRecentWords(words)
    +startRound() Promise~Challenge~
    +nextRound() Promise~Challenge~
    +checkAnswer(answer) Object
  }

  class GameView {
    -BrailleRenderer braille
    +challengeUrl string
    +progressUrl string
    +selectedMode string
    +selectedLevel string
    +selectedScoring string
    +onSubmit(handler)
    +onInput(handler)
    +onHear(handler)
    +onNext(handler)
    +onModeChange(handler)
    +onLevelChange(handler)
    +onScoringChange(handler)
    +renderBraille(text, options)
    +showProgress(progress)
    +resetForRound()
  }

  class GameController {
    -SpellingGame game
    -GameView view
    -SpeechService speech
    -BrailleAlphabet alphabet
    -Object scoringFactories
    -ProgressStore progressStore
    +start()
  }

  EventEmitter <|-- SpellingGame
  Challenge <|-- SpellingChallenge
  Challenge <|-- BrailleReadingChallenge
  ScoringStrategy <|-- FixedScoring
  ScoringStrategy <|-- StreakScoring
  ProgressStore <|-- LocalProgressStore
  ProgressStore <|-- ApiProgressStore

  BrailleAlphabet ..> BrailleCell : cria
  BrailleRenderer --> BrailleAlphabet
  SpellingChallenge ..> TextNormalizer
  BrailleReadingChallenge ..> TextNormalizer
  ChallengeService ..> SpellingChallenge : instancia
  ChallengeService ..> BrailleReadingChallenge : instancia
  SpellingGame --> ChallengeService
  SpellingGame --> ScoringStrategy
  SpellingGame o-- "0..1" Challenge : current
  GameView *-- BrailleRenderer
  GameController --> SpellingGame
  GameController --> GameView
  GameController --> SpeechService
  GameController --> BrailleAlphabet
  GameController --> ProgressStore

  class User {
    <<accounts.User>>
  }

  class SpellingProgress {
    +User user
    +int total_score
    +int best_session_score
    +int best_streak
    +int words_solved
    +int braille_words_solved
    +DateTime updated_at
    +record_solve(...)
    +to_dict() dict
  }

  class MasteredWord {
    +SpellingProgress progress
    +str word
    +str level
    +str mode
    +int times_solved
    +DateTime last_solved_at
  }

  class GameDjangoView["GameView (Django)"] {
    +get_context_data()
  }

  class ProgressView {
    +get(request) JsonResponse
    +post(request) JsonResponse
  }

  class DicionarioError {
    <<exception>>
  }

  User "1" -- "0..1" SpellingProgress : possui
  SpellingProgress "1" *-- "*" MasteredWord : registra
  GameDjangoView ..> SpellingProgress : consulta progresso inicial
  ProgressView ..> SpellingProgress : lê e atualiza
  ApiProgressStore ..> ProgressView : HTTP GET/POST JSON
  ChallengeService ..> DicionarioError : via /spelling/api/desafio
```
## 2. Diagrama de Casos de Uso

```mermaid
flowchart LR
  Visitante["«ator»\nVisitante"]
  Estudante["«ator»\nEstudante autenticado"]
  Admin["«ator»\nAdministrador"]

  DictAberto["«sistema externo»\nDicionário Aberto API"]
  WebSpeech["«sistema externo»\nWeb Speech API"]

  subgraph Soletrando["Módulo Soletrando e Braille (iZone)"]
    UC01(["UC01: Configurar modo, nível e pontuação"])
    UC02(["UC02: Ouvir palavra ou pontos em Braille"])
    UC03(["UC03: Soletrar palavra ouvindo e ver Braille"])
    UC04(["UC04: Decifrar palavra a partir das células Braille"])
    UC05(["UC05: Consultar definição e histórico na rodada"])
    UC06(["UC06: Salvar progresso local no navegador"])
    UC07(["UC07: Sincronizar progresso e palavras dominadas na conta"])
    UC08(["UC08: Visualizar estatísticas no Meu Perfil"])
    UC09(["UC09: Autenticar-se na plataforma"])
    UC10(["UC10: Gerenciar progressos e palavras no Admin"])
  end

  Estudante -- "generaliza" --> Visitante

  Visitante --> UC01
  Visitante --> UC02
  Visitante --> UC03
  Visitante --> UC04
  Visitante --> UC06

  Estudante --> UC07
  Estudante --> UC08

  Admin --> UC10

  UC03 -. "«include»" .-> UC05
  UC04 -. "«include»" .-> UC05
  UC07 -. "«include»" .-> UC09
  UC08 -. "«include»" .-> UC09

  UC05 --- DictAberto
  UC02 --- WebSpeech
```