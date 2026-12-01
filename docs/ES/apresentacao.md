# Apresentação final do iZone

Roteiro da apresentação da Entrega 5: a ordem dos assuntos, a demonstração ao vivo passo a passo, a preparação e o que fazer se algo falhar. Os tempos supõem 15 minutos; ajuste ao tempo que a turma tiver.

## Estrutura

| Parte | Tempo | O que mostrar |
|---|---|---|
| 1. O problema | 1,5 min | A Lei Brasileira de Inclusão obriga a acessibilidade, mas a maioria dos sites brasileiros não a oferece. Quem tem deficiência visual estuda combinando leitores de tela e aplicativos com materiais que não foram feitos para essa pessoa |
| 2. A solução e o público | 1 min | O iZone: uma plataforma de estudos com a acessibilidade no centro. Os dois perfis: pessoas cegas, que dependem de leitura assistida, e pessoas com baixa visão, que dependem de contraste e ampliação |
| 3. As APIs de dados abertos | 1 min | Wikipédia em português, acervo de imagens da NASA, Free Dictionary API e Dicionário Aberto. A troca da APOD, que deixou de funcionar |
| 4. Arquitetura | 1,5 min | Django no padrão MVC, páginas geradas no servidor, um módulo por API, cache de 1 hora, acessibilidade no layout comum. A figura de componentes da [arquitetura](arquitetura.md#componentes) |
| 5. Demonstração ao vivo | 6 min | O [roteiro abaixo](#demonstração-ao-vivo) |
| 6. Qualidade | 1,5 min | 155 testes, 97% de cobertura, CI em cada pull request, imagem Docker publicada a cada merge, critérios da WCAG 2.2 verificados |
| 7. Resultados e próximos passos | 2 min | O planejado e o entregue, os desafios superados e as melhorias futuras, do [relatório final](relatorio-final.md) |
| Perguntas | 0,5 min | As [perguntas prováveis](#perguntas-prováveis) |

## Demonstração ao vivo

Cada passo mostra uma API e um recurso de acessibilidade. Use só o teclado sempre que puder: isso já demonstra a navegação por teclado.

| Passo | Ação | O que dizer |
|---|---|---|
| 1. Teclado | Abra `/learning/`. Pressione Tab: aparece "Pular para o conteúdo principal". Pressione Enter | Tudo no iZone funciona pelo teclado, com o foco sempre visível. O primeiro Tab leva direto ao conteúdo |
| 2. Baixa visão | Na barra de acessibilidade, escolha o tema "Amarelo no preto" pelas setas. Pressione A+ cinco vezes (150%) | Seis temas, com o contraste de cada cor conferido por testes. O texto vai até 200% sem quebrar a página. Com login, as preferências ficam na conta |
| 3. Wikipédia | Cursos → Wikipédia. Pesquise "buraco negro" e abra o artigo "Buraco negro" | A API da Wikipédia em português, consultada pelo servidor. O artigo vira texto com seções: o leitor de tela pula de título em título. A imagem vem com a descrição do Wikimedia Commons |
| 4. Leitura em voz alta | No artigo, selecione "Ouvir página". Mude a velocidade para 1,5x. Selecione "Pausar leitura" | A frase sendo lida fica destacada. A velocidade vai de 0,5x a 2x |
| 5. NASA | Cursos → Astronomia. Pesquise "nebula", abra a primeira imagem e selecione "Ouvir página" | O acervo de imagens da NASA, no lugar da APOD. Cada imagem tem a descrição da NASA, em inglês, marcada com o idioma: a leitura troca para a pronúncia em inglês |
| 6. Dicionário | Cursos → Dicionário de Inglês. Pesquise "hello" e toque a pronúncia. Depois pesquise "qwertyuiop" | A Free Dictionary API: definições, exemplos e o áudio da pronúncia. Uma palavra que não existe recebe uma mensagem clara, anunciada ao leitor de tela |
| 7. Soletrando | Abra o Soletrando. Ouça a palavra, digite uma resposta errada e depois a certa | A palavra vem do Dicionário Aberto. Cada letra digitada aparece em Braille. Depois do acerto, a pontuação sobe, a definição aparece e o foco vai para "Próxima palavra" |
| 8. Qualidade (opcional) | No GitHub, abra a última execução do CI na `main` | Os testes, o teste do container e a publicação da imagem rodam a cada merge |

## Preparação

**No dia anterior**

- Grave um vídeo da demonstração inteira, para usar se a internet ou uma API falhar.
- Confira em qual computador será a apresentação e se ele tem som. A leitura em voz alta usa as vozes do navegador: confira se há uma voz em português.

**Antes de apresentar**

1. Rode a aplicação. Com o `uv`, copie o `../../.env.example` para `.env`, preencha a `DJANGO_SECRET_KEY` e rode:

   ```sh
   uv run python manage.py migrate
   uv run python manage.py runserver
   ```

   Ou, com o Docker:

   ```sh
   docker build -t izone .
   docker run --rm -p 8000:8000 -e DJANGO_SECRET_KEY=qualquer-chave -e DJANGO_ALLOWED_HOSTS=localhost izone
   ```

2. Faça os passos 3, 5 e 6 uma vez, cerca de 15 minutos antes. Isso confere as APIs, e as respostas da Wikipédia e da NASA ficam no cache do servidor por uma hora: se uma delas cair durante a apresentação, as mesmas pesquisas continuam funcionando.
3. Volte ao tema "Escuro (padrão)" e ao texto em 100%, e deixe o zoom do navegador em 100%.
4. Feche as outras abas e desative as notificações.

## Se algo falhar

| Problema | O que fazer |
|---|---|
| Uma API fora do ar | Mostre a mensagem de erro da página: ela é parte da solução. Siga para o próximo passo |
| Sem internet | Use o vídeo gravado |
| A leitura em voz alta não fala | Mostre o destaque da frase e siga. Explique que as vozes dependem do navegador e do sistema |
| A palavra do Soletrando é difícil de ouvir | Selecione "Ouvir palavra novamente", ou recarregue a página para receber outra palavra |

## Perguntas prováveis

| Pergunta | Resposta curta |
|---|---|
| Por que não usaram a APOD, como na Entrega 2? | Desde outubro de 2026, a APOD devolve o logo da NASA para qualquer data. O acervo de imagens da NASA não precisa de chave, permite pesquisar e traz descrições mais longas |
| Por que geografia e arte ficaram de fora? | O REST Countries passou a exigir uma chave, e o Met Museum mudou a sua pesquisa. As duas histórias (#22 e #23) estão no plano de evolução |
| Como vocês sabem que o site é acessível? | Testes automáticos conferem o contraste, os títulos e os nomes acessíveis a cada mudança. Roteiros manuais conferem o teclado, a ampliação e a leitura em voz alta. Ainda falta testar com usuários reais de leitores de tela |
| Por que gerar as páginas no servidor, e não usar React? | O HTML semântico chega completo ao leitor de tela, a página funciona sem JavaScript e abre rápido em celulares simples |
| O que acontece quando uma API cai? | A página mostra uma mensagem clara, anunciada ao leitor de tela. As respostas da Wikipédia e da NASA ficam em cache por uma hora |
| Como os testes lidam com as APIs externas? | Os testes trocam cada API por respostas falsas, inclusive de erro. O roteiro MT-05 consulta as APIs reais antes de cada entrega |
| Onde o site está hospedado? | A imagem Docker é testada e publicada a cada merge e roda em qualquer serviço de containers. A hospedagem ainda não foi escolhida |
