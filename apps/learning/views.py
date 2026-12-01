"""
This module (views.py) corresponds to the 'Controller' in the MVC Architecture.

The MVC 'View' is the 'templates/' folder
"""

from urllib.parse import urlencode

from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET

from .forms import PaisSearchForm, SpaceImageSearchForm, WikipediaSearchForm
from . import dictionary, nasa_images, paises, wikipedia


class HomeView(TemplateView):
    template_name = "learning/home.html"


class CursosView(TemplateView):
    template_name = "learning/cursos.html"

    CATEGORIES = (
        ("ciencias", "Ciências e Astronomia"),
        ("enciclopedia", "Enciclopédia e Cultura"),
        ("idiomas", "Idiomas e Comunicação"),
        ("inclusao", "Inclusão e Acessibilidade"),
    )

    DIFFICULTIES = (
        ("facil", "Fácil"),
        ("medio", "Médio"),
        ("dificil", "Difícil"),
    )

    AVAILABLE_COURSES = (
        {
            "title": "Astronomia",
            "description": "Imagens da NASA de nebulosas, galáxias e planetas, cada uma com a sua descrição.",
            "url_name": "learning:astronomia",
            "categories": ("ciencias",),
            "difficulty": "facil",
        },
        {
            "title": "Wikipédia",
            "description": "Artigos da Wikipédia em português sobre qualquer assunto, para ler e ouvir aqui.",
            "url_name": "learning:wikipedia",
            "categories": ("ciencias", "enciclopedia"),
            "difficulty": "facil",
        },
        {
            "title": "Dicionário de Inglês",
            "description": "Aumente seu repertório linguístico do idioma inglês com definições, fonética e áudio.",
            "url_name": "learning:dictionary",
            "categories": ("idiomas",),
            "difficulty": "medio",
        },
        {
            "title": "Soletrando",
            "description": "Ouça palavras em português, escreva como elas se soletram e veja cada letra em Braille.",
            "url_name": "spelling:game",
            "categories": ("idiomas", "inclusao"),
            "difficulty": "facil",
        },
        {
            "title": "Países do Mundo",
            "description": "Fichas de 193 países em português, com dados do IBGE: capital, região, línguas, moedas, área e história.",
            "url_name": "learning:paises",
            "categories": ("ciencias", "enciclopedia"),
            "difficulty": "facil",
        },
    )

    UPCOMING_COURSES = (
        {
            "title": "Ciência de Dados",
            "description": "Aprenda lógica e linguagens para análise de dados de forma acessível.",
            "categories": ("ciencias",),
            "difficulty": "dificil",
        },
        {
            "title": "Literatura Portuguesa",
            "description": "Textos e autores da literatura em formatos adaptados.",
            "categories": ("enciclopedia",),
            "difficulty": "medio",
        },
        {
            "title": "Matemática Básica",
            "description": "Conceitos fundamentais com apoio visual e sonoro.",
            "categories": ("ciencias",),
            "difficulty": "facil",
        },
        {
            "title": "Arte e Acessibilidade",
            "description": "Como a arte se conecta com recursos assistivos e inclusão.",
            "categories": ("enciclopedia", "inclusao"),
            "difficulty": "facil",
        },
        {
            "title": "Cursos de Idiomas",
            "description": "Explore a troca de idiomas para aprender novas línguas.",
            "categories": ("idiomas",),
            "difficulty": "medio",
        },
        {
            "title": "Informática para Idosos",
            "description": "Primeiros passos no computador com instruções detalhadas.",
            "categories": ("inclusao",),
            "difficulty": "facil",
        },
    )

    def _matches(self, course, categories, difficulty):
        if categories and not any(cat in course["categories"] for cat in categories):
            return False
        if difficulty and course["difficulty"] != difficulty:
            return False
        return True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        selected_categories = self.request.GET.getlist("categoria")
        selected_difficulty = self.request.GET.get("dificuldade", "").strip()
        only_available = self.request.GET.get("disponiveis") == "1"

        available = [
            c
            for c in self.AVAILABLE_COURSES
            if self._matches(c, selected_categories, selected_difficulty)
        ]
        upcoming = (
            []
            if only_available
            else [
                c
                for c in self.UPCOMING_COURSES
                if self._matches(c, selected_categories, selected_difficulty)
            ]
        )

        context.update(
            categories=self.CATEGORIES,
            difficulties=self.DIFFICULTIES,
            selected_categories=selected_categories,
            selected_difficulty=selected_difficulty,
            only_available=only_available,
            has_filters=bool(selected_categories or selected_difficulty or only_available),
            available_courses=available,
            upcoming_courses=upcoming,
        )
        return context

