# Arquitetura do iZone

Este documento descreve a arquitetura do iZone como ela está implementada na `main`. Ele atualiza a arquitetura inicial da Entrega 2. A seção [Mudanças desde a Entrega 2](#mudanças-desde-a-entrega-2) lista o que mudou e por quê.

## Visão geral

O iZone é uma plataforma web educacional para pessoas com deficiência visual ou baixa visão. Os conteúdos vêm de APIs de dados abertos: a Wikipédia em português, o acervo de imagens da NASA, a Free Dictionary API e o Dicionário Aberto. O site os apresenta com os recursos de acessibilidade da plataforma: estrutura para leitores de tela, navegação por teclado, temas de contraste, ampliação do texto e leitura em voz alta.

A aplicação é um monólito Django organizado em três apps, com as páginas geradas no servidor. O JavaScript só acrescenta recursos a páginas que já funcionam sem ele: a barra de acessibilidade, o dicionário e o jogo Soletrando.

| Item | Escolha |
|---|---|
| Linguagem | Python 3.13 |
| Framework | Django 6.1, no padrão MVC (no Django, MTV: *model*, *template*, *view*) |
| Banco de dados | SQLite por padrão; outro banco pela variável `DATABASE_URL` |
| Interface | Templates do Django, HTML semântico, CSS próprio e JavaScript sem framework |
| Leitura em voz alta | Web Speech API do navegador |
| Chamadas às APIs | `urllib` (NASA e Wikipédia) e `requests` (dicionários), com cache de 1 hora |
| Servidor de produção | gunicorn, com os arquivos estáticos servidos pelo WhiteNoise |
| Empacotamento | Imagem Docker publicada no GitHub Container Registry |
| Testes e integração contínua | Testes do Django, coverage.py e GitHub Actions |

## Estilo arquitetural

A aplicação segue o MVC do jeito que o Django o organiza:

- **Model:** os modelos (`models.py`) e os módulos que consultam as APIs (`nasa_images.py`, `wikipedia.py`, `dicionario_aberto.py`). Cada módulo de API devolve objetos próprios (*dataclasses*), já validados e no formato que as páginas usam, e nunca o JSON bruto da API.
- **Controller:** as *views* do Django (`views.py`) e as rotas (`urls.py`). Uma *view* valida o pedido com um formulário, chama o modelo e escolhe o template e o status HTTP.
- **View:** os templates (`templates/`) e os arquivos estáticos (`../../public`). Os templates herdam de um layout comum, `public/html/base.html`.

Há dois padrões de integração com as APIs:

1. **Página gerada no servidor** (astronomia e Wikipédia). A *view* consulta a API e devolve o HTML pronto. A página funciona sem JavaScript, e o leitor de tela recebe a estrutura completa (títulos, listas, imagens com texto alternativo) logo ao abrir a página.
2. **Proxy JSON consultado pelo JavaScript** (dicionário de inglês e Soletrando). A página chama uma rota do próprio iZone (`/learning/api/definition`, `/spelling/api/desafio`), e é o servidor que consulta a API externa. O navegador nunca chama as APIs diretamente. Assim, as mensagens de erro são as mesmas em todo o site, e as chaves e o User-Agent ficam no servidor.

## Componentes

```mermaid
flowchart LR
  subgraph nav["Navegador"]
    direction TB
    paginas["Páginas HTML e CSS<br/>(temas de contraste)"]
    a11y["accessibility.js<br/>barra de acessibilidade<br/>e leitura em voz alta"]
    dictjs["dictionary.js"]
    gamejs["game.js<br/>e as classes do jogo<br/>(public/js/spelling/)"]
    fala[("Web Speech API")]
    local[("localStorage")]
  end

  subgraph django["Servidor Django (gunicorn)"]
    direction TB
    urls["config/urls.py"]
    subgraph learning["apps/learning"]
      lviews["views.py"]
      dict[dictionary.py]
      nasa["nasa_images.py"]
      wiki["wikipedia.py"]
    end
    subgraph accounts["apps/accounts"]
      aviews["views.py<br/>cadastro, login, preferências"]
      models["models.py<br/>User, UserPreferences"]
    end
    subgraph spelling["apps/spelling"]
      sviews["views.py"]
      dicab["dicionario_aberto.py"]
    end
    templates["templates/"]
    cache[("cache do Django<br/>1 hora")]
    estaticos["WhiteNoise<br/>arquivos estáticos"]
  end

  banco[("Banco de dados<br/>SQLite ou DATABASE_URL")]
  apinasa[["NASA Image and<br/>Video Library"]]
  apiwiki[["Wikipédia<br/>em português"]]
  apidict[["Free Dictionary API"]]
  apidicab[["Dicionário Aberto"]]

  paginas -- "pedidos HTTP" --> urls
  urls --> lviews & aviews & sviews
  lviews --> templates
  lviews --> dict --> apidict
  lviews --> nasa --> apinasa
  lviews --> wiki --> apiwiki
  lviews -- "requests" --> apidict
  nasa & wiki & dict --> cache
  sviews --> dicab --> apidicab
  aviews --> models --> banco
  dictjs -- "fetch, JSON" --> lviews
  gamejs -- "fetch, JSON" --> sviews
  a11y -- "POST preferências" --> aviews
  a11y --> fala
  a11y --> local
  gamejs --> fala
  estaticos -. "CSS e JS" .-> paginas
```

*Figura 1: componentes do iZone e as APIs que eles consultam.*

### Módulos

| Pasta | Responsabilidade |
|---|---|
| `../../config` | Configurações (lidas do ambiente ou do arquivo `../../.env`), rotas principais e o ponto de entrada WSGI do gunicorn |
| `../../apps/accounts` | Contas e preferências: modelos `User` e `UserPreferences`, cadastro, login, logout, a rota que salva as preferências e um *context processor* que entrega as preferências da conta a todo template |
| `../../apps/learning` | As páginas da plataforma (início, cursos, tutoriais, comunidade, perfil, acessibilidade) e as integrações com a NASA, a Wikipédia e a Free Dictionary API |
| `../../apps/spelling` | O jogo Soletrando, com as palavras do Dicionário Aberto e a escrita em Braille. Também é usado na disciplina de TAPOO |
| `../../public/html` | O layout comum `base.html`: link para pular ao conteúdo, cabeçalho com a barra de acessibilidade, menu, região de avisos para leitores de tela e rodapé |
| `../../public/css` | `style.css` com os seis temas de cores em variáveis CSS e o layout responsivo, e uma folha por página |
| `../../public/js` | `accessibility.js` (barra de acessibilidade e leitura em voz alta), `dictionary.js` e `game.js`, que monta o jogo a partir das classes de `../../public/js/spelling` (Braille, desafios, pontuação, fala, modelo e interface) |
| `../../prototype` | O protótipo estático da Entrega 2, publicado no GitHub Pages. Usa o mesmo `accessibility.js` |

### Rotas

| Rota | View | Resposta |
|---|---|---|
| `/` | `HomeView` | Página inicial |
| `/learning/` | `HomeView` | Página inicial |
| `/learning/busca/` | `BuscaView` | Página de busca |
| `/learning/cursos` | `CursosView` | Lista de cursos |
| `/learning/cursos/astronomia` | `AstronomiaView` | Pesquisa no acervo da NASA |
| `/learning/cursos/astronomia/<nasa_id>` | `AstronomiaImagemView` | Uma imagem da NASA com descrição e créditos |
| `/learning/cursos/wikipedia` | `WikipediaView` | Pesquisa na Wikipédia |
| `/learning/cursos/wikipedia/<título>` | `WikipediaArtigoView` | Um artigo da Wikipédia em texto |
| `/learning/cursos/dictionary` | `DicionarioView` | Página do dicionário de inglês |
| `/learning/api/definition?word=` | `get_definition` | JSON com a definição (proxy da Free Dictionary API) |
| `/learning/tutoriais`, `/comunidade`, `/acessibilidade` | `TutoriaisView`, `ComunidadeView`, `AcessibilidadeView` | Páginas de conteúdo e a ajuda de acessibilidade |
| `/learning/meuperfil` | `MeuPerfilView` | Perfil (só com login) |
| `/accounts/signup`, `/login`, `/logout` | `SignUpView`, `LogInView`, `LogoutView` | Contas |
| `/accounts/update-preferences` | `UpdatePreferencesView` | Salva tema, contraste e tamanho da fonte na conta (POST) |
| `/spelling/game` | `GameView` | Jogo Soletrando |
| `/spelling/api/desafio` | `challenge` | JSON com a palavra e a definição da rodada |
| `/learning/sobre/` | `SobreView` | Informações sobre o projeto iZone |
| `/learning/privacidade/` | `PrivacidadeView` | Informações sobre privacidade |
| `/admin/` | Admin do Django | Administração |

## Integração com as APIs de dados abertos

| API | Módulo | O que o iZone consulta | Chave | Cache |
|---|---|---|---|---|
| Wikipédia em português | `../../apps/learning/wikipedia.py` | Pesquisa (`generator=search`), texto do artigo (TextExtracts), imagem principal e seus créditos (Wikimedia Commons) | Não | 1 hora |
| NASA Image and Video Library | `../../apps/learning/nasa_images.py` | Pesquisa por assunto e período (`/search`) e cada imagem com descrição, autor e centro da NASA | Não | 1 hora |
| Free Dictionary API | `../../apps/learning/views.py` (`get_definition`) | Verbetes em inglês: pronúncias com áudio, classes gramaticais, definições, exemplos, sinônimos e licença | Não | Não |
| Dicionário Aberto | `../../apps/spelling/dicionario_aberto.py` | Uma palavra aleatória e as suas definições em português | Não | Não |

As integrações seguem as mesmas regras:

- **Tempo limite de 10 segundos** em toda chamada, para que uma API lenta não trave a página.
- **Erros que a página consegue mostrar.** Falha de rede, tempo esgotado, erro HTTP, JSON inválido ou resposta em formato inesperado viram uma mensagem em português, e a página continua navegável. Nos módulos da NASA, da Wikipédia e do Dicionário Aberto, a falha é uma exceção do módulo (`NasaImagesError`, `WikipediaError`, `DicionarioError`), e a *view* responde 502. O proxy do dicionário de inglês responde 502, ou 504 quando a API demora demais.
- **Validação do que vem de fora.** Os endereços de imagens e links só são aceitos com `http` ou `https`, e o HTML embutido nos textos é removido antes de chegar ao template. No dicionário de inglês, o `dictionary.js` faz a mesma checagem dos endereços e insere os textos como texto, nunca como HTML.
- **Acessibilidade dos dados.** As imagens levam como texto alternativo a descrição publicada pela fonte. Quando ela está em inglês, o elemento recebe `lang="en"`, para que o leitor de tela e a leitura em voz alta troquem a pronúncia. As licenças e os autores aparecem junto ao conteúdo, como as licenças CC BY-SA exigem.
- **Identificação.** As chamadas à NASA e à Wikipédia enviam um User-Agent que identifica o iZone, como a Wikimedia pede.

### Pesquisa na Wikipédia

```mermaid
sequenceDiagram
  autonumber
  actor U as Usuário
  participant N as Navegador
  participant V as WikipediaView
  participant F as WikipediaSearchForm
  participant W as wikipedia.py
  participant C as Cache do Django
  participant A as API da Wikipédia

  U->>N: digita "fotossíntese" e tecla Enter
  N->>V: GET /learning/cursos/wikipedia?q=fotossíntese
  V->>F: valida o campo q
  F-->>V: assunto válido
  V->>W: search("fotossíntese", page=1)
  W->>C: procura a mesma consulta
  alt já consultada na última hora
    C-->>W: resposta guardada
  else primeira vez
    W->>A: GET api.php?generator=search&gsrsearch=fotossíntese
    A-->>W: JSON com títulos, descrições e miniaturas
    W->>C: guarda por 1 hora
  end
  W-->>V: SearchPage (resultados, total, sugestão)
  V-->>N: HTML com o título dos resultados em foco, a lista e a paginação
  N-->>U: o leitor de tela lê o título dos resultados
```

*Figura 2: uma pesquisa na Wikipédia, gerada no servidor.*

Ao abrir um artigo, `get_article()` busca o texto puro e o divide em seções. Os títulos das seções viram `h2` a `h6` sem pular níveis, para quem navega pelos títulos com o leitor de tela. As seções vazias (referências, notas) ficam de fora. Outros nomes do artigo, como `EUA`, redirecionam para o endereço do próprio artigo (`Estados_Unidos`).

### Consulta ao dicionário de inglês

```mermaid
sequenceDiagram
  autonumber
  actor U as Usuário
  participant J as dictionary.js
  participant V as get_definition
  participant A as Free Dictionary API

  U->>J: digita "hello" e tecla Enter
  J->>V: GET /learning/api/definition?word=hello
  alt palavra vazia
    V-->>J: 400 {"error": "Digite uma palavra para pesquisar."}
  else palavra preenchida
    V->>A: GET /api/v2/entries/en/hello (até 10 s)
    alt palavra encontrada
      A-->>V: 200, verbetes em JSON
      V-->>J: 200 {word, phonetics, meanings, license, source_urls}
    else palavra desconhecida
      A-->>V: 404
      V-->>J: 404 {"error": "Palavra não encontrada."}
    else API lenta ou fora do ar
      V-->>J: 504 ou 502 com a mensagem de erro
    end
  end
  J-->>U: mostra o resultado ou o erro e o anuncia ao leitor de tela
```

*Figura 3: uma consulta ao dicionário, pelo proxy JSON.*

## Dados

```mermaid
erDiagram
  User ||--|| UserPreferences : "tem"
  User {
    int id
    string username
    string email
    string password "hash"
    datetime last_login
  }
  UserPreferences {
    int id
    int user_id "um para um"
    string theme "light, dark, yellow, sepia"
    string contrast "normal, high"
    float font_size "1.0 a 2.0, ou 4.0"
  }
```

*Figura 4: o modelo de dados.*

- `User` estende o usuário do Django (`AbstractUser`), o que deixa espaço para campos próprios sem migrar os dados.
- `UserPreferences` guarda as preferências visuais de cada conta. É criada junto com o usuário (sinal `post_save`) e, se faltar, pelo *context processor*. Os valores possíveis são enumerações (`enums.py`), validadas por `clean_preferences()` antes de salvar.
- **Quem não tem conta** guarda as mesmas preferências no `localStorage` do navegador. Ao se cadastrar, o formulário envia as preferências escolhidas até ali, e a conta nova começa com elas.
- O conteúdo educacional não fica no banco. Ele vem das APIs a cada consulta, com cache de uma hora.

## Acessibilidade na arquitetura

A acessibilidade está no layout comum, e não em cada página. Assim, uma página nova já nasce com ela:

- **Estrutura** (`base.html`): link "Pular para o conteúdo principal", regiões nomeadas (cabeçalho, menu "Principal", pesquisa, conteúdo, rodapé), um único `h1` por página e uma região `aria-live` para avisos ao leitor de tela.
- **Barra de acessibilidade** (`accessibility.js`): seletor com seis temas de cores, A+ e A- (texto de 100% a 200%), leitura em voz alta da página ou do trecho selecionado, com pausa, velocidade de 0,5x a 2x e destaque da frase sendo lida.
- **Preferências** aplicadas antes do primeiro desenho da página, a partir da conta ou do `localStorage`, para que a página nunca pisque no tema errado.
- **Temas** definidos como variáveis CSS em `style.css`. Os testes leem esse arquivo e conferem o contraste de cada tema contra os mínimos da WCAG 2.2.

A página `/learning/acessibilidade` documenta todos esses recursos e os atalhos de teclado.

## Configuração e implantação

As configurações vêm de variáveis de ambiente ou do arquivo `../../.env` (modelo em `.env.example`): `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` e `DATABASE_URL`. Nenhum segredo fica no repositório.

O `../../Dockerfile` monta a imagem de produção:

- dependências instaladas pelo `../../uv.lock`, sempre as mesmas versões;
- arquivos estáticos coletados na montagem e servidos comprimidos pelo WhiteNoise;
- gunicorn rodando com um usuário sem privilégios, e o código só para leitura;
- migrações aplicadas quando o container inicia.

```mermaid
flowchart LR
  dev["Integrante do grupo"] -- "pull request" --> gh["GitHub<br/>projetoizone/izone"]
  gh -- "cada PR e cada merge" --> ci

  subgraph ci["GitHub Actions (ci.yml)"]
    direction TB
    testes["tests<br/>check, migrações,<br/>testes e cobertura"]
    imagem["image<br/>monta a imagem e<br/>testa o container"]
    publicar["publish<br/>só na main, depois<br/>de tests e image"]
    testes --> publicar
    imagem --> publicar
  end

  publicar -- "sha-commit e latest" --> ghcr[("GitHub Container Registry<br/>ghcr.io/projetoizone/izone")]
  ghcr -. "hospedagem a definir" .-> host["Container em produção<br/>gunicorn + WhiteNoise"]
  host --> banco[("Banco de dados")]
  host --> apis[["APIs de dados abertos"]]
  gh -- "prototype/ na main" --> pages["GitHub Pages<br/>protótipo estático"]
```

*Figura 5: integração contínua e implantação.*

A cada pull request, o CI roda as verificações do Django, os testes com cobertura e um teste do container. A cada merge na `main`, depois que tudo passa, ele publica a imagem em `ghcr.io/projetoizone/izone` com as tags `sha-<commit>` e `latest`. A hospedagem da imagem ainda não foi escolhida.

## Decisões de arquitetura

| Decisão | Alternativas consideradas | Motivo |
|---|---|---|
| Páginas geradas no servidor | Aplicação de página única (React, Vue) | O HTML semântico chega completo ao leitor de tela, a página funciona sem JavaScript e abre rápido em celulares simples |
| O servidor consulta as APIs, e não o navegador | Chamadas diretas do JavaScript | Cache compartilhado, mensagens de erro iguais em todo o site, User-Agent e chaves fora do navegador |
| Um módulo por API, que devolve *dataclasses* | Usar o JSON da API direto nos templates | Os templates não dependem do formato de cada API, e os testes trocam a API por respostas falsas num ponto só |
| NASA Image and Video Library no lugar da APOD | APOD, como na Entrega 2 | Desde outubro de 2026, a APOD devolve o logo da NASA para qualquer data |
| SQLite por padrão, outro banco por `DATABASE_URL` | Fixar o banco no código | Desenvolvimento sem instalar nada, e um banco gerenciado em produção mudando só uma variável |
| Configuração por variáveis de ambiente | Valores no `settings.py` | Nenhum segredo no repositório, e a mesma imagem serve em qualquer ambiente |
| Imagem Docker publicada pelo CI | Implantar a partir do código-fonte em cada serviço | A imagem testada no CI é a mesma que vai para produção, e trocar de hospedagem não muda a montagem |

## Mudanças desde a Entrega 2

| Entrega 2 | Hoje | Motivo |
|---|---|---|
| Uma app `conteudo/`, com as APIs numa pasta `apis/` | Três apps (`accounts`, `learning`, `spelling`), e cada módulo de API dentro da app que o usa | Separar contas, plataforma e o jogo, que também é da disciplina de TAPOO (PR #33) |
| NASA APOD | NASA Image and Video Library | A APOD deixou de funcionar (ver acima) |
| Cache do Django no SQLite | Cache em memória do Django (o padrão), por processo | Basta para respostas de uma hora. Um cache compartilhado entre processos fica para a implantação |
| `requests` em todas as chamadas | `urllib` na NASA e na Wikipédia, `requests` nos dicionários | Os módulos foram escritos por integrantes diferentes. Unificar o cliente HTTP é uma refatoração planejada |
| REST Countries e Met Museum | Ainda não integradas (#22 e #23) | O REST Countries v5 exige uma chave, e a pesquisa do Met mudou para `/v1.1/search`. Ficam para a evolução do projeto |
| Hospedagem a definir | Imagem Docker publicada a cada merge; hospedagem ainda a definir | Primeiro passo para a demonstração ao vivo |
