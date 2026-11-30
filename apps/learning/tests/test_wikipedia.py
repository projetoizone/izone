import json
import re
from io import BytesIO
from urllib.error import HTTPError, URLError

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from apps.learning import wikipedia

from .helpers import (
    COMMONS_FILE,
    WIKI_IMAGE,
    WIKI_THUMB,
    WikipediaApiMixin,
    wiki_article,
    wiki_image,
    wiki_result,
)


class WikipediaSearchTests(WikipediaApiMixin, TestCase):
    url = reverse("learning:wikipedia")

    def search(self, query):
        return self.client.get(f"{self.url}?{query}")

    def test_courses_page_links_to_the_wikipedia_page(self):
        response = self.client.get(reverse("learning:cursos"))

        self.assertContains(
            response,
            f'<a class="btn btn-primary btn-block" href="{self.url}">Acessar curso'
            '<span class="sr-only">: Wikipédia</span></a>',
            html=True,
        )

    def test_page_without_a_search_only_shows_the_form(self):
        response = self.client.get(self.url)

        self.urlopen.assert_not_called()
        self.assertContains(response, "<title>Wikipédia - iZone</title>")
        self.assertContains(response, '<label for="id_q">Assunto</label>')
        self.assertContains(response, 'aria-describedby="id_q_helptext"')
        self.assertContains(response, '<p class="field-hint" id="id_q_helptext">')
        self.assertNotContains(response, 'id="resultados-h"')

    def test_search_asks_wikipedia_in_portuguese_for_articles(self):
        response = self.search("q=fotossíntese")

        params = self.requested()
        self.assertEqual(params["generator"], "search")
        self.assertEqual(params["gsrsearch"], "fotossíntese")
        self.assertEqual(params["gsrnamespace"], "0")
        self.assertEqual(params["gsrlimit"], "10")
        self.assertEqual(params["gsroffset"], "0")
        self.assertContains(
            response, "<title>fotossíntese, página 1 de 1 - Wikipédia - iZone</title>"
        )
        self.assertContains(
            response,
            '<h2 id="resultados-h" tabindex="-1" autofocus>Resultados para “fotossíntese”</h2>',
        )
        self.assertContains(response, "1 artigo encontrado.")

    def test_requests_name_the_project(self):
        self.search("q=fotossíntese")

        agent = self.urlopen.call_args.args[0].get_header("User-agent")
        self.assertIn("iZone", agent)
        self.assertIn("https://github.com/projetoizone/izone", agent)

    def test_results_link_to_the_article_with_its_description(self):
        response = self.search("q=fotossíntese")

        article = reverse("learning:wikipedia_artigo", args=["Fotossíntese"])
        self.assertContains(
            response,
            f'<h3><a href="{article}?q=fotoss%C3%ADntese">Fotossíntese</a></h3>',
            html=True,
        )
        self.assertContains(
            response, "<p>processo celular que guarda a energia da luz</p>", html=True
        )
        self.assertContains(
            response, f'<img src="{WIKI_THUMB}" alt="" loading="lazy">', html=True
        )

    def test_titles_with_spaces_use_underscores_in_the_link(self):
        self.answer(wiki_result("Machado de Assis"))

        response = self.search("q=machado")

        self.assertContains(
            response, 'href="/learning/cursos/wikipedia/Machado_de_Assis?'
        )

    def test_results_keep_the_search_order(self):
        self.answer(wiki_result("Clorofila", index=2), wiki_result("Fotossíntese"))

        html = self.search("q=fotossíntese").content.decode()

        self.assertLess(html.index(">Fotossíntese<"), html.index(">Clorofila<"))

    def test_suggests_a_spelling_that_finds_more(self):
        self.answer(wiki_result(), suggestion="fotossíntese")

        response = self.search("q=fotosintese")

        self.assertContains(
            response,
            f'<p>Você quis dizer <a href="{self.url}?q=fotoss%C3%ADntese">fotossíntese</a>?</p>',
            html=True,
        )

    def test_suggestion_equal_to_the_search_is_left_out(self):
        self.answer(wiki_result(), suggestion="Fotossíntese")

        response = self.search("q=fotossíntese")

        self.assertNotContains(response, "Você quis dizer")

    def test_invalid_search_shows_the_error_on_the_field(self):
        cases = {
            "q=": "Digite um assunto para pesquisar.",
            "q=" + "a" * 301: "Use no máximo 300 caracteres.",
        }
        for query, message in cases.items():
            with self.subTest(message=message):
                response = self.search(query)

                self.urlopen.assert_not_called()
                html = response.content.decode()
                self.assertIn("<title>Erro: Wikipédia - iZone</title>", html)
                self.assertIn(f'<p class="field-error" id="id_q_error">{message}', html)
                tag = re.search(r'<input [^>]*id="id_q"[^>]*>', html).group()
                self.assertIn('aria-invalid="true"', tag)
                self.assertIn("id_q_error", tag)
                self.assertIn("autofocus", tag)

    def test_pages_link_to_each_other_and_keep_the_search(self):
        self.answer(wiki_result(), total=30)

        response = self.search("q=brasil&pagina=2")

        self.assertEqual(self.requested()["gsroffset"], "10")
        self.assertContains(response, "30 artigos encontrados. Página 2 de 3.")
        self.assertContains(response, f'href="{self.url}?q=brasil" rel="prev"')
        self.assertContains(
            response, f'href="{self.url}?q=brasil&amp;pagina=3" rel="next"'
        )
        article = reverse("learning:wikipedia_artigo", args=["Fotossíntese"])
        self.assertContains(response, f'href="{article}?q=brasil&amp;pagina=2"')

    def test_page_number_stays_within_what_the_api_serves(self):
        for value, offset in (("abc", "0"), ("0", "0"), ("99999", "9990")):
            with self.subTest(pagina=value):
                self.search(f"q=brasil&pagina={value}")

                self.assertEqual(self.requested()["gsroffset"], offset)

    def test_page_past_the_last_one_links_back(self):
        self.answer(total=30)

        response = self.search("q=brasil&pagina=5")

        self.assertContains(response, "Esta pesquisa tem 3 páginas.")
        self.assertContains(
            response,
            f'<a href="{self.url}?q=brasil&amp;pagina=3">Ir para a última página</a>',
            html=True,
        )

    def test_no_results(self):
        self.answer(total=0)

        response = self.search("q=xqzjwvkq")

        self.assertContains(response, "Nenhum artigo encontrado.")

    def test_unusable_results_are_left_out(self):
        self.answer(
            wiki_result("Usuário(a):Teste", ns=2),
            wiki_result(""),
            wiki_result("Imagem perigosa", thumbnail={"source": "javascript:alert(1)"}),
            wiki_result("Fotossíntese", index=4),
        )

        response = self.search("q=teste")

        self.assertNotContains(response, "Usuário(a):Teste")
        self.assertNotContains(response, "javascript:")
        self.assertContains(response, "Imagem perigosa")
        self.assertContains(response, ">Fotossíntese<")

    def test_api_failures_show_a_message(self):
        api_error = {"error": {"code": "cirrussearch-backend-error", "info": "x"}}
        failures = {
            "offline": URLError("no network"),
            "timeout": TimeoutError(),
            "server error": HTTPError("u", 500, "Error", {}, BytesIO(b"")),
            "too many requests": HTTPError("u", 429, "Too Many", {}, BytesIO(b"")),
            "not json": lambda request, timeout: BytesIO(b"<html>"),
            "api error": lambda request, timeout: BytesIO(
                json.dumps(api_error).encode()
            ),
            "no query": lambda request, timeout: BytesIO(b"[]"),
        }
        for case, failure in failures.items():
            with self.subTest(case=case):
                cache.clear()
                self.urlopen.side_effect = failure

                response = self.search("q=brasil")

                self.assertContains(response, "Pesquisa não concluída", status_code=502)
                self.assertContains(response, wikipedia.UNAVAILABLE, status_code=502)

    def test_results_are_cached(self):
        self.search("q=brasil")
        self.search("q=brasil")
        self.search("q=portugal")

        self.assertEqual(self.urlopen.call_count, 2)


