# Relatório de Testes de Software

## 1. Estratégia de testes adotada

Os testes do módulo **Soletrando e Braille** foram estruturados em três níveis complementares:

1. **Testes unitários e de orquestração em JavaScript (`node --test`):** validam as regras de domínio, normalização, Braille, polimorfismo de desafios, estratégias de pontuação, armazenamento e o controlador (`GameController` com dublês de `view` e `speech`), aproveitando que a arquitetura desacoplada não depende de navegador para o núcleo do jogo.
2. **Testes unitários e de integração em Python (`django.test.TestCase` + `coverage`):** validam o banco curado (`word_bank.py`), a compatibilidade de todas as palavras com a regex Braille (`PLAYABLE`), o cliente da API do **Dicionário Aberto** (com `unittest.mock.patch` e cache de 1h), a renderização dos templates, a persistência (`SpellingProgress` e `MasteredWord`), a API `/spelling/api/progresso` (autenticação, validação de entrada e atualização de estatísticas) e a exibição integrada no **Meu Perfil**.
3. **Verificação automatizada de acessibilidade (`pa11y-ci`) e testes manuais no navegador:** executam `axe` e `htmlcs` no padrão **WCAG 2.2 AA** contra o servidor Django em `/spelling/game`, complementados por checagem manual de síntese de voz (`Web Speech API`), leitura com teclado e persistência no navegador/conta.

## 2. O que foi coberto e o que ficou fora de escopo

- **Coberto pelos testes automatizados:**
  - `TextNormalizer`, `BrailleCell`, `BrailleAlphabet`;
  - `Challenge`, `SpellingChallenge`, `BrailleReadingChallenge`, `ChallengeService`;
  - `ScoringStrategy`, `FixedScoring`, `StreakScoring`;
  - `EventEmitter`, `SpellingGame`;
  - `ProgressStore`, `LocalProgressStore`, `ApiProgressStore`;
  - `GameController` (fluxo completo de inicialização, alternância de modos e gravação de progresso);
  - `apps/spelling`: `word_bank.py`, `dicionario_aberto.py`, `models.py`, `views.py`, `urls.py`, `admin.py`, `braille.css` e integração no `MeuPerfilView`;
  - Conformidade WCAG 2AA na rota `/spelling/game` via `pa11y-ci`.
- **Fora do escopo automatizado (testado manualmente):**
  - Manipulação direta do DOM em `GameView.js` e `BrailleRenderer.js` (exigem navegador real / JSDOM, mantidos intencionalmente finos e sem regras de negócio);
  - Áudio efetivo emitido por `window.speechSynthesis` em `SpeechService.js` (depende das vozes instaladas no sistema operacional e de interação do usuário no navegador).

## 3. Evidências de execução

### 3.1. Testes JavaScript (`node --test --experimental-test-coverage apps/spelling/tests_js/*.test.mjs`)

- **Resultado:** 13 testes executados, **13 aprovados**, 0 falhas (`116 ms`).
- **Cobertura consolidada:** **93,44%** de linhas, **80,92%** de branches e **77,88%** de funções.