class TutoriaisView(TemplateView):
    template_name = "learning/tutoriais.html"

    TUTORIALS = (
        {
            "title": "Usar o leitor de tela",
            "description": "Veja como ativar e navegar pelo iZone usando NVDA, JAWS ou VoiceOver.",
            "duration": "2 min",
            "tema": "leitor-tela",
            "dificuldade": "iniciante",
            "steps": (
                "Use D (NVDA), R (JAWS) ou o rotor no VoiceOver para saltar entre cabeçalho, busca, menu, conteúdo e rodapé.",
                "Pressione H para navegar diretamente pelos títulos de seção da página.",
                "Mantenha a opção “Falar ao navegar” desligada ao usar leitor de tela do sistema para evitar fala duplicada.",
            ),
            "doc_anchor": "leitores-de-tela",
            "doc_label": "Ver detalhes sobre leitores de tela no guia de acessibilidade",
        },
        {
            "title": "Teclas de atalho essenciais",
            "description": "Navegue pelo iZone inteiro usando apenas o teclado.",
            "duration": "2 min",
            "tema": "navegacao",
            "dificuldade": "iniciante",
            "steps": (
                "Pressione Tab na abertura da página e depois Enter em “Pular para o conteúdo principal”.",
                "Use Tab e Shift + Tab para avançar e voltar entre links, botões e campos.",
                "Use Enter ou Espaço para acionar botões e as setas para selecionar temas e velocidade de leitura.",
            ),
            "doc_anchor": "teclado",
            "doc_label": "Ver tabela completa de teclas no guia de acessibilidade",
        },
        {
            "title": "Configurações de contraste",
            "description": "Ajuste o tema de cores e o tamanho da fonte para sua necessidade visual.",
            "duration": "3 min",
            "tema": "navegacao",
            "dificuldade": "iniciante",
            "steps": (
                "Na barra do topo, escolha entre os 6 temas (Escuro, Claro, Alto contraste escuro/claro, Amarelo no preto e Sépia).",
                "Use A+ e A- para ajustar a fonte de 100% até 200%, combinável com o zoom do navegador até 400%.",
                "Se você estiver conectado à sua conta, as preferências ficam salvas automaticamente no perfil.",
            ),
            "doc_anchor": "temas",
            "doc_label": "Ver descrição dos seis temas no guia de acessibilidade",
        },
        {
            "title": "Leitura em voz alta integrada",
            "description": "Ouça páginas inteiras, trechos selecionados e conteúdos em inglês.",
            "duration": "5 min",
            "tema": "idiomas",
            "dificuldade": "intermediario",
            "steps": (
                "Selecione “Ouvir página” na barra de acessibilidade ou selecione um trecho antes para ouvir só a seleção.",
                "Use o seletor de velocidade (0,5x a 2x) para ajustar o ritmo da narração.",
                "Textos em inglês da NASA e do Dicionário são marcados com idioma próprio para troca automática de voz.",
            ),
            "doc_anchor": "barra-de-acessibilidade",
            "doc_label": "Ver recursos da barra de acessibilidade no guia",
        },
    )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tema = self.request.GET.get("tema", "").strip()
        dificuldade = self.request.GET.get("dificuldade", "").strip()

        tutorials = [
            t
            for t in self.TUTORIALS
            if (not tema or t["tema"] == tema)
            and (not dificuldade or t["dificuldade"] == dificuldade)
        ]

        context.update(
            tutorials=tutorials,
            selected_tema=tema,
            selected_dificuldade=dificuldade,
            has_filters=bool(tema or dificuldade),
        )
        return context

class ComunidadeView(TemplateView):
    template_name = "learning/comunidade.html"


class MeuPerfilView(LoginRequiredMixin, TemplateView):
    template_name = "learning/meuperfil.html"


class DicionarioView(TemplateView):
    template_name = "learning/dictionary.html"


class SobreView(TemplateView):
    template_name = "learning/sobre.html"


class PrivacidadeView(TemplateView):
    template_name = "learning/privacidade.html"


