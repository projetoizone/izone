# Documentação do iZone

## Entrega 5: Apresentação final

| Item da entrega | Onde está |
|---|---|
| Apresentação final com demonstração ao vivo da solução e da integração com as APIs | [Roteiro da apresentação e da demonstração](apresentacao.md) |
| Relatório final, com a análise dos resultados, os desafios superados e as melhorias futuras | [Relatório final](relatorio-final.md) |

## Entrega 3: Implementação e Testes

| Item da entrega | Onde está |
|---|---|
| Arquitetura de software completa e documentada | [Arquitetura](arquitetura.md) |
| Solução implementada e testada, com integração às APIs de dados abertos | [Solução implementada](#solução-implementada), abaixo, e o [relatório de testes](relatorio-de-testes.md) |
| Plano de testes | [Plano de testes](plano-de-testes.md) |
| Relatório dos testes realizados | [Relatório de testes](relatorio-de-testes.md) |
| Relatório de refatorações | [Refatorações](refatoracoes.md) |
| Código-fonte atualizado | Este repositório, na branch `main`: <https://github.com/projetoizone/izone> |
| Diagramas UML (classes, casos de uso, atividades e estados)| [Diagramas UML](diagramas-uml.md) |

## Solução implementada

O iZone é uma plataforma web de estudos acessível para pessoas com deficiência visual ou baixa visão. Os conteúdos vêm de quatro APIs de dados abertos, e cada uma alimenta uma página da plataforma:

| API | Página | O que o usuário faz |
|---|---|---|
| Wikipédia em português | Cursos → Wikipédia | Pesquisa qualquer assunto e lê o artigo em texto, com seções navegáveis por títulos, a imagem principal descrita e a leitura em voz alta |
| NASA Image and Video Library | Cursos → Astronomia | Pesquisa imagens por assunto e período e lê a descrição e os créditos de cada uma |
| Free Dictionary API | Cursos → Dicionário de Inglês | Consulta palavras em inglês: definições, exemplos, sinônimos e a pronúncia em áudio |
| Dicionário Aberto | Soletrando | Joga com palavras em português, que aparecem em Braille e são lidas em voz alta |

Em todas as páginas, a barra de acessibilidade oferece seis temas de cores, o aumento do texto até 200% e a leitura em voz alta da página ou de um trecho, com controle de velocidade e destaque da frase lida. Quem tem conta guarda essas preferências, e quem não tem as guarda no navegador.

### Histórias de usuário

| História | Situação |
|---|---|
| #6 a #18: acessibilidade (leitores de tela, teclado, foco, descrições, leitura em voz alta, temas, fonte, zoom, preferências) | Implementadas |
| #19 Criar uma conta | Implementada em parte: cadastro, login e preferências. Editar e excluir a conta só pelo admin, e o progresso nos conteúdos ainda não é gravado |
| #20 Dicionário de inglês | Implementada |
| #21 Imagens astronômicas | Implementada, com o acervo de imagens da NASA no lugar da APOD, que deixou de funcionar |
| #22 Informações de países (REST Countries) | Não implementada: a API passou a exigir uma chave |
| #23 Obras de arte (Met Museum) | Não implementada |
| #24 Wikipédia | Implementada |

17 das 19 histórias de usuário da disciplina estão implementadas, uma delas (#19) em parte. As histórias #22 e #23 fazem parte do plano de evolução do projeto.

### Como executar

Os passos para rodar os testes e a imagem Docker estão no [README do projeto](../../README.md). Para rodar no próprio computador, copie o `../../.env.example` para `.env`, preencha a `DJANGO_SECRET_KEY` e rode:

```sh
uv run python manage.py migrate
uv run python manage.py runserver
```

Depois, abra <http://127.0.0.1:8000/learning/>.
