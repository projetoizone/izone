import json
import re
from io import BytesIO
from urllib.error import HTTPError, URLError

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from apps.learning import paises

from .helpers import PaisesApiMixin, ibge_api, ibge_country


class PaisesSearchTests(PaisesApiMixin, TestCase):
    url = reverse("learning:paises")

    def search(self, query=""):
        return self.client.get(f"{self.url}?{query}" if query else self.url)

    def test_courses_page_links_to_the_countries_page(self):
        response = self.client.get(reverse("learning:cursos"))

        self.assertContains(
            response,
            f'<a class="btn btn-primary btn-block" href="{self.url}">Acessar curso'
            '<span class="sr-only">: Países do Mundo</span></a>',
            html=True,
        )

    def test_page_lists_the_countries_grouped_by_region(self):
        self.answer(ibge_country(), ibge_country("PT", "Portugal"))

        response = self.search()

        self.urlopen.assert_called_once()
        self.assertContains(response, "<title>Países - iZone</title>")
        self.assertContains(response, "Todos os 2 países</h2>")
        self.assertContains(response, '<h3 id="regiao-1-h">América</h3>', html=True)
        html = response.content.decode()
        self.assertLess(html.index(">Brasil<"), html.index(">Portugal<"))
        self.assertContains(response, f'href="{reverse("learning:pais", args=["br"])}"')

    def test_regions_nav_links_to_each_region(self):
        self.answer(
            ibge_country(),
            ibge_country(
                "PT",
                "Portugal",
                localizacao={
                    "regiao": {"id": {"M49": 150}, "nome": "Europa"},
                    "sub-regiao": {"id": {"M49": 39}, "nome": "Europa meridional"},
                },
            ),
        )

        html = self.search().content.decode()

        nav = re.search(
            r'<nav class="paises-contents" aria-label="Regiões">.*?</nav>',
            html,
            flags=re.DOTALL,
        ).group()
        self.assertEqual(
            re.findall(r'<a href="#(regiao-\d+)">([^<]+)</a>', nav),
            [("regiao-1", "América"), ("regiao-2", "Europa")],
        )
        self.assertIn('id="regiao-1-h"', html)
        self.assertIn('id="regiao-2-h"', html)

    def test_requests_name_the_project(self):
        self.search()

        agent = self.urlopen.call_args.args[0].get_header("User-agent")
        self.assertIn("iZone", agent)
        self.assertIn("https://github.com/projetoizone/izone", agent)

    def test_search_shows_the_matching_country(self):
        response = self.search("q=brasil")

        pais = reverse("learning:pais", args=["br"])
        self.assertContains(response, "<title>brasil - Países - iZone</title>")
        self.assertContains(
            response,
            '<h2 id="resultados-h" tabindex="-1" autofocus>Resultados para “brasil”</h2>',
        )
        self.assertContains(response, "1 país encontrado.")
        self.assertContains(
            response, f'<h3><a href="{pais}?q=brasil">Brasil</a></h3>', html=True
        )
        self.assertContains(
            response, "<p>América · América Latina e Caribe</p>", html=True
        )

    def test_search_matches_ignoring_accent_marks(self):
        self.answer(ibge_country("MX", "México"), ibge_country())

        response = self.search("q=mexico")

        self.assertContains(response, ">México<")

    def test_suggests_a_spelling_that_finds_a_country(self):
        response = self.search("q=Brasil2")

        self.assertContains(
            response,
            f'<p>Você quis dizer <a href="{self.url}?q=Brasil">Brasil</a>?</p>',
            html=True,
        )
        self.assertContains(response, "Nenhum país encontrado.")

    def test_invalid_search_shows_the_error_on_the_field(self):
        cases = {
            "q=": "Digite o nome de um país para pesquisar.",
            "q=" + "a" * 101: "Use no máximo 100 caracteres.",
        }
        for query, message in cases.items():
            with self.subTest(message=message):
                response = self.search(query)

                self.urlopen.assert_not_called()
                html = response.content.decode()
                self.assertIn("<title>Erro: Países - iZone</title>", html)
                self.assertIn(f'<p class="field-error" id="id_q_error">{message}', html)
                tag = re.search(r'<input [^>]*id="id_q"[^>]*>', html).group()
                self.assertIn('aria-invalid="true"', tag)
                self.assertIn("id_q_error", tag)
                self.assertIn("autofocus", tag)

    def test_no_results(self):
        response = self.search("q=xqzjwvkq")

        self.assertContains(response, "Nenhum país encontrado.")

    def test_api_failures_show_a_message(self):
        failures = {
            "offline": URLError("no network"),
            "timeout": TimeoutError(),
            "server error": HTTPError("u", 500, "Error", {}, BytesIO(b"")),
            "too many requests": HTTPError("u", 429, "Too Many", {}, BytesIO(b"")),
            "not json": lambda request, timeout: BytesIO(b"<html>"),
            "no archive": lambda request, timeout: BytesIO(b"[]"),
        }
        for case, failure in failures.items():
            with self.subTest(case=case):
                cache.clear()
                self.urlopen.side_effect = failure

                response = self.search()

                self.assertContains(response, "Pesquisa não concluída", status_code=502)
                self.assertContains(response, paises.UNAVAILABLE, status_code=502)

    def test_search_failure_shows_a_message(self):
        for query in ("q=brasil", ""):
            with self.subTest(query=query):
                cache.clear()
                self.urlopen.side_effect = URLError("no network")

                response = self.search(query)

                self.assertContains(response, "Pesquisa não concluída", status_code=502)

    def test_countries_are_cached(self):
        self.search()
        self.search("q=brasil")
        self.search()

        self.assertEqual(self.urlopen.call_count, 1)

    def test_page_can_skip_to_the_main_content(self):
        response = self.search()

        self.assertContains(response, 'href="#conteudo-principal"')
        self.assertContains(response, '<main id="conteudo-principal"')

    def test_busca_page_links_to_the_countries_page(self):
        response = self.client.get(f"{reverse('learning:busca')}?q=geografia")

        self.assertContains(
            response,
            f'<a href="{self.url}?q=geografia">Consultar “geografia” nos países do IBGE</a>',
            html=True,
        )


