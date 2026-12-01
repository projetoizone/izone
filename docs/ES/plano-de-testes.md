# Plano de testes do iZone

Este plano define como as funcionalidades do iZone são testadas: o que é testado, em que níveis, com que ferramentas e quando uma funcionalidade é considerada pronta. Os resultados das execuções estão no [relatório de testes](relatorio-de-testes.md).

## Objetivo

Garantir que cada história de usuário atenda aos seus critérios de aceitação, que as integrações com as APIs de dados abertos funcionem e falhem de forma compreensível, e que nenhuma mudança quebre o que já funcionava. Como o público do iZone são pessoas com deficiência visual ou baixa visão, a acessibilidade é testada como requisito funcional, e não como um acabamento.

## Escopo

**Testado**

- As páginas da plataforma, as contas e as preferências de acessibilidade.
- As integrações com a Wikipédia, o acervo de imagens da NASA, a Free Dictionary API e o Dicionário Aberto.
- A estrutura das páginas para leitores de tela, a navegação por teclado, os temas de contraste, a ampliação do texto e a leitura em voz alta.
- A imagem Docker de produção.

**Fora do escopo**

- Testes de carga e de desempenho.
- As APIs externas em si. Os testes automáticos usam respostas falsas no lugar delas (ver [Dublês das APIs](#dublês-das-apis)).
- As histórias #22 (países, REST Countries) e #23 (obras de arte, Met Museum), que ainda não foram implementadas.

## Níveis de teste

| Nível | O que verifica | Como |
|---|---|---|
| Unitário | Funções e classes isoladas: os módulos de API (montagem da consulta, leitura da resposta, erros), a validação das preferências | Testes do Django, com a API trocada por respostas falsas |
| Integração | Uma rota inteira: URL, *view*, formulário, módulo de API, template, banco de dados e o HTML que chega ao navegador | Cliente de testes do Django e banco de testes |
| Conformidade estática | Regras de acessibilidade que dá para conferir no código: contraste de cada tema (lido de `style.css`), nomes acessíveis, níveis de títulos, links distintos, ações do JavaScript que existem em todas as páginas | Testes do Django que leem o HTML, o CSS e o JavaScript |
| Sistema | A imagem de produção sobe, aplica as migrações, serve as páginas e os arquivos estáticos e não roda como root | Job `image` do CI, com Docker e `curl` |
| Aceitação | Os critérios de aceitação de cada história, com as tecnologias assistivas e com as APIs reais | Roteiros manuais (abaixo) e a [matriz de rastreabilidade](#matriz-de-rastreabilidade) |
| Regressão | Que nada que funcionava deixou de funcionar | Todos os testes automáticos rodam no CI em cada pull request e em cada merge |

## Ambiente e ferramentas

- **Testes automáticos:** o executor de testes do Django (`unittest`), com o banco de testes em SQLite.
- **Cobertura:** coverage.py com cobertura de ramos (`branch = true`), medida sobre `../../apps` e `config/`. O resumo aparece em cada execução do CI, e o relatório completo fica disponível para download.
- **Integração contínua:** GitHub Actions (`../../.github/workflows/ci.yml`) com quatro jobs: `tests`, `image`, `publish` e pa11y-ci.
- **Testes manuais:** Google Chrome com as ferramentas de desenvolvedor (árvore de acessibilidade, emulação de larguras) e leitores de tela: NVDA no Windows ou Orca no Linux.
- **Comandos:**

```sh
uv run coverage run manage.py test   # roda os testes medindo a cobertura
uv run coverage report               # resumo no terminal
```

## Dublês das APIs

Os testes automáticos nunca chamam as APIs reais. Cada teste substitui a função que faz a chamada (`urlopen` nos módulos da NASA e da Wikipédia, `requests.get` nos dicionários) por uma resposta montada no próprio teste. Assim:

- os testes dão o mesmo resultado sempre, com ou sem internet;
- o CI não gasta os limites das APIs nem depende de elas estarem no ar;
- dá para simular os casos difíceis de reproduzir: tempo esgotado, erro 500, JSON inválido, resposta vazia, campos faltando, endereços `javascript:`.

Os testes também conferem a consulta enviada: os parâmetros, a codificação das palavras e o tempo limite.

A desvantagem é que uma mudança na API real não quebra nenhum teste automático. Isso já aconteceu três vezes durante o projeto (APOD, REST Countries e a pesquisa do Met). Por isso, o roteiro MT-05 consulta as APIs reais antes de cada entrega.

## Critérios de entrada e saída

**Uma história entra em teste** quando o pull request está aberto e o CI rodou nele.

**Uma história está pronta** quando:

1. todos os testes automáticos passam no CI;
2. a história tem testes automáticos para cada critério de aceitação que dá para automatizar;
3. os roteiros manuais da matriz foram executados e o resultado está registrado no pull request;
4. o pull request foi revisado e entrou na `main`.

**Uma falha bloqueia o merge** quando um teste automático falha ou um roteiro manual encontra um problema num critério de aceitação.

## Roteiros manuais

| Código | Roteiro | Passos | Resultado esperado |
|---|---|---|---|
| MT-01 | Teclado | Em cada página, percorrer tudo com Tab e Shift+Tab; usar o link para pular ao conteúdo; trocar o tema pelas setas; usar A+, A- e os controles de leitura só pelo teclado | A ordem segue a da página e Shift+Tab refaz o caminho; todo elemento em foco tem indicador visível; nada fica inalcançável; o foco nunca se perde nem é roubado |
| MT-02 | Leitor de tela | Com NVDA ou Orca, e pela árvore de acessibilidade do Chrome: listar regiões, títulos e links; ouvir imagens, botões e campos; provocar erros de formulário e de pesquisa | Regiões nomeadas; um `h1` e títulos sem pular níveis; botões e links com nomes que dizem o que fazem; imagens com descrição; erros e resultados anunciados |
| MT-03 | Ampliação | Cada página a 1280, 640 e 320 px de largura (zoom de 100%, 200% e 400%), com o texto em 100%, 150% e 200% | Sem rolagem horizontal, sem texto cortado ou saindo da caixa, sem elementos sobrepostos |
| MT-04 | Leitura em voz alta | Ler uma página inteira e um trecho selecionado; pausar, retomar e parar; mudar a velocidade; ler um texto com trechos em inglês | A leitura segue os controles; a frase destacada é a que está sendo lida; a velocidade muda; os trechos em inglês são lidos com pronúncia em inglês |
| MT-05 | APIs reais | Wikipédia: "fotossíntese", "fotosintese" (sugestão), "EUA" (redirecionamento), "Mercúrio" (desambiguação). NASA: "nebula", e uma imagem. Dicionário: "hello" e "qwertyuiop". Soletrando: três rodadas | Resultados reais; sugestão e redirecionamento corretos; mensagens claras quando a palavra não existe; nenhum erro no console |
| MT-06 | Container | `docker build` e `docker run` com as variáveis do `../../.env.example`; abrir as páginas e um arquivo estático | As páginas abrem com CSS e JavaScript; o container para em menos de um segundo. Automatizado no job `image` do CI |
| MT-07 | Mudança só visual | Antes e depois de uma mudança de CSS ou de layout, rodar `scripts/page_snapshot.py snapshot` com o mesmo arquivo de respostas das APIs (`--cassette`) e depois `compare` | Nenhuma diferença no texto, nos títulos, nos nomes dos links, botões e campos, nos ids e nos atributos `data-*` das 32 páginas. As folhas de estilo podem mudar |

## Matriz de rastreabilidade

As classes de teste estão em `../../apps/learning/tests`, `apps/accounts/tests.py` e `apps/spelling/tests.py`.

| História | Critérios de aceitação | Testes automáticos | Roteiros manuais |
|---|---|---|---|
| #6 Identificar componentes e funções | Leitores de tela identificam cada seção e elemento | `ScreenReaderStructureTests`, `DecorativeSymbolsTests`, `MainMenuTests`, `SkipLinkTests` | MT-02 |
| #7 Ordem lógica de foco | Tab avança em ordem lógica; Shift+Tab volta | Não há (comportamento do navegador e do JavaScript) | MT-01 |
| #8 Navegar entre as seções | Pular ao conteúdo principal; atalhos sem conflito; documentação | `SkipLinkTests`, `AcessibilidadeViewTests` | MT-01, MT-02 |
| #9 Foco visível | Indicador perceptível, com contraste, em todo elemento | `ThemeSelectorTests` (contraste do contorno de foco, 3:1, em todos os temas) | MT-01 |
| #10 Descrição de imagens | Imagens descritas; ícones com nome; decorativos ocultos | `DecorativeSymbolsTests`, `SpaceImageSearchTests`, `SpaceImageDetailTests`, `WikipediaArticleTests`, `GameViewTests` | MT-02 |
| #11 Controle e velocidade do áudio | Pausar e continuar; velocidade; pelo teclado | `ReadAloudSpeedTests` | MT-01, MT-04 |
| #12 Ouvir os conteúdos | Iniciar, pausar, retomar; pelo teclado; compatível com tecnologia assistiva | `ReadAloudLanguageTests` | MT-04 |
| #13 Ler um trecho | Trechos selecionados são lidos | Não há (JavaScript) | MT-04 |
| #14 Destaque do trecho lido | Destaque correto e claro | `ReadAloudHighlightTests` (contraste e nomes dos destaques) | MT-04 |
| #15 Temas de contraste | Seletor pelo teclado; temas para necessidades diferentes; distinção dos elementos | `ThemeSelectorTests` | MT-01 |
| #16 Tamanho da fonte | Controle pelo teclado; sem sobreposição | `ZoomTests`, `SavedPreferencesTests` | MT-03 |
| #17 Zoom sem perda | Sem sobreposição; o conteúdo se reorganiza | `ZoomTests` | MT-03 |
| #18 Preferências persistentes | Mantidas entre páginas; salvas na conta ao sair | `SavedPreferencesTests`, `UpdatePreferencesViewTests`, `UserPreferencesContextProcessorTests`, `UserPreferencesSignalTests` | MT-01 |
| #19 Criar conta | Cadastrar usuários; guardar as preferências | `SignUpViewTests`, `LogInOutViewTests`, `MeuPerfilViewTests` | Não há |
| #20 Dicionário de inglês | Consultar só pelo teclado; consultar a API; texto e áudio acessíveis | `DictionaryApiTests`, `PublicPagesTests`, `ScreenReaderStructureTests` | MT-01, MT-05 |
| #21 Imagens astronômicas | Consultar só pelo teclado; consultar a API; imagens acessíveis | `SpaceImageSearchTests`, `SpaceImageDetailTests`, `ReadAloudLanguageTests` | MT-03, MT-05 |
| #24 Wikipédia | Consultar só pelo teclado; consultar a API; texto e imagens acessíveis | `WikipediaSearchTests`, `WikipediaArticleTests` | MT-03, MT-04, MT-05 |
| Soletrando (#31, #32, disciplina de TAPOO) | Palavras do Dicionário Aberto; escrita em Braille | `GameViewTests`, `ChallengeApiTests`, `BrailleCellTests` | MT-01, MT-05 |

Observações:

- **#19:** o critério pede as operações de criar, ler, atualizar e excluir contas e a gravação do progresso nos conteúdos. O iZone cria a conta, faz login e grava as preferências. Editar e excluir a conta só são possíveis pelo admin do Django, e o progresso nos conteúdos ainda não é gravado.
- **#21:** os critérios citam a APOD, que deixou de funcionar em outubro de 2026. A história foi atendida com o acervo de imagens da NASA (ver a [arquitetura](arquitetura.md#decisões-de-arquitetura)).

## Riscos e limitações

| Risco | Efeito | Como é tratado |
|---|---|---|
| O JavaScript não tem testes automáticos | Uma mudança em `accessibility.js`, `dictionary.js` ou `game.js` pode quebrar sem o CI perceber | Roteiros MT-01 e MT-04 a cada mudança no JavaScript; testes que conferem o JavaScript contra o HTML e o CSS. Testes de JavaScript estão planejados |
| As APIs mudam sem aviso | A integração quebra em produção com todos os testes passando | Roteiro MT-05 antes de cada entrega; mensagens de erro claras na página |
| As vozes da leitura em voz alta variam por navegador e sistema | O destaque de palavras não aparece com algumas vozes | O destaque da frase funciona com todas as vozes; o roteiro MT-04 registra a voz usada |
| Poucos testes com usuários reais de leitores de tela | Problemas que só um usuário experiente notaria | Roteiro MT-02 com NVDA ou Orca; sessões com usuários estão no plano de evolução |
