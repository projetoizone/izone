# Diagramas UML do iZone (Projeto A)

Este documento reúne os quatro diagramas UML do Projeto A (`apps/learning/`, `apps/accounts/` e recursos compartilhados em `public/`), refletindo a implementação atual na `main`.

## 1. Diagrama de Classes

Representa as classes de domínio, modelos persistidos, formulários, *mixins*, *views* e serviços de integração às APIs abertas nos apps `accounts` e `learning`.

```mermaid
classDiagram
  direction TB

  class AbstractUser {
    <<Django>>
  }

  class User {
    +int id
    +str username
    +str email
    +str password
  }

  class Theme {
    <<enumeration>>
    LIGHT
    DARK
    YELLOW
    SEPIA
  }

  class Contrast {
    <<enumeration>>
    NORMAL
    HIGH
  }

  class FontSize {
    <<enumeration>>
    FS100
    FS110
    ...
    FS400
  }

  class UserPreferences {
    +User user
    +Theme theme
    +Contrast contrast
    +float font_size
  }

  class UserSignUpForm {
    +Meta
  }

  class SignUpView {
    +form_valid(form)
  }

  class LogInView
  class UpdatePreferencesView {
    +post(request) JsonResponse
  }

  AbstractUser <|-- User
  User "1" -- "1" UserPreferences : possui
  UserPreferences --> Theme
  UserPreferences --> Contrast
  UserPreferences --> FontSize
  SignUpView --> UserSignUpForm
  SignUpView ..> UserPreferences : inicializa
  UpdatePreferencesView ..> UserPreferences : atualiza

  class StatusFromContextMixin {
    <<mixin>>
    +get(request, *args, **kwargs)
    +render_context(context)
  }

  class HomeView
  class CursosView {
    +CATEGORIES
    +DIFFICULTIES
    +AVAILABLE_COURSES
    +UPCOMING_COURSES
    +get_context_data()
  }
  class TutoriaisView {
    +TUTORIALS
    +get_context_data()
  }
  class ComunidadeView
  class MeuPerfilView
  class DicionarioView
  class AcessibilidadeView
  class SobreView
  class PrivacidadeView
  class BuscaView {
    +RESOURCES
    +get_context_data()
  }

  class AstronomiaView {
    +get_context_data()
  }
  class AstronomiaImagemView {
    +get_context_data()
  }
  class WikipediaView {
    +get_context_data()
  }
  class WikipediaArtigoView {
    +get(request, *args, **kwargs)
    +get_context_data()
  }

  class SpaceImageSearchForm {
    +CharField q
    +IntegerField ano_inicio
    +IntegerField ano_fim
    +clean()
  }
  class WikipediaSearchForm {
    +CharField q
  }

  StatusFromContextMixin <|-- AstronomiaView
  StatusFromContextMixin <|-- AstronomiaImagemView
  StatusFromContextMixin <|-- WikipediaView
  StatusFromContextMixin <|-- WikipediaArtigoView

  AstronomiaView --> SpaceImageSearchForm
  WikipediaView --> WikipediaSearchForm

  class NasaImagesService {
    <<module nasa_images>>
    +search(query, year_start, year_end, page) NasaSearchPage
    +get_image(nasa_id) NasaImage
  }
  class NasaSearchPage {
    <<dataclass>>
    +tuple~NasaImage~ images
    +int total
    +int page
    +pages() int
  }
  class NasaImage {
    <<dataclass>>
    +str nasa_id
    +str title
    +tuple~str~ description
    +date created
    +str credit
    +str center
    +tuple~str~ keywords
    +str thumbnail
    +tuple~Rendition~ renditions
    +str original
    +details_url() str
    +shown() Rendition
    +srcset() str
  }
  class Rendition {
    <<dataclass>>
    +str url
    +int width
    +int height
  }
  class NasaImagesError {
    <<exception>>
  }

  NasaSearchPage "1" *-- "*" NasaImage
  NasaImage "1" *-- "*" Rendition
  NasaImagesService ..> NasaSearchPage
  NasaImagesService ..> NasaImagesError
  AstronomiaView --> NasaImagesService
  AstronomiaImagemView --> NasaImagesService

  class WikipediaService {
    <<module wikipedia>>
    +search(query, page) WikiSearchPage
    +get_article(title) Article
  }
  class WikiSearchPage {
    <<dataclass>>
    +tuple~SearchResult~ results
    +int total
    +int page
    +str suggestion
    +pages() int
  }
  class SearchResult {
    <<dataclass>>
    +str title
    +str description
    +str thumbnail
    +slug() str
  }
  class Article {
    <<dataclass>>
    +str title
    +str description
    +tuple~str~ intro
    +tuple~Section~ sections
    +str url
    +Image image
    +bool disambiguation
    +slug() str
    +history_url() str
    +contents() tuple~Section~
  }
  class Section {
    <<dataclass>>
    +int level
    +str title
    +tuple~str~ paragraphs
    +str anchor
  }
  class Image {
    <<dataclass>>
    +str url
    +int width
    +int height
    +str alt
    +str alt_lang
    +str author
    +str license
    +str license_url
    +str page_url
    +public_domain() bool
  }
  class WikipediaError {
    <<exception>>
  }

  WikiSearchPage "1" *-- "*" SearchResult
  Article "1" *-- "*" Section
  Article "1" o-- "0..1" Image
  WikipediaService ..> WikiSearchPage
  WikipediaService ..> Article
  WikipediaService ..> WikipediaError
  WikipediaView --> WikipediaService
  WikipediaArtigoView --> WikipediaService

  class DictionaryService {
    <<module dictionary>>
    +lookup(word) dict
  }
  class DictionaryError {
    <<exception>>
    +int status
  }

  DictionaryService ..> DictionaryError
  DicionarioView ..> DictionaryService : endpoint get_definition
```
*Figura 1: diagrama de classes.*