class PaisDetalheTests(PaisesApiMixin, TestCase):
    def read(self, sigla="br", query=""):
        url = reverse("learning:pais", args=[sigla])
        return self.client.get(f"{url}?{query}" if query else url)

    def test_asks_the_api_by_the_uppercase_iso_code(self):
        self.read()

        self.assertTrue(self.requested().endswith("/BR"))

    def test_shows_the_country_profile(self):
        response = self.read()

        self.assertContains(response, "<title>Brasil - Países - iZone</title>")
        self.assertContains(response, '<h1 class="page-title">Brasil</h1>', html=True)
        self.assertContains(
            response,
            '<p class="lede">América Latina e Caribe (América)</p>',
            html=True,
        )

    def test_ficha_shows_the_fields_the_api_brings(self):
        response = self.read()

        html = response.content.decode()
        for row in (
            ("<dt>Capital</dt>", "<dd>Brasília</dd>"),
            ("<dt>Região</dt>", "<dd>América</dd>"),
            ("<dt>Sub-região</dt>", "<dd>América Latina e Caribe</dd>"),
            ("<dt>Região intermediária</dt>", "<dd>América do sul</dd>"),
            ("<dt>Área</dt>", "<dd>8.509.360,850 km2</dd>"),
            ("<dt>Línguas</dt>", "<dd>português</dd>"),
            ("<dt>Moedas</dt>", "<dd>Real brasileiro</dd>"),
            ("<dt>Nome em inglês</dt>", "<dd>Brazil</dd>"),
        ):
            with self.subTest(row=row):
                self.assertIn(row[0], html)
                self.assertIn(row[1], html)

    def test_area_number_keeps_the_decimals_of_the_ibge(self):
        self.answer(
            ibge_country(
                "PT",
                "Portugal",
                area={"total": "92090", "unidade": {"nome": "x", "símbolo": "km2"}},
            )
        )

        response = self.read("pt")

        self.assertContains(response, "<dd>92.090 km2</dd>", html=True)

    def test_fields_the_api_does_not_bring_are_left_out(self):
        country = ibge_country(
            linguas=[],
            localizacao={
                "regiao": {"id": {"M49": 19}, "nome": "América"},
                "sub-regiao": {"id": {"M49": 419}, "nome": "América Latina e Caribe"},
            },
        )
        country["nome"] = {"abreviado": "Brasil", "abreviado-EN": None}
        country["unidades-monetarias"] = []
        self.answer(country)

        response = self.read()

        html = response.content.decode()
        for label in (
            "Região intermediária",
            "Línguas",
            "Moedas",
            "Nome em inglês",
        ):
            self.assertNotIn(f"<dt>{label}</dt>", html)
        self.assertContains(response, "<dt>Capital</dt>", html=True)

    def test_history_is_shown_as_one_paragraph(self):
        response = self.read()

        self.assertContains(
            response,
            "<p>Maior país da América do Sul.\n\nSegue a história do país nesta "
            "página do IBGE.</p>",
            html=True,
        )

    def test_text_from_the_api_is_escaped(self):
        self.answer(ibge_country(historico="Use <script>alert(1)</script> aqui."))

        response = self.read()

        self.assertNotContains(response, "<script>alert(1)")
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")

    def test_contents_list_links_to_each_section(self):
        html = self.read().content.decode()

        nav = re.search(
            r'<nav class="paises-contents" aria-labelledby="nesta-pagina-h">.*?</nav>',
            html,
            flags=re.DOTALL,
        ).group()
        self.assertIn('<h2 id="nesta-pagina-h">Nesta página</h2>', nav)
        self.assertIn('<a href="#ficha">Ficha do país</a>', nav)
        self.assertIn('<a href="#historico">Histórico</a>', nav)
        self.assertIn('id="ficha-h"', html)
        self.assertIn('id="historico-h"', html)

    def test_country_without_a_history_has_no_history_section(self):
        self.answer(ibge_country(historico=""))

        response = self.read()

        self.assertNotContains(response, 'id="historico-h"')
        self.assertContains(response, '<a href="#ficha">Ficha do país</a>')

    def test_uppercase_address_leads_to_the_canonical_slug(self):
        response = self.read("BR", query="q=brasil")

        self.assertRedirects(
            response,
            "/learning/cursos/paises/br?q=brasil",
            fetch_redirect_response=False,
        )

        direct = self.read("BR")

        self.assertRedirects(
            direct,
            "/learning/cursos/paises/br",
            fetch_redirect_response=False,
        )

    def test_unknown_country_is_not_found(self):
        self.answer(ibge_country("PT", "Portugal"))

        response = self.read()

        self.assertContains(response, "País não encontrado", status_code=404)
        self.assertContains(
            response, "O IBGE não tem informações para a sigla “BR”", status_code=404
        )

    def test_invalid_siglas_are_not_asked_to_the_api(self):
        for sigla in ("b1", "bra", "..", "%20"):
            with self.subTest(sigla=sigla):
                cache.clear()
                self.urlopen.reset_mock()

                response = self.read(sigla)

                self.urlopen.assert_not_called()
                self.assertContains(response, "País não encontrado", status_code=404)

    def test_api_failure_shows_a_message(self):
        self.urlopen.side_effect = URLError("no network")

        response = self.read()

        self.assertContains(response, "País indisponível", status_code=502)
        self.assertContains(response, paises.UNAVAILABLE, status_code=502)

    def test_back_link_returns_to_the_results(self):
        search = reverse("learning:paises")

        from_results = self.read(query="q=brasil")
        direct = self.read()

        self.assertContains(
            from_results,
            f'<a href="{search}?q=brasil">Voltar aos resultados</a>',
            html=True,
        )
        self.assertContains(direct, f'<a href="{search}">Pesquisar países</a>', html=True)

    def test_country_is_cached(self):
        self.read()
        self.read()

        self.assertEqual(self.urlopen.call_count, 1)

    def test_says_where_the_information_comes_from(self):
        response = self.read()

        self.assertContains(
            response,
            '<a href="https://paises.ibge.gov.br/">Portal Países do IBGE</a>',
            html=True,
        )

    def test_page_can_skip_to_the_main_content(self):
        response = self.read()

        self.assertContains(response, 'href="#conteudo-principal"')
        self.assertContains(response, '<main id="conteudo-principal"')


