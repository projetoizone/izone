# Relatório de testes do iZone

Este relatório registra os testes executados até 30/11/2026, seguindo o [plano de testes](plano-de-testes.md).

## Resumo

| Item | Resultado |
|---|---|
| Testes automáticos | 155, em 30 classes de teste |
| Resultado | 155 passaram, nenhuma falha |
| Tempo de execução | cerca de 21.2 segundos |
| Cobertura de código (linhas e ramos) | 97% |
| Execuções do CI de 15/11 a 30/11 | 45, das quais 43 passaram e 2 falharam (ambas corrigidas antes do merge) |
| Teste do container de produção | Passou em todo pull request desde a sua criação (#56) |
| Roteiros manuais executados | MT-01 a MT-06, registrados nos pull requests listados abaixo |

## Testes automáticos

### Por app

| App | Testes | O que cobrem |
|---|---|---|
| `../../apps/learning` | 112 | Páginas, estrutura para leitores de tela, temas, ampliação, leitura em voz alta, NASA, Wikipédia e dicionário de inglês |
| `../../apps/accounts` | 30 | Cadastro, login, logout, perfil e preferências salvas na conta |
| `../../apps/spelling` | 13 | Página do Soletrando, palavras do Dicionário Aberto e a célula Braille |

### Por classe

| Classe | Testes | Nível | O que verifica |
|---|---|---|---|
| `WikipediaArticleTests` | 24 | Integração | Artigo em seções sem pular níveis, imagem com descrição e créditos, redirecionamentos, desambiguação, artigo inexistente, API fora do ar |
| `WikipediaSearchTests` | 17 | Integração | Pesquisa, paginação, sugestão de grafia, foco nos resultados, erros do formulário e da API |
| `SpaceImageSearchTests` | 15 | Integração | Pesquisa por assunto e período, atalhos de assuntos, paginação, endereços perigosos descartados, erros da API |
| `UpdatePreferencesViewTests` | 11 | Integração | Gravação de cada preferência, valores inválidos recusados, pedido sem login ignorado |
| `DictionaryApiTests` | 9 | Integração | JSON devolvido, palavra codificada e tempo limite na consulta, erros 400, 404, 502 e 504, só GET |
| `SpaceImageDetailTests` | 9 | Integração | Imagem com descrição, idioma da descrição, créditos, imagem inexistente |
| `ChallengeApiTests` | 7 | Integração | Palavra do Soletrando com definição, palavras que o Braille não mostra, API fora do ar |
| `SignUpViewTests` | 6 | Integração | Cadastro, preferências escolhidas antes do cadastro, todos os erros de senha ligados ao campo |
| `ThemeSelectorTests` | 6 | Conformidade | Seis temas, contraste WCAG de cada cor em cada tema, links sublinhados |
| `GameViewTests` | 5 | Integração | Página do jogo no layout comum, nome da célula Braille para o leitor de tela |
| `LogInOutViewTests` | 5 | Integração | Login, senha errada, campos vazios, logout |
| `ScreenReaderStructureTests` | 4 | Conformidade | Um `h1` por página, títulos sem pular níveis, nomes acessíveis, links distintos |
| Outras 18 classes | 37 | Integração e conformidade | Link para pular ao conteúdo, menu, página de acessibilidade, símbolos decorativos, velocidade, destaque e idioma da leitura em voz alta, ampliação, protótipo estático, perfil, preferências |

### Cobertura por módulo

Medida com coverage.py, incluindo os ramos de cada `if`. Os módulos que não aparecem estão com 100%.

| Módulo | Linhas | Não executadas | Ramos | Ramos parciais | Cobertura |
|---|---:|---:|---:|---:|---:|
| `../../apps/learning/dictionary.py`|62 |4 |14 |2 |92% |
| `../../apps/learning/nasa_images.py` | 143 | 9 | 26 | 3 | 93% |
| `../../apps/learning/wikipedia.py` | 193 | 4 | 38 | 2 | 97% |
| `../../apps/spelling/dicionario_aberto.py` | 44 | 0 | 12 | 1 | 98% |
| `../../apps/learning/views.py` | 178 |2 | 26 | 3 | 98% |
| **Total** | **767** | **13** | **130** | **7** | **98%** |

As linhas não executadas são verificações defensivas contra respostas malformadas das APIs, como um número de resultados que não é um número.

### Evolução

Medida de novo em cada merge, com o código daquele momento:

| Merge | Testes | Cobertura |
|---|---:|---:|
| CI criado (#38, 15/11) | 28 | 100% |
| Preferências em todas as páginas (#40, 15/11) | 38 | 100% |
| Estrutura para leitores de tela (#44, 15/11) | 46 | 100% |
| Ampliação e reflow (#46, 15/11) | 50 | 100% |
| Imagens astronômicas (#51, 18/11) | 87 | 98% |
| Dicionário de inglês, sem testes (#36, 22/11) | 87 | 91% |
| Wikipédia (#52, 25/11) | 128 | 94% |
| Soletrando com o Dicionário Aberto (#53, 28/11) | 139 | 94% |
| Testes do dicionário de inglês (esta entrega) | 148 | 98% |
| Adição de dictionary.py, refatoração dos testes e adição do pa11y-ci |155 |97% |

A queda para 91% veio da página do dicionário de inglês, que entrou sem testes. Os testes desta entrega cobrem essa página, e a cobertura voltou a 98%.

## Testes manuais

| Data | Roteiro | Escopo | Resultado | Registro |
|---|---|---|---|---|
| 15/11 | MT-01 Teclado | 9 páginas, com e sem login | Ordem do Tab correta em todas. No Soletrando, 3 problemas de foco: o foco caía no corpo da página após um acerto, não ia para "Tentar novamente" após uma falha, e a primeira palavra roubava o foco. Corrigidos | PR #43 |
| 15/11 | MT-02 Leitor de tela (árvore de acessibilidade do Chrome) | 9 páginas | 8 páginas sem `h1`; A+, A- e C anunciados sem o texto visível; links repetidos com o mesmo nome; barra lateral sem nome. Corrigidos | PR #44 |
| 15/11 | MT-03 Ampliação | Todas as páginas, 3 larguras × 3 tamanhos de texto | Rolagem horizontal de 183 e 169 px em cursos e comunidade a 320 px; títulos saindo dos cartões com o texto a 150–200%; cabeçalho transbordando; campo de pesquisa com 260 px de altura. Corrigidos. Na repetição, nenhum problema | PR #46 |
| 15/11 | MT-04 Leitura em voz alta | Todas as páginas, com um motor de fala simulado | Cada frase e palavra destacada corresponde ao texto falado | PR #47 |
| 15/11 | MT-01 nas páginas do protótipo estático | Páginas do GitHub Pages | Os botões C e ◐ pararam de funcionar depois do novo seletor de temas. Corrigido, e um teste automático passou a cobrir o caso | PR #49 |
| 18/11 | MT-05 API da NASA | Pesquisas e imagens reais | A APOD devolvia o logo da NASA para qualquer data. A história passou a usar o acervo de imagens da NASA | PR #51 |
| 25/11 | MT-05 Wikipédia, MT-03 e MT-04 | 6 páginas da Wikipédia com a API real | Pesquisa, sugestão, redirecionamentos e desambiguação corretos; sem rolagem horizontal até 320 px e 200%; leitura em português | PR #52 |
| 28/11 | MT-06 Container | Imagem de produção | Páginas, login, CSS e JavaScript comprimidos, usuário sem privilégios; o gunicorn 27 não conseguia criar o seu socket de controle. Corrigido | PR #56 |
| 30/11 | MT-05 APIs reais e o foco do MT-01 no Soletrando | As quatro APIs pela aplicação; o Soletrando depois da divisão em classes (#55) | Wikipédia: pesquisa, artigo com 12 seções e a imagem descrita, redirecionamento de "EUA" e a desambiguação de "Mercúrio". NASA: pesquisa "nebula" e a página de uma imagem, com a descrição em inglês marcada. Dicionário: "hello" e "qwertyuiop", com uma mensagem clara. Soletrando: erro, acerto, pontuação, definição e o foco indo para "Próxima palavra" e voltando ao campo. Nenhum erro no console | [Relatório final](relatorio-final.md) |

| 30/11 | MT-07, MT-03 e MT-01 na reorganização do visual (fases 0 a 5) | 32 páginas no script; 14 a 17 páginas no Chrome, a 320, 640, 1024 e 1280 px, com o texto em 100% e 200% | Nenhuma diferença de conteúdo em nenhuma fase (na fase 5, só a troca das maiúsculas). Encontrados e corrigidos: um cartão escondido que aparecia; a lista de temas e a tabela de teclas saindo da tela a 320 px; o cabeçalho mudando de altura quando a leitura em voz alta começa; o pa11y acusando o contraste do título da página inicial, que estava sobre um gradiente | PRs #64, #66, #67, #68 e #69 |

O roteiro MT-02 com um leitor de tela de verdade (NVDA ou Orca) não está registrado nos pull requests. Os registros acima usaram a árvore de acessibilidade do Chrome.

## Defeitos encontrados

| Defeito | Como foi encontrado | Correção |
|---|---|---|
| A página do Soletrando ignorava as preferências salvas, e o cadastro apagava as preferências escolhidas antes dele | Testes automáticos novos, que falharam na `main` | PR #40 |
| Ao salvar um usuário, um sinal regravava uma cópia antiga das preferências por cima das novas | Um teste do PR #40 | PR #41 |
| Os erros dos formulários de cadastro e login nunca apareciam (erro de digitação `field.erros`) | Testes automáticos novos | PR #41 |
| Foco perdido ou roubado no Soletrando | MT-01 | PR #43 |
| Estrutura de títulos e nomes acessíveis | MT-02 | PR #44 |
| Conteúdo cortado ou sobreposto com zoom e texto ampliado | MT-03 | PR #46 |
| Botões C e ◐ sem efeito nas páginas do protótipo estático | MT-01 | PR #49 |
| Dependência `requests` faltando no projeto | CI (falha em 22/11) | Commit `ede8f6c`, antes do merge do #36 |
| `DJANGO_SECRET_KEY` faltando no CI depois da configuração por ambiente | CI (falha em 28/11) | Commit `873d733`, antes do merge do #54 |
| O container não conseguia criar o socket de controle do gunicorn | MT-06 | PR #56 |
| Erros de acessibilidade H32.2 e H42.2 | CI (pa11y-ci) | PR #59 |


Os testes do dicionário de inglês, escritos nesta entrega, não encontraram defeitos: a página já se comportava como esperado em todos os casos.

### Defeitos conhecidos, ainda abertos

- O JavaScript não tem testes automáticos (apenas o jogo tem testes, não a parte de accessibilidade). Ver os riscos no [plano de testes](plano-de-testes.md#riscos-e-limitações).

## Como reproduzir

```sh
uv run coverage run manage.py test
uv run coverage report
node --test --experimental-test-coverage apps/spelling/tests_js/*.test.mjs # roda testes js 
```

O CI roda os mesmos comandos em cada pull request. O resumo da cobertura aparece na página de cada execução, e o relatório completo fica disponível para download como `coverage-html`.
