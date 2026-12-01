# Relatório de refatorações do iZone

Este relatório lista as refatorações feitas no iZone até 30/11/2026: o problema no código, a refatoração aplicada e como foi garantido que o comportamento não mudou. Os nomes das refatorações seguem o catálogo de Martin Fowler (*Refactoring*, 2ª edição).

Desde que o CI foi criado (PR #38), a garantia principal é a mesma: os testes automáticos rodam no CI antes e depois da mudança, e o pull request só entra na `main` com todos passando. Nas mudanças de JavaScript, que não tem testes automáticos, os roteiros manuais do [plano de testes](plano-de-testes.md) foram executados e registrados no pull request.

Algumas refatorações vieram junto com uma correção ou uma funcionalidade nova no mesmo pull request. Nesses casos, o relatório separa o que foi refatoração do que mudou de comportamento.

## Resumo

| # | Refatoração | Onde | Pull request |
|---|---|---|---|
| R1 | Dividir o backend em três apps | `../../apps` | #33 |
| R2 | Extrair a validação das preferências | `../../apps/accounts/preferences.py` | #40 |
| R3 | Reaproveitar o layout comum na página do Soletrando | `spelling/index.html` | #40 |
| R4 | Extrair a função `focusIfLost()` | `../../public/js/game.js` | #43 |
| R5 | Extrair o layout `.with-sidebar` e o espaçamento `--gutter` | `../../public/css/style.css` | #46 |
| R6 | Trocar o algoritmo que monta o texto lido em voz alta | `../../public/js/accessibility.js` | #47 |
| R7 | Extrair `applyTheme()` e `showTheme()` | `../../public/js/accessibility.js` | #48, #49 |
| R8 | Generalizar o *mixin* de status e extrair a paginação | `../../apps/learning/views.py` | #52 |
| R9 | Mover as chamadas ao Dicionário Aberto do navegador para o servidor | `../../apps/spelling`, `public/js/game.js` | #53 |
| R10 | Tirar a configuração do código | `../../config/settings.py` | #54, #56 |
| R11 | Dividir o `game.js` em classes | `../../public/js/game.js`, `public/js/spelling/` | #55 |
| R12 | Remover templates sem rota (*Código Morto*)| `learning/curso-detalhe.html`, `learning/tutorial-detalhe.html` e `learning/login.html` | #59 |
| R13 | Dividir arquivo de testes com mais de 2.000 linhas em `learning/`| `apps/learning/tests.py` | #59 |
| R14 | Trocar os valores soltos do CSS por variáveis de tema e reorganizar o visual | `../../public/css`, templates | #64, #66, #67, #68 e #69 |
| R15 | Remover a folha de estilos sem uso do jogo (*Código Morto*) | `public/css/gameStyle.css` | #69 |

## R1. Dividir o backend em três apps

- **Problema:** todo o backend ficava numa única app Django, `app/`. O jogo Soletrando, que também é da disciplina de TAPOO, ia entrar no mesmo lugar que as contas e a plataforma de estudos.
- **Refatoração:** *Mover Função* e *Extrair Módulo*, em escala de app. O código foi dividido em `../../apps/accounts` (contas e preferências), `apps/learning` (a plataforma) e `apps/spelling` (o jogo), cada uma com as suas rotas, modelos, *views* e testes.
- **Resultado:** cada app pode mudar sem mexer nas outras, e as rotas ficaram organizadas por área: `/learning/`, `/accounts/`, `/spelling/`.
- **Garantia:** na época, o projeto ainda não tinha testes automáticos. Os primeiros vieram com o PR #38. A reorganização só moveu arquivos e ajustou as rotas e as configurações: 90 linhas adicionadas e 32 removidas, em 37 arquivos.
- **Pull request:** #33 (fecha a issue #30).

## R2. Extrair a validação das preferências

- **Problema:** a validação do tema, do contraste e do tamanho da fonte estava dentro de `UpdatePreferencesView`. O cadastro também precisava validar as mesmas preferências, o que levaria a uma segunda cópia.
- **Refatoração:** *Extrair Função*, e depois *Mover Função* para um módulo próprio: `clean_preferences()` e `update_preferences()` em `../../apps/accounts/preferences.py`, usadas pelas duas *views*.
- **Resultado:** uma única regra de validação para as preferências, em qualquer lugar onde elas são salvas.
- **Garantia:** os 10 testes de `UpdatePreferencesViewTests` continuaram passando. Os novos testes do cadastro passam pela mesma função.
- **Mudança de comportamento no mesmo PR:** o cadastro passou a guardar as preferências escolhidas antes dele. Duas mensagens de erro foram corrigidas.
- **Pull request:** #40.

## R3. Reaproveitar o layout comum na página do Soletrando

- **Problema:** a página do jogo era um HTML completo e independente, com cabeçalho e rodapé próprios. Ela não tinha a barra de acessibilidade, ignorava as preferências salvas e não tinha caminho de volta para o resto do site.
- **Refatoração:** *Substituir Duplicação por Herança de Template*. A página passou a herdar de `learning/base.html` e só define o bloco do conteúdo.
- **Resultado:** o jogo ganhou de graça tudo o que o layout comum tem: link para pular ao conteúdo, menu, barra de acessibilidade e preferências.
- **Garantia:** o conteúdo do jogo ficou igual. Novos testes conferem que a página usa o layout comum e tem o link para pular ao conteúdo, e o jogo foi conferido no Chrome.
- **Pull request:** #40.

## R4. Extrair a função `focusIfLost()`

- **Problema:** o `game.js` movia o foco do teclado em três lugares diferentes, cada um com a sua lógica: depois de um acerto, depois de uma falha ao carregar a palavra e ao carregar uma palavra nova. Os três tinham defeitos: às vezes o foco se perdia, às vezes era roubado de onde o usuário estava.
- **Refatoração:** *Extrair Função*. Os três casos passaram a chamar `focusIfLost(element)`, que só move o foco quando o elemento focado sumiu, foi desabilitado ou ficou oculto.
- **Resultado:** uma única regra para o foco no jogo, e os três defeitos corrigidos de uma vez.
- **Garantia:** o roteiro MT-01 (teclado) foi executado com teclas de verdade em cada caso, e os 42 testes Python continuaram passando.
- **Mudança de comportamento no mesmo PR:** a correção dos três defeitos de foco.
- **Pull request:** #43.

## R5. Extrair o layout `.with-sidebar` e o espaçamento `--gutter`

- **Problema:** as páginas de cursos e da comunidade tinham grades de duas colunas escritas direto no HTML, em pixels. As margens laterais eram números repetidos em vários seletores. Com zoom ou texto ampliado, as colunas não se reorganizavam.
- **Refatoração:** *Extrair Classe*, aplicada ao CSS: um layout reutilizável `.with-sidebar` (`.sidebar` e `.not-sidebar`), com a largura em `--sidebar-width`. E *Substituir Número Mágico por Constante*: a variável `--gutter: min(1.5rem, 5vw)` no lugar das margens repetidas.
- **Resultado:** as duas páginas usam o mesmo layout, que coloca as colunas lado a lado quando há espaço e as empilha quando não há.
- **Garantia:** com 1280 px de largura, as medidas ficaram iguais às de antes: uma barra de filtros de 257 px e uma barra lateral de 377 px. O roteiro MT-03 (ampliação) não encontrou problemas, e um teste novo confere que as duas páginas usam o layout empilhável.
- **Pull request:** #46.

## R6. Trocar o algoritmo que monta o texto lido em voz alta

- **Problema:** a leitura em voz alta pegava o texto da página com `innerText`. Isso não permite saber em que lugar da página está cada frase falada, então não dava para destacar o trecho sendo lido.
- **Refatoração:** *Substituir Algoritmo*. A função `readableText()` percorre os nós de texto da página e guarda, para cada caractere, o nó de onde ele veio. Assim, cada frase falada corresponde a um trecho (`Range`) da página. A divisão em frases continuou a mesma.
- **Resultado:** a base para o destaque da frase e da palavra sendo lidas, sem alterar o HTML da página.
- **Garantia:** o roteiro MT-04 foi executado em todas as páginas com um motor de fala simulado, e cada frase e palavra destacada correspondeu ao texto falado. Os testes conferem que o JavaScript e o CSS usam os mesmos nomes de destaque.
- **Mudança de comportamento no mesmo PR:** o destaque em si. Os ícones decorativos deixaram de ser lidos, e os textos passaram a ser lidos como escritos, e não em maiúsculas.
- **Pull request:** #47.

## R7. Extrair `applyTheme()` e `showTheme()`

- **Problema:** o seletor de temas novo (#48) e os botões C e ◐, que as páginas do protótipo estático ainda usam, aplicavam o tema cada um do seu jeito. Os botões tinham perdido o seu código no #48 e pararam de funcionar.
- **Refatoração:** *Extrair Função*. `applyTheme(theme, contrast)` aplica e salva o tema, e `showTheme()` atualiza o controle que a página tiver: o valor do seletor ou o `aria-pressed` dos botões. E *Introduzir Cláusula de Guarda*: `saveUserPreferences()` sai logo no início quando a página não tem usuário (`window.user`), em vez de lançar um erro.
- **Resultado:** um único caminho para trocar o tema, usado pelos dois tipos de controle.
- **Garantia:** um teste novo confere que todo `data-action` das páginas estáticas é tratado pelo `accessibility.js`. Ele falhava na `main` antes da correção. Os dois controles foram conferidos no Chrome.
- **Pull requests:** #48 e #49.

## R8. Generalizar o *mixin* de status e extrair a paginação

- **Problema:** a página de imagens da NASA tinha um *mixin* próprio, `SpaceImagesMixin`, que respondia 404 ou 502 conforme o contexto. A paginação e o link "Voltar aos resultados" estavam dentro das *views* da NASA. A página da Wikipédia precisava de tudo isso igual. Além disso, `page_number()` usava o número máximo de páginas da NASA fixo no código.
- **Refatoração:**
  - *Renomear* e generalizar: `SpaceImagesMixin` virou `StatusFromContextMixin`, que serve a qualquer página. O método `get` foi dividido, e a parte reutilizável ficou em `render_context()`.
  - *Extrair Função*: `page_links()` monta os links entre as páginas de uma pesquisa, e `back_link()` monta o link de voltar aos resultados.
  - *Parametrizar Função*: `page_number(value, last)` recebe o limite de páginas de cada API.
- **Resultado:** as quatro *views* das duas integrações usam o mesmo código para status, paginação e voltar aos resultados. A próxima integração já o encontra pronto.
- **Garantia:** os 24 testes da NASA (`SpaceImageSearchTests` e `SpaceImageDetailTests`) passaram sem mudança, antes e depois. A refatoração foi feita depois que os testes novos da Wikipédia passaram, seguindo o ciclo do TDD (vermelho, verde, refatorar).
- **Pull request:** #52.

## R9. Mover as chamadas ao Dicionário Aberto do navegador para o servidor

- **Problema:** o `game.js` chamava a API do Dicionário Aberto direto do navegador (`fetchJSON`, `getRandomWord`, `getWordDefinition`), enquanto o resto do site consulta as APIs pelo servidor. Os erros eram tratados de outra forma, e nada disso tinha teste.
- **Refatoração:** *Mover Função*, entre camadas. A consulta passou para `../../apps/spelling/dicionario_aberto.py`, e o jogo pede a palavra da rodada à rota `/spelling/api/desafio`. Junto, as duas funções `speak()` do `game.js` viraram uma só.
- **Resultado:** o `game.js` caiu de 439 para 338 linhas, e o jogo segue o mesmo padrão do dicionário de inglês.
- **Garantia:** 7 testes novos (`ChallengeApiTests`) cobrem a consulta, com o Dicionário Aberto trocado por respostas falsas.
- **Pull request:** #53.

## R10. Tirar a configuração do código

- **Problema:** a chave secreta do Django, o modo de depuração, os endereços aceitos e o banco de dados estavam escritos no `settings.py`. A chave secreta estava no repositório público, e implantar exigiria editar o código.
- **Refatoração:** *Substituir Literal por Variável de Ambiente*, aplicando o princípio de configuração no ambiente: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` e `DJANGO_CSRF_TRUSTED_ORIGINS` (#54), e depois `DATABASE_URL` (#56), lidos do ambiente ou de um arquivo `../../.env` fora do repositório.
- **Resultado:** nenhum segredo no código, e a mesma imagem Docker serve para qualquer ambiente.
- **Garantia:** os testes passaram com a configuração vinda do ambiente. O CI pegou a falta da chave no seu próprio ambiente antes do merge (ver o [relatório de testes](relatorio-de-testes.md#defeitos-encontrados)).
- **Pull requests:** #54 e #56.

## R11. Dividir o `game.js` em classes

- **Problema:** o `game.js` concentrava num só arquivo o alfabeto Braille, o desenho das células, a busca das palavras, a pontuação, a fala e a interface do jogo.
- **Refatoração:** *Extrair Classe*, várias vezes, e o padrão *Strategy* para a pontuação. O código foi dividido em classes, cada uma num arquivo de `../../public/js/spelling`: `BrailleAlphabet`, `BrailleCell` e `BrailleRenderer`; `Challenge`, `SpellingChallenge` e `ChallengeService`; `ScoringStrategy` e `FixedScoring`; `SpeechService`, `GameController`, `GameView`, `SpellingGame`, `EventEmitter` e `TextNormalizer`.
- **Resultado:** o `game.js` caiu de 338 para 44 linhas, que só montam as peças e as ligam. As 14 classes ficam em módulos JavaScript em `../../public/js/spelling`, separadas em Braille, desafios, pontuação, fala, modelo (`SpellingGame`, que avisa a interface por eventos, no padrão *Observer*) e interface (`GameView` e `GameController`). Uma nova regra de pontuação vira uma nova estratégia, sem mexer no jogo.
- **Garantia:** os testes automáticos do Soletrando passaram no CI antes e depois. Como o JavaScript não tem testes automáticos, o jogo foi conferido no Chrome em 30/11, com o Dicionário Aberto de verdade: errar e acertar a palavra, a pontuação, a definição depois do acerto, o foco indo para "Próxima palavra" e voltando ao campo de resposta na rodada seguinte, sem erros no console. O comportamento ficou o mesmo, inclusive a função `focusIfLost()` da R4, que virou um método da `GameView`.
- **Pull request:** #55, feito para a disciplina de TAPOO e incorporado em 30/11.

## R12. Remover templates sem rota (*Código Morto*)

- **Problema:** `learning/curso-detalhe.html`, `learning/tutorial-detalhe.html` e `learning/login.html` nunca eram utilizados.
- **Refatoração:** remocão dos arquivos.
- **Resultado:** melhor organização de arquivos e sem necessidade de manter código não utilizado
- **Garantia:** os testes automáticos passaram no CI antes e depois.
- **Pull request:** #59

## R13. Dividir arquivo de testes com mais de 2.000 linhas em `learning/`

- **Problema:** arquivo `apps/learning/tests.py` com mais de 2.000 linhas, difícil manter e debuggar.
- **Refatoração:** divisão em vários arquivos na pasta `apps/learning/tests/`.
- **Resultado:** melhor organização de arquivos e mais fácil manter
- **Garantia:** os testes automáticos continuam rodando e passando no CI.
- **Pull request:** #59

## R14. Trocar os valores soltos do CSS por variáveis de tema e reorganizar o visual

- **Problema:** cores de sombra, raios, larguras e espaçamentos se repetiam como números soltos em `style.css` e nas folhas de cada página. Alguns templates tinham estilos `style="…"` no HTML, que nenhum tema alcançava: as listas de filtro de tutoriais, por exemplo, ficavam com a fonte pequena do navegador. Mudar o visual exigia mexer em muitos lugares, sem saber se o conteúdo das páginas mudava junto.
- **Refatoração:** *Substituir Número Mágico por Constante Simbólica*: cada tema ganhou variáveis para superfícies, bordas, sombras, raios e o indicador (`--surface-2`, `--border-subtle`, `--shadow`, `--radius`, `--indicator`), e as regras passaram a usá-las. *Extrair Classe*: os estilos dentro do HTML viraram classes (`filter-group`, `filter-bar`, `hero`, `card-soon`, `back-link`), e os componentes repetidos (botões, campos, cartões, etiquetas, avisos e paginação) passaram a ter uma regra só. O trabalho foi feito em cinco fases: ferramentas, superfícies e tipografia, cabeçalho e rodapé, componentes e páginas. Na última fase entrou a fonte Atkinson Hyperlegible, feita para leitores com baixa visão.
- **Resultado:** um visual novo nos seis temas, com as cores ainda conferidas pelos testes de contraste. Os layouts de duas colunas são medidos em `rem` e voltam a uma coluna com A+, como no zoom.
- **Garantia:** o script `../../scripts/page_snapshot.py` renderiza 32 páginas e guarda o texto, os títulos, os nomes dos links, botões e campos, os ids e os atributos `data-*`, que são o que o usuário e o JavaScript usam. Comparado antes e depois de cada fase, não encontrou diferença (roteiro MT-07 do [plano de testes](plano-de-testes.md)). Os testes automáticos e o pa11y-ci passaram no CI, e o roteiro MT-03 (ampliação) foi repetido em cada fase.
- **Mudança de comportamento junto:** na fase 5, os títulos, o menu e o rodapé, que estavam em letras maiúsculas, passaram a ter só a inicial maiúscula, porque o texto em maiúsculas é mais difícil de ler para pessoas com baixa visão ou dislexia. O script confirmou que a única diferença no texto foi entre maiúsculas e minúsculas.
- **Pull requests:** #64 (fases 0 a 2), #66 (fase 3), #67 (fase 4), #68 (o contraste do título da página inicial no pa11y) e #69 (fase 5).

## R15. Remover a folha de estilos sem uso do jogo (*Código Morto*)

- **Problema:** `public/css/gameStyle.css` não era carregada por nenhuma página nem pelo protótipo; o Soletrando usa `braille.css`.
- **Refatoração:** *Remover Código Morto*.
- **Garantia:** nenhum template, script ou página do protótipo cita o arquivo, e os testes automáticos passaram.
- **Pull request:** #69.

## Próximas refatorações

Encontradas durante esta entrega, e planejadas para a evolução do projeto:

| Refatoração | Problema | Ganho |
|---|---|---|
| *Extrair Módulo*: um cliente HTTP comum | A NASA e a Wikipédia usam `urllib`, os dicionários usam `requests`, e cada módulo repete o tempo limite e a tradução dos erros. Só dois deles têm cache | Um só lugar para o tempo limite, o User-Agent, o cache e as mensagens de erro |
| *Renomear*: `create_user_prefences` | Erro de digitação no nome do sinal | Nome correto, fácil de encontrar |