class BuscaView(TemplateView):
    template_name = "learning/busca.html"

    RESOURCES = (
        {
            "title": "Astronomia (Acervo NASA)",
            "description": "Pesquise imagens astronômicas da NASA com descrições e metadados acessíveis.",
            "url_name": "learning:astronomia",
            "keywords": "astronomia espaço nasa nebulosa galáxia planeta estrelas buraco negro",
        },
        {
            "title": "Wikipédia em Português",
            "description": "Consulte artigos da Wikipédia em texto limpo, com índice de seções e leitura em voz alta.",
            "url_name": "learning:wikipedia",
            "keywords": "wikipédia enciclopédia artigo pesquisa leitura história ciência geografia",
        },
        {
            "title": "Países do Mundo (IBGE)",
            "description": "Consulte capital, região, línguas, moedas, área e história de 193 países, em português.",
            "url_name": "learning:paises",
            "keywords": "países país geografia ibge capital região língua idioma moeda área histórico mundo",
        },
        {
            "title": "Dicionário de Inglês",
            "description": "Busque definições, fonética, áudio de pronúncia, sinônimos e exemplos em inglês.",
            "url_name": "learning:dictionary",
            "keywords": "dicionário inglês vocabulário idiomas pronúncia definição sinônimos",
        },
        {
            "title": "Soletrando em Braille",
            "description": "Ouça palavras em português, pratique a ortografia e visualize cada letra em Braille.",
            "url_name": "spelling:game",
            "keywords": "soletrando braille jogo português ortografia áudio",
        },
        {
            "title": "Acessibilidade no iZone",
            "description": "Guia de navegação por teclado, leitores de tela, leitura em voz alta e temas de contraste.",
            "url_name": "learning:acessibilidade",
            "keywords": "acessibilidade wcag teclado leitor de tela contraste tema voz atalhos",
        },
    )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get("q", "").strip()
        if query:
            term = query.casefold()
            matches = [
                item
                for item in self.RESOURCES
                if term in item["title"].casefold()
                or term in item["description"].casefold()
                or term in item["keywords"].casefold()
            ]
        else:
            matches = list(self.RESOURCES)

        context.update(query=query, matches=matches)
        return context


@require_GET
def get_definition(request):
    """Consulta a Free Dictionary API e retorna a primeira definição encontrada."""
    try:
        return JsonResponse(dictionary.lookup(request.GET.get("word", "")))
    except dictionary.DictionaryError as error:
        return JsonResponse({"error": str(error)}, status=error.status)


class AcessibilidadeView(TemplateView):
    template_name = "learning/acessibilidade.html"


# a NASA descreve as imagens em ingles: cada atalho tem o nome em portugues e a pesquisa em ingles
SPACE_TOPICS = (
    ("Nebulosas", "nebula"),
    ("Galáxias", "galaxy"),
    ("Aglomerados de estrelas", "star cluster"),
    ("Buracos negros", "black hole"),
    ("Sol", "sun"),
    ("Crateras da Lua", "moon crater"),
    ("Superfície de Marte", "mars surface"),
    ("Júpiter", "jupiter"),
    ("Saturno", "saturn"),
    ("Cometas", "comet"),
    ("Auroras", "aurora"),
)


def search_params(form, page=1):
    """Parametros de uma pesquisa valida, para os links de paginas e o de voltar aos resultados."""
    params = {name: value for name, value in form.cleaned_data.items() if value}
    if page > 1:
        params["pagina"] = page
    return urlencode(params)


def page_number(value, last):
    try:
        page = int(value)
    except (TypeError, ValueError):
        return 1
    return min(max(page, 1), last)


class StatusFromContextMixin:
    """Responde com o status que o contexto pede: 404 se nao achou, 502 se a API falhou."""

    def get(self, request, *args, **kwargs):
        return self.render_context(self.get_context_data(**kwargs))

    def render_context(self, context):
        return self.render_to_response(context, status=context.get("status", 200))


def page_links(url_name, form, page, pages):
    """Os links entre as paginas de uma pesquisa, que levam a pesquisa junto."""
    base = reverse(url_name)
    return {
        # cada resultado leva a pesquisa junto, para o link de voltar aos resultados
        "search_query": search_params(form, page),
        # depois da ultima pagina, a anterior e a ultima que tem resultados
        "prev_url": f"{base}?{search_params(form, min(page - 1, pages))}"
        if page > 1
        else None,
        "next_url": f"{base}?{search_params(form, page + 1)}" if page < pages else None,
        "last_url": f"{base}?{search_params(form, pages)}",
    }


def back_link(request, form_class, url_name, last_page):
    """O link de voltar: aos resultados, se a pagina veio de uma pesquisa, ou a pesquisa vazia."""
    url = reverse(url_name)
    form = form_class(request.GET)
    if not form.is_valid():
        return {"back_url": url}
    page = page_number(request.GET.get("pagina"), last_page)
    return {"back_url": f"{url}?{search_params(form, page)}", "back_to_results": True}


class AstronomiaView(StatusFromContextMixin, TemplateView):
    template_name = "learning/astronomia.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = SpaceImageSearchForm(self.request.GET or None)
        context.update(form=form, topics=SPACE_TOPICS)
        if not form.is_valid():
            # depois de pesquisar, o foco vai para o primeiro campo a corrigir
            for name in form.errors:
                form.fields[name].widget.attrs["autofocus"] = True
                break
            return context

        page = page_number(self.request.GET.get("pagina"), nasa_images.MAX_PAGE)
        try:
            results = nasa_images.search(
                form.cleaned_data["q"],
                year_start=form.cleaned_data["ano_inicio"],
                year_end=form.cleaned_data["ano_fim"],
                page=page,
            )
        except nasa_images.NasaImagesError as error:
            context.update(error=str(error), status=502)
            return context

        context["results"] = results
        context.update(page_links("learning:astronomia", form, page, results.pages))
        return context


