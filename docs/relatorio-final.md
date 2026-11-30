# Relatório final do iZone

Este relatório encerra o projeto: o que foi proposto nas Entregas 1 e 2, o que foi entregue, a análise dos resultados, os desafios superados e as melhorias futuras. Ele descreve a `main` em 30/11/2026. Os detalhes técnicos estão nos documentos da Entrega 3: [arquitetura](arquitetura.md), [plano de testes](plano-de-testes.md), [relatório de testes](relatorio-de-testes.md) e [refatorações](refatoracoes.md).

## Resumo

O iZone é uma plataforma web de estudos para pessoas com deficiência visual ou baixa visão. Ela busca conteúdos em APIs de dados abertos e os apresenta com a acessibilidade como parte central do projeto: estrutura para leitores de tela, uso completo pelo teclado, temas de contraste, texto ampliado sem quebrar a página e leitura em voz alta.

| Resultado | Valor |
|---|---|
| APIs de dados abertos integradas | 4: Wikipédia em português, NASA Image and Video Library, Free Dictionary API e Dicionário Aberto |
| Histórias de usuário | 17 das 19 implementadas, uma delas (#19) em parte |
| Testes automáticos | 148, todos passando |
| Cobertura de código | 98% das linhas e ramos |
| Execuções do CI (15/11 a 30/11) | 45, das quais 43 passaram e 2 falharam, ambas corrigidas antes do merge |
| Pull requests incorporados | 29 |
| Defeitos encontrados pelos testes, pelos roteiros manuais e pelo CI | 10, todos corrigidos (ver o [relatório de testes](relatorio-de-testes.md#defeitos-encontrados)) |
| Implantação | Imagem Docker testada e publicada a cada merge na `main` |

## Do problema à solução

**O problema.** A Lei Brasileira de Inclusão (Lei nº 13.146/2015) torna a acessibilidade obrigatória em sites, mas a maior parte das plataformas brasileiras ainda não a implementa de forma eficiente. No estudo online, isso obriga pessoas com deficiência visual a combinar leitores de tela e aplicativos para consumir materiais que não foram pensados para elas: leitura assistida mal suportada, contraste inadequado e páginas que se quebram quando ampliadas.

**O objetivo** (Entrega 1): uma plataforma educacional acessível, que consuma APIs públicas e permita estudar com autonomia, seguindo a WCAG 2.2 no nível AA.

**A solução** atende aos dois perfis de público definidos na Entrega 1:

| Perfil | Necessidade | O que o iZone oferece |
|---|---|---|
| Pessoas cegas, que dependem de leitura assistida | Navegar e entender a página sem vê-la | Um `h1` e títulos sem pular níveis em cada página, regiões nomeadas, link para pular ao conteúdo, uso completo pelo teclado, imagens descritas, avisos de resultados e erros ao leitor de tela, leitura em voz alta integrada, trechos em inglês lidos com pronúncia em inglês |
| Pessoas com baixa visão, que dependem de contraste e ampliação | Ler sem esforço e ampliar sem perder o conteúdo | Seis temas de cores com contraste conferido por testes, texto de 100% a 200%, zoom do navegador até 400% sem rolagem horizontal, foco sempre visível, destaque da frase sendo lida |

Os conteúdos vêm de quatro APIs, cada uma numa página da plataforma:

| API | Página | O que o usuário faz |
|---|---|---|
| Wikipédia em português | Cursos → Wikipédia | Pesquisa qualquer assunto e lê o artigo em texto, com seções navegáveis por títulos, a imagem principal descrita e a leitura em voz alta |
| NASA Image and Video Library | Cursos → Astronomia | Pesquisa imagens por assunto e período e lê a descrição e os créditos de cada uma |
| Free Dictionary API | Cursos → Dicionário de Inglês | Consulta palavras em inglês: definições, exemplos, sinônimos e a pronúncia em áudio |
| Dicionário Aberto | Soletrando | Ouve uma palavra em português, escreve a sua grafia, vê cada letra em Braille e aprende a definição |

As preferências de acessibilidade (tema, tamanho do texto, velocidade da leitura) ficam salvas na conta de quem tem login e no navegador de quem não tem.

## Análise dos resultados

### O planejado e o entregue

| Planejado na Entrega 1 ou 2 | Entregue | Situação |
|---|---|---|
| Pesquisa de conteúdos educacionais | Pesquisas na Wikipédia, no acervo da NASA e no dicionário | Atendido. A pesquisa geral do cabeçalho ainda leva a uma página inexistente (defeito conhecido) |
| Escolha da área de conhecimento | Página Cursos, com um curso por API | Atendido |
| Conteúdos de cinco APIs: NASA APOD, Free Dictionary, Wikipédia, REST Countries e Met Museum | NASA (acervo de imagens no lugar da APOD), Free Dictionary e Wikipédia, mais o Dicionário Aberto | Parcial: três das cinco, mais uma nova. Geografia (#22) e arte (#23) ficaram para a evolução |
| Navegação completa pelo teclado | Roteiro MT-01 em todas as páginas | Atendido |
| Compatibilidade com leitores de tela | Estrutura conferida por testes automáticos e pela árvore de acessibilidade do Chrome | Atendido na estrutura. O teste com NVDA ou Orca não foi registrado |
| Ampliação sem quebra do layout | Texto até 200% e zoom até 400% (320 px de largura), roteiro MT-03 | Atendido |
| Contraste adequado | Seis temas, com o contraste de cada cor conferido por testes | Atendido |
| Alternativas textuais para conteúdos visuais | Descrições da NASA, texto alternativo da imagem principal da Wikipédia, nome da célula Braille | Atendido |
| Mensagens de erro e resultados acessíveis | Região `aria-live`, erros ligados a cada campo do formulário | Atendido |
| Conta de usuário (#19) | Cadastro, login e preferências salvas | Parcial: editar e excluir a conta só pelo admin, e o progresso nos conteúdos não é gravado |
| Testes automatizados do Django | 148 testes, 98% de cobertura, CI em cada pull request | Atendido, e ampliado com o teste da imagem Docker |
| Hospedagem gratuita, a definir | Imagem Docker publicada a cada merge, pronta para qualquer serviço de containers | Parcial: a hospedagem ainda não foi escolhida |

### Acessibilidade: critérios da WCAG 2.2 atendidos

O objetivo era o nível AA da WCAG 2.2. A tabela mostra os critérios que o iZone atende e como cada um foi verificado. Os testes automáticos conferem o que dá para conferir no código. O resto foi verificado pelos roteiros manuais do [plano de testes](plano-de-testes.md#roteiros-manuais).

| Critério WCAG 2.2 | Como o iZone atende | Verificação |
|---|---|---|
| 1.1.1 Conteúdo não textual (A) | Imagens com descrição, ícones com nome, símbolos decorativos escondidos do leitor de tela | Testes automáticos e MT-02 |
| 1.3.1 Informações e relações (A) | HTML semântico, títulos sem pular níveis, regiões nomeadas, campos com rótulo | Testes automáticos e MT-02 |
| 1.4.3 Contraste mínimo (AA) | Texto com contraste de pelo menos 4,5:1 nos seis temas | Testes automáticos, que leem as cores do CSS |
| 1.4.4 Redimensionar texto (AA) | A+ e A- de 100% a 200% | Testes automáticos e MT-03 |
| 1.4.10 Refluxo (AA) | Sem rolagem horizontal a 320 px, com o texto até 200% | MT-03 |
| 1.4.11 Contraste não textual (AA) | Contorno de foco com contraste de pelo menos 3:1 em todos os temas | Testes automáticos |
| 2.1.1 Teclado (A) | Tudo funciona pelo teclado, inclusive a barra de acessibilidade e o jogo | MT-01 |
| 2.4.1 Ignorar blocos (A) | Link "Pular para o conteúdo principal" em todas as páginas | Testes automáticos e MT-01 |
| 2.4.3 Ordem do foco (A) | Ordem do Tab igual à da página; o foco nunca se perde nem é roubado | MT-01 |
| 2.4.6 Cabeçalhos e rótulos (AA) e 2.4.4 Finalidade do link (A) | Um `h1` por página e links repetidos com contexto para o leitor de tela | Testes automáticos e MT-02 |
| 2.4.7 Foco visível (AA) | Indicador de foco em todo elemento, em todos os temas | Testes automáticos e MT-01 |
| 3.1.1 e 3.1.2 Idioma da página e das partes (A e AA) | Páginas em `pt-BR`; conteúdos em inglês marcados com `lang="en"`, também na leitura em voz alta | Testes automáticos e MT-04 |
| 3.3.1 e 3.3.3 Identificação de erros e sugestão (A e AA) | Erros de formulário e de pesquisa em texto, ligados ao campo, com o que fazer em seguida | Testes automáticos e MT-02 |
| 4.1.3 Mensagens de status (AA) | Resultados, erros e o resultado do jogo anunciados ao leitor de tela | Testes automáticos e MT-02 |

Os recursos que vão além da WCAG respondem ao que o levantamento com usuários apontou na Entrega 1: a leitura em voz alta integrada, com velocidade ajustável e destaque da frase, e os temas Amarelo no preto e Sépia para baixa visão.

### Qualidade do código e do processo

- **Testes.** Os 148 testes cobrem 98% do código Python. Cada integração com API tem testes para os casos de erro: tempo esgotado, API fora do ar, resposta inválida, palavra ou página inexistente. Os testes nunca chamam as APIs reais (ver [Dublês das APIs](plano-de-testes.md#dublês-das-apis)).
- **Integração contínua.** Desde a criação do CI (PR #38, 15/11), todos os pull requests incorporados passaram nos testes do CI antes do merge. As duas falhas do CI (uma dependência faltando e uma variável de ambiente faltando) foram corrigidas antes do merge.
- **Defeitos.** Os testes, os roteiros manuais e o CI encontraram 10 defeitos, todos corrigidos. Três deles estavam na `main` desde antes do CI e foram encontrados quando os primeiros testes de contas e preferências foram escritos.
- **Refatoração.** Onze refatorações, cada uma com a forma de garantir que o comportamento não mudou: os testes automáticos antes e depois, desde que o CI existe, e os roteiros manuais no JavaScript (ver o [relatório de refatorações](refatoracoes.md)). A última, em 30/11, dividiu o jogo Soletrando em 14 classes.

### Os critérios de avaliação da disciplina

| Critério | Onde está a evidência |
|---|---|
| 1. Definição do problema e escolha da API | Entrega 1 e a seção [Do problema à solução](#do-problema-à-solução) |
| 2. Especificação dos requisitos | As histórias de usuário com critérios de aceitação (issues #6 a #24) e a [matriz de rastreabilidade](plano-de-testes.md#matriz-de-rastreabilidade) |
| 3. Coerência e usabilidade do protótipo | O protótipo estático da Entrega 2 no GitHub Pages, e a aplicação, que manteve o seu layout e os seus recursos |
| 4. Qualidade da implementação | [Arquitetura](arquitetura.md), 98% de cobertura, CI e a imagem Docker |
| 5. Documentação e relatórios parciais | Entregas 1, 2 e 3, e este relatório |
| 6. Participação de todos os membros | O histórico de pull requests e de commits no GitHub |
| 7. Criatividade e impacto social | Uma plataforma de estudos feita para pessoas com deficiência visual, e o Soletrando, que ensina Braille |
| 8. Artigo científico | Entrega 4 |

## Desafios superados

**As APIs mudaram durante o projeto.** Três das cinco APIs escolhidas na Entrega 1 mudaram depois da escolha. A APOD da NASA passou a devolver o logo da NASA para qualquer data; o iZone passou a usar o acervo de imagens da NASA, que tem descrições mais longas e permite pesquisar. O REST Countries desligou as versões antigas, e a nova exige uma chave. O Met Museum desativou a sua pesquisa antiga. Com isso, a equipe adotou duas práticas: cada página explica o erro quando a API falha, e o roteiro MT-05 consulta as APIs reais antes de cada entrega.

**Conteúdo em inglês para um público brasileiro.** O acervo da NASA e a Free Dictionary API só têm conteúdo em inglês. Esses trechos são marcados com `lang="en"`, para que o leitor de tela e a leitura em voz alta troquem de voz e de pronúncia no meio da página.

**Destacar o trecho lido em voz alta.** O destaque palavra por palavra depende de eventos que nem toda voz envia: a única voz em português testada não envia nenhum. O destaque da frase funciona com qualquer voz, e o da palavra aparece quando a voz o permite. O algoritmo que monta o texto lido foi reescrito para que cada frase destacada seja exatamente a que está sendo falada.

**Ampliar sem quebrar.** Com o texto a 200% ou a 320 px de largura, várias páginas tinham rolagem horizontal, títulos saindo dos cartões e um cabeçalho transbordando. O layout passou a usar grades e uma barra lateral que se reorganizam sozinhas, sem pontos de quebra fixos.

**O foco do teclado no jogo.** No Soletrando, o foco se perdia depois de um acerto e era roubado quando uma palavra nova carregava. Uma única regra resolveu os três casos: o foco só muda quando o usuário pediu a ação e o foco se perdeu.

**Integrar o trabalho de cinco pessoas.** Antes do CI, três defeitos de contas e preferências chegaram à `main` sem ninguém perceber. Depois do CI, um pull request sem testes ainda fez a cobertura cair de 98% para 91%, e os testes vieram depois. A lição foi tratar os testes como parte da história, e não como um passo posterior: o [plano de testes](plano-de-testes.md#critérios-de-entrada-e-saída) só considera uma história pronta quando os seus critérios de aceitação têm testes.

**Preparar a implantação.** A configuração saiu do código para variáveis de ambiente, e a imagem Docker passou a ser testada e publicada pelo CI. O teste do container encontrou um problema que só aparecia em produção: o gunicorn não conseguia criar o seu socket de controle com um usuário sem privilégios.

## Lições aprendidas

- **Acessibilidade no layout comum.** Como a estrutura para leitores de tela, a barra de acessibilidade e os temas estão no layout comum, cada página nova já nasceu acessível. As correções foram feitas uma vez e valeram para todas as páginas.
- **Testes automáticos de acessibilidade pegam regressões, mas não bastam.** Os testes conferem o contraste, os títulos e os nomes acessíveis a cada mudança. A ordem do foco, a leitura em voz alta e a ampliação só foram verificadas com os roteiros manuais, e a experiência de um usuário real de leitor de tela ainda precisa ser testada.
- **Depender de APIs externas exige um plano B.** As APIs mudam sem aviso. Isolar cada API num módulo próprio permitiu trocar a APOD pelo acervo da NASA sem mexer no resto da aplicação.
- **CI desde o começo.** O CI chegou na metade do projeto. Os defeitos encontrados quando ele chegou mostram o que ele teria evitado antes.

## Melhorias futuras

| Melhoria | Motivo |
|---|---|
| Hospedar a aplicação num serviço de containers, com um banco gerenciado | A imagem já é publicada a cada merge; falta escolher o serviço e criar as contas |
| Corrigir a pesquisa geral do cabeçalho | Hoje ela leva a uma página inexistente. A correção está em desenvolvimento |
| Implementar as histórias #22 (países) e #23 (obras de arte) | Completam as áreas de conhecimento da Entrega 1. O REST Countries v5 precisa de uma chave, e o Met Museum, da nova pesquisa `/v1.1/search` |
| Completar a história #19 | Editar e excluir a conta pela própria plataforma e guardar o progresso nos conteúdos |
| Testar com usuários de leitores de tela | Sessões com pessoas cegas e com baixa visão, com NVDA, Orca, VoiceOver e TalkBack |
| Testes automáticos do JavaScript e auditoria automática de acessibilidade no CI | O JavaScript da barra de acessibilidade e do jogo só é verificado pelos roteiros manuais. Uma auditoria automática (pa11y-ci) está em desenvolvimento |
| Traduzir as descrições da NASA para o português | As descrições são o conteúdo principal da página de astronomia, e muitos usuários não leem inglês |
| Cache compartilhado entre os processos do servidor | O cache atual fica na memória de cada processo |
| As [refatorações planejadas](refatoracoes.md#próximas-refatorações) | Um módulo para o dicionário, um cliente HTTP comum e a divisão do arquivo de testes |

## Organização do trabalho

O planejamento seguiu o Scrum, com o backlog montado pela técnica Product Backlog Building e organizado no Trello, como descrito na Entrega 1. As histórias de usuário viraram issues no GitHub, com critérios de aceitação. Cada mudança entrou por um pull request, com os testes rodando no CI antes do merge. O histórico completo está no repositório: <https://github.com/projetoizone/izone>.