class WikipediaArticleTests(WikipediaApiMixin, TestCase):
    def read(self, title="Fotossíntese", query=""):
        url = reverse("learning:wikipedia_artigo", args=[title])
        return self.client.get(f"{url}?{query}" if query else url)

    def test_asks_for_the_article_as_plain_text(self):
        self.read()

        article = self.requests()[0]
        self.assertEqual(article["titles"], "Fotossíntese")
        self.assertIn("extracts", article["prop"].split("|"))
        self.assertEqual(article["explaintext"], "1")
        self.assertEqual(article["exsectionformat"], "wiki")
        self.assertEqual(article["redirects"], "1")

    def test_shows_the_title_and_the_short_description(self):
        response = self.read()

        self.assertContains(response, "<title>Fotossíntese - Wikipédia - iZone</title>")
        self.assertContains(
            response, '<h1 class="page-title">Fotossíntese</h1>', html=True
        )
        self.assertContains(
            response,
            '<p class="lede">processo celular que guarda a energia da luz</p>',
            html=True,
        )

    def test_text_is_split_into_paragraphs_and_sections(self):
        response = self.read()

        for paragraph in (
            (
                "Fotossíntese é o processo pelo qual plantas, algas e algumas "
                "bactérias captam a energia da luz."
            ),
            "Quase todo o oxigênio livre da atmosfera tem essa origem.",
            "A luz é absorvida pela clorofila.",
        ):
            with self.subTest(paragraph=paragraph):
                self.assertContains(response, f"<p>{paragraph}</p>", html=True)
        self.assertContains(response, '<h2 id="secao-1">Visão geral</h2>', html=True)
        self.assertContains(response, '<h3 id="secao-2">Etapas</h3>', html=True)
        html = response.content.decode()
        self.assertNotIn("==", html[html.index("<main") : html.index("</main>")])

    def test_sections_without_text_are_left_out(self):
        response = self.read()

        self.assertNotContains(response, "Referências")
        self.assertContains(response, "Visão geral")

    def test_heading_levels_never_skip(self):
        response = self.read()

        self.assertContains(
            response, '<h3 id="secao-4">Fotorrespiração</h3>', html=True
        )

    def test_contents_list_links_to_each_section(self):
        html = self.read().content.decode()

        nav = re.search(
            r'<nav class="wiki-contents" aria-labelledby="neste-artigo-h">.*?</nav>',
            html,
            flags=re.DOTALL,
        ).group()
        self.assertIn('<h2 id="neste-artigo-h">Neste artigo</h2>', nav)
        self.assertEqual(
            re.findall(r'<a href="#(secao-\d+)">([^<]+)</a>', nav),
            [
                ("secao-1", "Visão geral"),
                ("secao-3", "Fixação do carbono"),
                ("secao-5", "Ligações externas"),
            ],
        )

    def test_text_from_the_api_is_escaped(self):
        self.answer(article=wiki_article(extract="Use <script>alert(1)</script> aqui."))

        response = self.read()

        self.assertNotContains(response, "<script>alert(1)")
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")

    def test_asks_commons_about_the_main_image(self):
        self.read()

        image = self.requested()
        self.assertEqual(image["titles"], "File:Aspen_tree_in_sunlight.jpg")
        self.assertEqual(image["prop"], "imageinfo")
        self.assertEqual(set(image["iiprop"].split("|")), {"url", "extmetadata"})
        self.assertEqual(image["iiurlwidth"], "800")
        self.assertEqual(image["iiextmetadatamultilang"], "1")

    def test_main_image_is_described_and_credited(self):
        response = self.read()

        self.assertContains(
            response,
            f'<img src="{WIKI_IMAGE}" width="800" height="1067" '
            'alt="Um álamo com o sol entre as folhas.">',
            html=True,
        )
        self.assertContains(
            response,
            "<figcaption>Imagem: BethGwynne, licença "
            '<a href="https://creativecommons.org/licenses/by-sa/4.0">CC BY-SA 4.0</a>. '
            f'<a href="{COMMONS_FILE}">Ver a imagem no Wikimedia Commons</a></figcaption>',
            html=True,
        )

    def test_description_in_another_language_is_marked(self):
        description = {"en": "An aspen tree in the sun.", "_type": "lang"}
        self.answer(image=wiki_image(ImageDescription=description))

        response = self.read()

        self.assertContains(response, 'alt="An aspen tree in the sun." lang="en"')

    def test_image_without_a_description_is_named_after_the_article(self):
        self.answer(image=wiki_image(ImageDescription=None))

        response = self.read()

        self.assertContains(response, 'alt="Imagem do artigo Fotossíntese"')

    def test_public_domain_image(self):
        self.answer(image=wiki_image(LicenseShortName="Public domain", LicenseUrl=None))

        response = self.read()

        self.assertContains(response, "Imagem: BethGwynne, domínio público.")

    def test_article_without_an_image(self):
        self.answer(article=wiki_article(pageimage=None))

        response = self.read()

        self.assertEqual(self.urlopen.call_count, 1)
        self.assertNotContains(response, "<figure")

    def test_unusable_image_is_left_out(self):
        unsafe = wiki_image()
        unsafe["imageinfo"][0]["thumburl"] = "javascript:alert(1)"
        for case, image in {"not on Commons": None, "unsafe address": unsafe}.items():
            with self.subTest(case=case):
                cache.clear()
                self.answer(image=image)

                response = self.read()

                self.assertNotContains(response, "<figure")
                self.assertNotContains(response, "javascript:")
                self.assertContains(response, "A luz é absorvida pela clorofila.")

    def test_article_is_shown_even_if_the_image_fails(self):
        answer = self.urlopen.side_effect

        def image_fails(request, timeout):
            if "File%3A" in request.full_url:
                raise URLError("no network")
            return answer(request, timeout)

        self.urlopen.side_effect = image_fails

        response = self.read()

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "<figure")
        self.assertContains(response, "A luz é absorvida pela clorofila.")

    def test_disambiguation_page_leads_to_a_search(self):
        self.answer(
            article=wiki_article(
                "Mercúrio",
                extract="Mercúrio pode referir-se a:\nMercúrio (planeta) — o menor planeta",
                pageimage=None,
                pageprops={"disambiguation": ""},
            )
        )

        response = self.read("Mercúrio")

        self.assertIn("pageprops", self.requested()["prop"].split("|"))
        search = reverse("learning:wikipedia")
        self.assertContains(
            response,
            "<p>Esta página lista artigos com nomes parecidos. Para abrir um deles, "
            f'<a href="{search}?q=Merc%C3%BArio">pesquise “Mercúrio”</a>.</p>',
            html=True,
        )

    def test_other_articles_do_not_suggest_a_search(self):
        response = self.read()

        self.assertNotContains(response, "Esta página lista artigos")

    def test_says_where_the_text_comes_from(self):
        response = self.read()

        self.assertContains(
            response,
            '<a href="https://pt.wikipedia.org/wiki/Fotoss%C3%ADntese">'
            "Ler este artigo na Wikipédia</a>",
            html=True,
        )
        self.assertContains(
            response,
            'href="https://pt.wikipedia.org/w/index.php?title=Fot'
            'oss%C3%ADntese&amp;action=history"',
        )
        self.assertContains(
            response,
            '<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.pt_BR">'
            "licença CC BY-SA 4.0</a>",
            html=True,
        )
        self.assertContains(response, "Fórmulas, tabelas e quadros não aparecem")

    def test_other_names_lead_to_the_article(self):
        cases = {
            "EUA": ("Estados Unidos", "Estados_Unidos"),
            "fotossíntese": ("Fotossíntese", "Fotoss%C3%ADntese"),
            "Machado de Assis": ("Machado de Assis", "Machado_de_Assis"),
        }
        for asked, (title, slug) in cases.items():
            with self.subTest(asked=asked):
                cache.clear()
                self.answer(article=wiki_article(title), redirected=asked)

                response = self.read(asked, query="q=eua")

                self.assertRedirects(
                    response,
                    f"/learning/cursos/wikipedia/{slug}?q=eua",
                    fetch_redirect_response=False,
                )

    def test_unknown_article_is_not_found(self):
        for article in (None, {"title": "[x]", "invalid": True}, wiki_article(ns=2)):
            with self.subTest(article=article):
                cache.clear()
                self.answer(article=article)

                response = self.read()

                self.assertContains(response, "Artigo não encontrado", status_code=404)

    def test_api_failure_shows_a_message(self):
        self.urlopen.side_effect = URLError("no network")

        response = self.read()

        self.assertContains(response, "Artigo indisponível", status_code=502)
        self.assertContains(response, wikipedia.UNAVAILABLE, status_code=502)

    def test_back_link_returns_to_the_results(self):
        search = reverse("learning:wikipedia")

        from_results = self.read(query="q=fotoss%C3%ADntese&pagina=2")
        direct = self.read()

        self.assertContains(
            from_results,
            f'<a href="{search}?q=fotoss%C3%ADntese&amp;pagina=2">Voltar aos resultados</a>',
            html=True,
        )
        self.assertContains(
            direct, f'<a href="{search}">Pesquisar na Wikipédia</a>', html=True
        )

    def test_article_is_cached(self):
        self.read()
        self.read()

        self.assertEqual(self.urlopen.call_count, 2)

    def test_accessibility_page_documents_it(self):
        response = self.client.get(reverse("learning:acessibilidade"))

        self.assertContains(response, "Nos artigos da Wikipédia")