```text
✔ TextNormalizer normaliza acentos NFD/NFC e maiúsculas em pt-BR (0.6316ms)
✔ BrailleCell ordena pontos, remove duplicatas e gera caractere Unicode (0.6293ms)
✔ BrailleCell rejeita pontos fora do intervalo 1..6 (0.3347ms)
✔ BrailleAlphabet cobre letras base, acentos em português e descreve células (0.2054ms)
✔ Challenge é abstrata e congela os dados recebidos (1.0246ms)
✔ SpellingChallenge e BrailleReadingChallenge respondem polimorficamente (1.654ms)
✔ ChallengeService instancia a subclasse conforme o modo e trata falhas de rede (0.5449ms)
✔ ScoringStrategy, FixedScoring e StreakScoring calculam pontos corretamente (0.1843ms)
✔ EventEmitter entrega payloads e permite cancelar inscrição (1.091ms)
✔ SpellingGame gerencia rodadas, sequência, troca de estratégia e histórico (1.274ms)
✔ LocalProgressStore persiste estatísticas e lida com JSON inválido (0.487ms)
✔ ApiProgressStore envia POST com CSRFToken e atualiza snapshot (0.3286ms)
✔ GameController orquestra modos Ler Braille e Soletrar sem acoplamento ao DOM (3.8317ms)
ℹ tests 13
ℹ suites 0
ℹ pass 13
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 116.0943
ℹ start of coverage report
ℹ ------------------------------------------------------------------------------------------------------------------------------------------------
ℹ file                             | line % | branch % | funcs % | uncovered lines
ℹ ------------------------------------------------------------------------------------------------------------------------------------------------
ℹ public                           |        |          |         | 
ℹ  js                              |        |          |         | 
ℹ   spelling                       |        |          |         | 
ℹ    braille                       |        |          |         | 
ℹ     BrailleAlphabet.js           | 100.00 |    88.89 |  100.00 | 
ℹ     BrailleCell.js               | 100.00 |   100.00 |  100.00 | 
ℹ    challenge                     |        |          |         | 
ℹ     BrailleReadingChallenge.js   | 100.00 |   100.00 |  100.00 | 
ℹ     Challenge.js                 |  85.00 |   100.00 |   40.00 | 21-22 25-26 34-35
ℹ     ChallengeService.js          | 100.00 |    80.00 |   80.00 | 
ℹ     SpellingChallenge.js         |  92.86 |   100.00 |   66.67 | 9-10
ℹ    game                          |        |          |         | 
ℹ     SpellingGame.js              |  98.50 |    96.15 |   78.95 | 117-118
ℹ    progress                      |        |          |         | 
ℹ     ApiProgressStore.js          |  95.74 |    62.50 |  100.00 | 41-42
ℹ     LocalProgressStore.js        |  97.18 |    51.85 |  100.00 | 51-52
ℹ     ProgressStore.js             |  80.00 |   100.00 |    0.00 | 14-15 18-19
ℹ    scoring                       |        |          |         | 
ℹ     FixedScoring.js              | 100.00 |   100.00 |  100.00 | 
ℹ     ScoringStrategy.js           | 100.00 |   100.00 |  100.00 | 
ℹ     StreakScoring.js             | 100.00 |    90.00 |  100.00 | 
ℹ    ui                            |        |          |         | 
ℹ     GameController.js            |  81.29 |    56.52 |   66.67 | 23-24 32-33 40-41 44-45 48-49 78 86-90 109-110 117-121 127-128 148-152 168-169
ℹ    utils                         |        |          |         | 
ℹ     EventEmitter.js              | 100.00 |    85.71 |  100.00 | 
ℹ     TextNormalizer.js            | 100.00 |   100.00 |  100.00 | 
ℹ ------------------------------------------------------------------------------------------------------------------------------------------------
ℹ all files                        |  93.44 |    80.92 |   77.88 | 
ℹ ------------------------------------------------------------------------------------------------------------------------------------------------
ℹ end of coverage report
```

### 3.2. Testes Python/Django (`uv run coverage run manage.py test --verbosity 2` e `uv run coverage report`)

- **Resultado:** 166 testes executados na suíte completa do projeto, **166 aprovados**, 0 falhas (23,1 s).

- **Cobertura global do repositório:** **96%** (com destaque para os módulos do app spelling):

```text
Name                                  Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------------------------------------
apps\accounts\admin.py                    1      0      0      0   100%
apps\accounts\apps.py                     5      0      0      0   100%
apps\accounts\constants.py                4      0      0      0   100%
apps\accounts\context_processors.py       6      0      2      0   100%
apps\accounts\enums.py                   23      0      0      0   100%
apps\accounts\forms.py                    6      0      0      0   100%
apps\accounts\models.py                  12      0      0      0   100%
apps\accounts\preferences.py             28      0     16      0   100%
apps\accounts\signals.py                  9      0      2      0   100%
apps\accounts\urls.py                     5      0      0      0   100%
apps\accounts\views.py                   38      0      2      0   100%
apps\learning\admin.py                    1      0      0      0   100%
apps\learning\apps.py                     3      0      0      0   100%
apps\learning\dictionary.py              62      4     14      2    92%   65-66, 79, 93
apps\learning\forms.py                   27      0      4      0   100%
apps\learning\models.py                   1      0      0      0   100%
apps\learning\nasa_images.py            143      9     26      3    93%   90, 124-125, 175-176, 220, 226, 250-251
apps\learning\urls.py                     4      0      0      0   100%
apps\learning\views.py                  183      2     26      3    98%   113, 115, 489->491
apps\learning\wikipedia.py              193      4     38      2    97%   88-89, 269, 280
apps\spelling\admin.py                   11      0      0      0   100%
apps\spelling\apps.py                     3      0      0      0   100%
apps\spelling\dicionario_aberto.py       62      1     18      2    96%   62, 73->70
apps\spelling\models.py                  47      2      6      1    94%   26, 39->exit, 87
apps\spelling\urls.py                     4      0      0      0   100%
apps\spelling\views.py                   68      0     16      0   100%
apps\spelling\word_bank.py               14      0      2      0   100%
config\settings.py                       40      6      4      2    82%   44-45, 166-174
config\urls.py                            4      0      0      0   100%
---------------------------------------------------------------------------------
TOTAL                                  1007     28    176     15    96%
```

### 3.3. Auditoria de acessibilidade (pa11y-ci)

- **Resultado:** **14 de 14 URLs aprovadas**, 0 erros (incluindo http://127.0.0.1:8000/spelling/game com os seletores de modo, nível e pontuação e o cartão de progresso).