class PaisesModuleTests(PaisesApiMixin, TestCase):
    """Os casos defensivos do modulo, chamando as funcoes direto."""

    def test_invalid_siglas_never_reach_the_api(self):
        for sigla in ("b", "bra", "b1", "b-", "", "  ", None):
            with self.subTest(sigla=sigla):
                self.assertIsNone(paises.get_country(sigla))

        self.urlopen.assert_not_called()

    def test_unusable_countries_are_left_out_of_the_list(self):
        self.urlopen.side_effect = ibge_api(
            ibge_country(),
            "texto solto no lugar de um pais",
            {"nome": {"abreviado": "Sem sigla"}},
            ibge_country("ZZ", ""),
        )

        countries = paises.countries()

        self.assertEqual([country.nome for country in countries], ["Brasil"])

    def test_pieces_the_api_does_not_bring_come_empty(self):
        pais = paises._pais(
            {
                "id": {"ISO-3166-1-ALPHA-2": "BR"},
                "nome": {"abreviado": "Brasil"},
                "area": {"total": None},
                "localizacao": {"regiao-intermediaria": None},
                "historico": 42,
            }
        )

        self.assertEqual(pais.iso3, "")
        self.assertIsNone(pais.m49)
        self.assertEqual(pais.regiao, "")
        self.assertEqual(pais.regiao_intermediaria, "")
        self.assertEqual(pais.historico, "")
        self.assertEqual(pais.ficha, ())

    def test_a_raw_value_that_is_not_a_country_is_none(self):
        self.assertIsNone(paises._pais("x"))
        self.assertIsNone(paises._pais({"nome": {"abreviado": "Sem sigla"}}))

    def test_area_that_the_ibge_formats_strangely(self):
        cases = {
            "n/a": "n/a km2",
            "": "",
            "1234,5": "1.234,5 km2",
            "1234": "1.234 km2",
            "-123": "-123 km2",
        }
        for area, formatted in cases.items():
            with self.subTest(area=area):
                self.assertEqual(paises.area_com_unidade(area, "km2"), formatted)

    def test_a_response_that_is_not_a_list_is_a_failure(self):
        self.urlopen.side_effect = lambda request, timeout: BytesIO(
            json.dumps({"erro": True}).encode()
        )

        with self.assertRaises(paises.PaisesError):
            paises.countries()

    def test_country_without_a_region_goes_to_outras_regioes(self):
        resumo = paises.PaisResumo(
            sigla="XX", nome="Xangrilá", regiao="", subregiao="", capital=""
        )

        regions = paises.regions([resumo])

        self.assertEqual(regions, ((paises.OUTROS, (resumo,)),))