## 2. Diagrama de Casos de Uso
Mostra os atores que interagem com a plataforma, os casos de uso disponíveis para visitantes, estudantes autenticados e administradores, e as dependências com as APIs externas.

```mermaid
flowchart LR
  Visitante["«ator»\nVisitante"]
  Estudante["«ator»\nEstudante autenticado"]
  Admin["«ator»\nAdministrador"]

  NASA["«sistema externo»\nNASA Image Library"]
  Wiki["«sistema externo»\nWikipédia / Commons"]
  Dict["«sistema externo»\nFree Dictionary API"]

  subgraph iZone["Sistema iZone (Projeto A)"]
    UC01(["UC01: Ajustar fonte, tema e contraste"])
    UC02(["UC02: Ouvir página ou trecho em voz alta"])
    UC03(["UC03: Consultar guia de acessibilidade e tutoriais"])
    UC04(["UC04: Pesquisar catálogo de cursos e busca global"])
    UC05(["UC05: Pesquisar e visualizar imagens astronômicas"])
    UC06(["UC06: Pesquisar e ler artigos da Wikipédia"])
    UC07(["UC07: Consultar definições e pronúncia em inglês"])
    UC08(["UC08: Criar conta e autenticar-se"])
    UC09(["UC09: Salvar preferências na conta"])
    UC10(["UC10: Acessar perfil e velocidade de leitura"])
    UC11(["UC11: Gerenciar usuários e contas no Admin"])
  end

  Estudante -- "generaliza" --> Visitante

  Visitante --> UC01
  Visitante --> UC02
  Visitante --> UC03
  Visitante --> UC04
  Visitante --> UC05
  Visitante --> UC06
  Visitante --> UC07
  Visitante --> UC08

  Estudante --> UC09
  Estudante --> UC10

  Admin --> UC11

  UC05 -. "«extend»" .-> UC02
  UC06 -. "«extend»" .-> UC02
  UC07 -. "«extend»" .-> UC02

  UC09 -. "«include»" .-> UC08
  UC10 -. "«include»" .-> UC08

  UC05 --- NASA
  UC06 --- Wiki
  UC07 --- Dict
```
*Figura 2: diagrama de casos de uso.*

## 3. Diagrama de Atividades
Descreve o fluxo completo de uma pesquisa educacional acessível nas integrações com APIs abertas (validação de entrada, consulta ao cache de 1 hora, requisição externa com timeout, tratamento de falhas e consumo acessível na interface).

```mermaid
flowchart TD
  Inicio(["Início"]) --> Digita["Usuário preenche assunto e envia formulário"]
  Digita --> Valida{"Entrada válida?"}

  Valida -- "Não" --> ErroForm["Exibir erro associado ao campo com aria-invalid e foco"]
  ErroForm --> Fim(["Fim"])

  Valida -- "Sim" --> BuscaCache{"Resposta está no cache\n(até 1 hora)?"}

  BuscaCache -- "Sim" --> MontaDados["Montar objetos de domínio / JSON sanitizado"]

  BuscaCache -- "Não" --> ChamaAPI["Consultar API externa\n(timeout de 10s, User-Agent iZone)"]
  ChamaAPI --> APIOk{"API respondeu com\ndados válidos?"}

  APIOk -- "Não (404 / 502 / 504)" --> MsgErro["Retornar status HTTP adequado e\nmensagem clara anunciada via aria-live"]
  MsgErro --> Fim

  APIOk -- "Sim" --> SalvaCache["Armazenar resposta no cache (1h)"]
  SalvaCache --> MontaDados

  MontaDados --> Render["Renderizar conteúdo acessível\n(títulos sem pular níveis, alt, créditos e lang='en')"]
  Render --> Foco["Anunciar resultado e posicionar foco"]
  Foco --> QuerOuvir{"Usuário aciona\nleitura em voz alta?"}

  QuerOuvir -- "Não" --> Fim
  QuerOuvir -- "Sim" --> TTS["Ler trechos respeitando idioma\n(pt-BR / en), velocidade e destaque visual"]
  TTS --> Fim
```
*Figura 3: diagrama de atividades.*

## 4. Diagrama de Estados
Representa a máquina de estados do módulo de leitura em voz alta (public/js/accessibility.js), controlado pela barra de acessibilidade e integrado com os trechos em português e inglês das páginas.

```mermaid
stateDiagram-v2
  [*] --> idle

  state "Ocioso (idle)" as idle
  state "Reproduzindo (playing)" as playing {
    [*] --> PreparandoFrase
    PreparandoFrase --> FalandoFrase : SpeechSynthesisUtterance com lang e rate
    FalandoFrase --> DestacandoPalavra : onboundary(word) aplica highlight tts-word
    DestacandoPalavra --> FalandoFrase
    FalandoFrase --> PreparandoFrase : onend com proxima frase
  }
  state "Pausado (paused)" as paused

  idle --> playing : Clicar em "Ouvir página" ou "Ouvir trecho" [extrai trechos e inicia fala]
  playing --> paused : Clicar em "Pausar leitura" ou chamada izone.speak() [mantém destaque da frase]
  paused --> playing : Clicar em "Continuar leitura" [retoma da frase pausada]
  playing --> playing : Alterar velocidade [reinicia frase atual com novo rate]
  playing --> idle : Clicar em "Parar leitura", fim do texto ou onerror [limpa destaques]
  paused --> idle : Clicar em "Parar leitura" [limpa destaques e restaura foco]
```
*Figura 4: diagrama de estados.*