class AstronomiaImagemView(StatusFromContextMixin, TemplateView):
    template_name = "learning/astronomia_imagem.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            back_link(
                self.request,
                SpaceImageSearchForm,
                "learning:astronomia",
                nasa_images.MAX_PAGE,
            )
        )
        try:
            image = nasa_images.get_image(kwargs["nasa_id"])
        except nasa_images.NasaImagesError as error:
            context.update(error=str(error), status=502)
            return context
        if image is None:
            context["status"] = 404
            return context

        context["image"] = image
        return context


class WikipediaView(StatusFromContextMixin, TemplateView):
    template_name = "learning/wikipedia.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = WikipediaSearchForm(self.request.GET or None)
        context["form"] = form
        if not form.is_valid():
            # depois de pesquisar, o foco vai para o campo a corrigir
            if form.errors:
                form.fields["q"].widget.attrs["autofocus"] = True
            return context

        page = page_number(self.request.GET.get("pagina"), wikipedia.MAX_PAGE)
        try:
            results = wikipedia.search(form.cleaned_data["q"], page=page)
        except wikipedia.WikipediaError as error:
            context.update(error=str(error), status=502)
            return context

        context["results"] = results
        context["suggestion_url"] = (
            f"{reverse('learning:wikipedia')}?{urlencode({'q': results.suggestion})}"
        )
        context.update(page_links("learning:wikipedia", form, page, results.pages))
        return context


class PaisesView(StatusFromContextMixin, TemplateView):
    template_name = "learning/paises.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = PaisSearchForm(self.request.GET or None)
        context["form"] = form
        if form.is_bound and not form.is_valid():
            # depois de pesquisar, o foco vai para o campo a corrigir
            if form.errors:
                form.fields["q"].widget.attrs["autofocus"] = True
            return context

        query = form.cleaned_data["q"] if form.is_bound else ""
        try:
            if query:
                results, suggestion = paises.search(query)
                context.update(
                    query=query,
                    results=results,
                    suggestion=suggestion,
                    suggestion_url=f"{reverse('learning:paises')}?{urlencode({'q': suggestion})}"
                    if suggestion
                    else "",
                    # cada resultado leva a pesquisa junto, para o link de voltar
                    search_query=urlencode({"q": query}),
                )
                return context
        except paises.PaisesError as error:
            context.update(error=str(error), status=502)
            return context

        try:
            countries = paises.countries()
        except paises.PaisesError as error:
            context.update(error=str(error), status=502)
            return context
        context.update(regions=paises.regions(countries), total=len(countries))
        return context


class PaisDetalheView(StatusFromContextMixin, TemplateView):
    template_name = "learning/pais.html"

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        pais = context.get("pais")
        # siglas em maiusculas, como /cursos/paises/BR, levam ao endereco canonico
        if pais and pais.slug != kwargs["sigla"]:
            url = reverse("learning:pais", args=[pais.slug])
            if request.GET:
                url += "?" + request.GET.urlencode()
            return redirect(url)
        return self.render_context(context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(back_link(self.request, PaisSearchForm, "learning:paises", 1))
        try:
            pais = paises.get_country(kwargs["sigla"])
        except paises.PaisesError as error:
            context.update(error=str(error), status=502)
            return context
        if pais is None:
            context["status"] = 404
            return context

        context["pais"] = pais
        return context


class WikipediaArtigoView(StatusFromContextMixin, TemplateView):
    template_name = "learning/wikipedia_artigo.html"

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        article = context.get("article")
        # outros nomes do artigo (redirecionamentos, minusculas, espacos) levam ao endereco dele
        if article and article.slug != kwargs["titulo"]:
            url = reverse("learning:wikipedia_artigo", args=[article.slug])
            if request.GET:
                url += "?" + request.GET.urlencode()
            return redirect(url)
        return self.render_context(context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            back_link(
                self.request,
                WikipediaSearchForm,
                "learning:wikipedia",
                wikipedia.MAX_PAGE,
            )
        )
        try:
            article = wikipedia.get_article(kwargs["titulo"].replace("_", " "))
        except wikipedia.WikipediaError as error:
            context.update(error=str(error), status=502)
            return context
        if article is None:
            context["status"] = 404
            return context

        context["article"] = article
        return context
