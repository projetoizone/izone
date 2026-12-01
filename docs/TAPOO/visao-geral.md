# Visão Geral e Impacto Socioeconômico

## 1. Problema socioeconômico e público-alvo

Pessoas com deficiência visual ou baixa visão enfrentam barreiras persistentes no acesso a ferramentas digitais de alfabetização, prática ortográfica em português e aprendizado do Sistema Braille. Grande parte dos jogos educativos disponíveis na web depende exclusivamente de estímulos visuais, não funciona com leitores de tela nem ajusta contraste e tipografia, e ignora a grafia Braille em língua portuguesa (incluindo acentuação e cedilha).

Ao mesmo tempo, familiares, professores e estudantes videntes frequentemente têm dificuldade em visualizar e praticar a correspondência entre letras e células de 6 pontos sem material físico caro (regletes, punções ou linhas Braille).

O módulo **Soletrando e Braille** (app `apps/spelling` dentro da plataforma **iZone**) atende diretamente a esses dois grupos:

- **Pessoas com deficiência visual ou baixa visão:** praticam ortografia e decifração Braille com síntese de voz integrada à barra de acessibilidade (`window.izone.speak`), alto contraste, ampliação de fonte até 200%, foco gerenciado e rótulos `aria-label` que anunciam os pontos das células sem revelar a resposta antecipadamente.
- **Educadores, familiares e estudantes que enxergam:** acompanham em tempo real a formação das células de 6 pontos (incluindo as 12 letras acentuadas e o `ç` da Grafia Braille para a Língua Portuguesa) e consolidam o vocabulário com definições reais do **Dicionário Aberto**.

## 2. Escopo implementado

- **Dois modos de desafio polimórficos:**
  - *Ouvir e soletrar* (`SpellingChallenge`): o estudante ouve a palavra em voz alta, digita sua grafia e visualiza cada letra convertida em célula Braille em tempo real.
  - *Ler em Braille* (`BrailleReadingChallenge`): o sistema exibe a palavra em células Braille e o usuário precisa decifrar e digitar a grafia; usuários de leitores de tela ouvem apenas os números dos pontos (*"Célula 1: pontos 1, 4..."*) antes de responder.
- **Progressão pedagógica + API aberta real:** níveis curados (`Fácil`, `Médio` com acentos/`ç`, `Difícil`) e modo `Aleatório` consultando o **Dicionário Aberto** (`https://api.dicionario-aberto.net`) via proxy Django com cache de 1 hora e proteção contra repetição imediata.
- **Estratégias de pontuação intercambiáveis:** pontuação por dificuldade e sequência sem erros (`StreakScoring`) ou pontuação fixa clássica (`FixedScoring`).
- **Persistência de progresso:** usuários autenticados salvam pontuação acumulada, recorde de sessão, melhor sequência e palavras dominadas no banco de dados (`SpellingProgress` e `MasteredWord`), com exibição integrada na página **Meu Perfil**; visitantes não logados mantêm o progresso no `localStorage` do navegador.

## 3. Executar localmente

No diretório raiz do projeto (com `.env` configurado a partir de `.env.example`):

```bash
uv sync --group dev
uv run python manage.py migrate
uv run python manage.py runserver
```

Acesse http://127.0.0.1:8000/spelling/game.

Para executar os testes:

```bash
# Testes Python/Django e cobertura
uv run coverage run manage.py test --verbosity 2
uv run coverage report

# Testes unitários JavaScript (Node 22+)
node --test --experimental-test-coverage apps/spelling/tests_js/*.test.mjs
```