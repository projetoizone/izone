import re
from io import BytesIO
from urllib.error import HTTPError, URLError

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from apps.learning import nasa_images

from .helpers import NasaApiMixin, nasa_item


class SpaceImageSearchTests(NasaApiMixin, TestCase):
    url = reverse("learning:astronomia")

    def search(self, query):
        return self.client.get(f"{self.url}?{query}")

    def test_courses_page_links_to_the_astronomy_page(self):
        response = self.client.get(reverse("learning:cursos"))

        self.assertContains(response, f'href="{self.url}"')

    def test_page_without_a_search_only_shows_the_form(self):
        response = self.client.get(self.url)

        self.urlopen.assert_not_called()
        self.assertContains(response, '<label for="id_q">Assunto, em inglês</label>')
        self.assertContains(response, 'aria-describedby="id_q_helptext"')
        self.assertContains(response, '<p class="field-hint" id="id_q_helptext">')
        self.assertContains(response, "<legend>Período, opcional</legend>")
        self.assertNotContains(response, 'id="resultados-h"')

    def test_topics_have_portuguese_names_and_search_in_english(self):
        response = self.client.get(self.url)

        self.assertContains(
            response,
            f'<a class="btn btn-outline" href="{self.url}?q=black%20hole">Buracos negros</a>',
            html=True,
        )

    def test_search_asks_the_nasa_for_images_of_the_subject(self):
        response = self.search("q=nebula")

        self.assertEqual(
            self.requested(),
            {"q": "nebula", "media_type": "image", "page": "1", "page_size": "12"},
        )
        self.assertContains(
            response,
            "<title>nebula, página 1 de 1 - Imagens astronômicas - iZone</title>",
        )
        self.assertContains(
            response,
            '<h2 id="resultados-h" tabindex="-1" autofocus>Resultados para “nebula”</h2>',
        )
        self.assertContains(response, "1 imagem encontrada.")
        detail = reverse("learning:astronomia_imagem", args=["PIA14417"])
        self.assertContains(
            response,
            f'<a href="{detail}?q=nebula"><span lang="en">Weighing in on the Dumbbell Nebula</span>'
            '<span class="sr-only">, 10/08/2011</span></a>',
            html=True,
        )
        self.assertContains(
            response,
            '<img src="https://images-assets.nasa.gov/image/PIA14417/PIA14417~thumb.jpg" alt="" loading="lazy">',
            html=True,
        )

    def test_current_topic_is_marked(self):
        response = self.search("q=nebula")

        self.assertContains(
            response,
            f'<a class="btn btn-outline" href="{self.url}?q=nebula" aria-current="true">Nebulosas</a>',
            html=True,
        )

    def test_years_narrow_the_search(self):
        self.search("q=galaxy&ano_inicio=2000&ano_fim=2010")

        params = self.requested()
        self.assertEqual(params["year_start"], "2000")
        self.assertEqual(params["year_end"], "2010")

    def test_invalid_search_shows_the_error_on_the_field(self):
        cases = {
            "q=": ("q", "Digite um assunto para pesquisar."),
            "q=galaxy&ano_inicio=1800": ("ano_inicio", "Digite um ano entre 1920 e"),
            "q=galaxy&ano_fim=abc": ("ano_fim", "Digite um ano entre 1920 e"),
            "q=galaxy&ano_inicio=2010&ano_fim=2000": (
                "ano_fim",
                "O ano final não pode ser antes do inicial.",
            ),
        }
        for query, (field, message) in cases.items():
            with self.subTest(query=query):
                response = self.search(query)

                self.urlopen.assert_not_called()
                html = response.content.decode()
                self.assertIn("<title>Erro: Imagens astronômicas - iZone</title>", html)
                self.assertIn(
                    f'<p class="field-error" id="id_{field}_error">{message}', html
                )
                tag = re.search(rf'<input [^>]*id="id_{field}"[^>]*>', html).group()
                self.assertIn('aria-invalid="true"', tag)
                self.assertIn(f"id_{field}_error", tag)
                self.assertIn("autofocus", tag)

    def test_pages_link_to_each_other_and_keep_the_search(self):
        self.answer(nasa_item(), total=30)

        response = self.search("q=nebula&ano_inicio=2000&pagina=2")

        self.assertEqual(self.requested()["page"], "2")
        self.assertContains(response, "30 imagens encontradas. Página 2 de 3.")
        self.assertContains(
            response, f'href="{self.url}?q=nebula&amp;ano_inicio=2000" rel="prev"'
        )
        self.assertContains(
            response,
            f'href="{self.url}?q=nebula&amp;ano_inicio=2000&amp;pagina=3" rel="next"',
        )
        detail = reverse("learning:astronomia_imagem", args=["PIA14417"])
        self.assertContains(
            response, f'href="{detail}?q=nebula&amp;ano_inicio=2000&amp;pagina=2"'
        )

    def test_first_and_last_pages_link_only_inwards(self):
        self.answer(nasa_item(), total=30)

        first = self.search("q=nebula")
        last = self.search("q=nebula&pagina=3")

        self.assertNotContains(first, 'rel="prev"')
        self.assertContains(first, 'rel="next"')
        self.assertContains(last, 'rel="prev"')
        self.assertNotContains(last, 'rel="next"')

    def test_page_number_stays_within_what_the_api_serves(self):
        for value, page in (
            ("abc", "1"),
            ("0", "1"),
            ("99999", str(nasa_images.MAX_PAGE)),
        ):
            with self.subTest(pagina=value):
                self.search(f"q=nebula&pagina={value}")

                self.assertEqual(self.requested()["page"], page)

    def test_page_past_the_last_one_links_back(self):
        self.answer(total=30)

        response = self.search("q=nebula&pagina=5")

        self.assertContains(response, "Esta pesquisa tem 3 páginas.")
        self.assertContains(
            response, f'href="{self.url}?q=nebula&amp;pagina=3" rel="prev"'
        )
        self.assertContains(
            response,
            f'<a href="{self.url}?q=nebula&amp;pagina=3">Ir para a última página</a>',
        )

    def test_no_results_suggest_searching_in_english(self):
        self.answer(total=0)

        response = self.search("q=nebulosa")

        self.assertContains(
            response, "Nenhuma imagem encontrada. A NASA descreve as imagens em inglês"
        )

    def test_unusable_items_are_left_out(self):
        unsafe = nasa_item("UNSAFE", "Unsafe links")
        for link in unsafe["links"]:
            link["href"] = "javascript:alert(1)"
        self.answer(
            nasa_item("VIDEO1", "A video", media_type="video"),
            nasa_item("NOTITLE", ""),
            unsafe,
            nasa_item(),
        )

        response = self.search("q=nebula")

        self.assertNotContains(response, "A video")
        self.assertNotContains(response, "NOTITLE")
        self.assertNotContains(response, "javascript:")
        self.assertContains(response, "Unsafe links")
        self.assertContains(response, "Weighing in on the Dumbbell Nebula")

    def test_api_failures_show_a_message(self):
        failures = {
            "offline": (URLError("no network"), nasa_images.UNAVAILABLE),
            "timeout": (TimeoutError(), nasa_images.UNAVAILABLE),
            "server error": (
                HTTPError("u", 500, "Error", {}, BytesIO(b"")),
                nasa_images.UNAVAILABLE,
            ),
            "refused": (
                HTTPError("u", 400, "Bad Request", {}, BytesIO(b"")),
                nasa_images.REFUSED,
            ),
            "not json": (
                lambda request, timeout: BytesIO(b"<html>"),
                nasa_images.UNAVAILABLE,
            ),
            "no collection": (
                lambda request, timeout: BytesIO(b"[]"),
                nasa_images.UNAVAILABLE,
            ),
        }
        for case, (failure, message) in failures.items():
            with self.subTest(case=case):
                cache.clear()
                self.urlopen.side_effect = failure

                response = self.search("q=nebula")

                self.assertEqual(response.status_code, 502)
                self.assertContains(response, "Pesquisa não concluída", status_code=502)
                self.assertContains(response, message, status_code=502)

    def test_results_are_cached(self):
        self.search("q=nebula")
        self.search("q=nebula")
        self.search("q=galaxy")

        self.assertEqual(self.urlopen.call_count, 2)


class SpaceImageDetailTests(NasaApiMixin, TestCase):
    def detail(self, nasa_id="PIA14417", query=""):
        url = reverse("learning:astronomia_imagem", args=[nasa_id])
        return self.client.get(f"{url}?{query}" if query else url)

    def test_asks_the_nasa_for_the_image(self):
        self.detail()

        self.assertEqual(self.requested(), {"nasa_id": "PIA14417"})

    def test_shows_the_image_marked_as_english(self):
        response = self.detail()

        self.assertContains(
            response,
            "<title>Weighing in on the Dumbbell Nebula - Imagens astronômicas - iZone</title>",
        )
        self.assertContains(
            response,
            '<h1 class="page-title" lang="en">Weighing in on the Dumbbell Nebula</h1>',
            html=True,
        )
        base = "https://images-assets.nasa.gov/image/PIA14417/PIA14417"
        self.assertContains(
            response,
            f'<img src="{base}~medium.jpg" srcset="{base}~small.jpg 640w, {base}~medium.jpg 1280w" '
            'sizes="(min-width: 80rem) 72rem, 100vw" width="1280" height="640" '
            'alt="Weighing in on the Dumbbell Nebula" lang="en">',
            html=True,
        )
        self.assertContains(
            response, "<figcaption>Crédito: NASA/JPL-Caltech</figcaption>", html=True
        )
        self.assertContains(
            response,
            f'<a href="{base}~orig.jpg">Abrir a imagem em tamanho original</a>',
            html=True,
        )

    def test_description_is_plain_text_in_english(self):
        response = self.detail()

        self.assertContains(
            response, '<h2 id="descricao">Descrição da imagem</h2>', html=True
        )
        self.assertContains(
            response,
            '<div class="space-description" lang="en"><p>The Dumbbell nebula, also known as '
            '"Messier 27", pumps out infrared light.</p></div>',
            html=True,
        )

    def test_shows_the_facts_and_the_source(self):
        response = self.detail()

        self.assertContains(response, "<dt>Data</dt><dd>10/08/2011</dd>", html=True)
        self.assertContains(
            response,
            "<dt>Centro da NASA</dt><dd>Jet Propulsion Laboratory (JPL)</dd>",
            html=True,
        )
        self.assertContains(response, 'href="https://images.nasa.gov/details/PIA14417"')

    def test_keywords_search_for_themselves_once_each(self):
        response = self.detail()

        search = reverse("learning:astronomia")
        self.assertContains(
            response,
            f'<a class="btn btn-outline" href="{search}?q=Spitzer%20Space%20Telescope" lang="en">Spitzer Space Telescope</a>',
            html=True,
        )
        self.assertContains(response, f'href="{search}?q=Nebula"', count=1)
        self.assertNotContains(response, f'href="{search}?q=nebula"')

    def test_back_link_returns_to_the_results(self):
        search = reverse("learning:astronomia")

        from_results = self.detail(query="q=nebula&ano_fim=2010&pagina=2")
        direct = self.detail()

        self.assertContains(
            from_results,
            f'<a href="{search}?q=nebula&amp;ano_fim=2010&amp;pagina=2">Voltar aos resultados</a>',
            html=True,
        )
        self.assertContains(
            direct, f'<a href="{search}">Pesquisar imagens astronômicas</a>', html=True
        )

    def test_image_without_sized_versions_uses_the_preview(self):
        item = nasa_item()
        item["links"] = [link for link in item["links"] if link["rel"] != "alternate"]
        self.answer(item)

        response = self.detail()

        self.assertContains(
            response,
            '<img src="https://images-assets.nasa.gov/image/PIA14417/PIA14417~thumb.jpg" '
            'alt="Weighing in on the Dumbbell Nebula" lang="en">',
            html=True,
        )

    def test_unknown_image_is_not_found(self):
        for items in ((), (nasa_item("PIA00001"),), (nasa_item(media_type="video"),)):
            with self.subTest(items=len(items)):
                cache.clear()
                self.answer(*items)

                response = self.detail()

                self.assertContains(response, "Imagem não encontrada", status_code=404)

    def test_api_failure_shows_a_message(self):
        self.urlopen.side_effect = URLError("no network")

        response = self.detail()

        self.assertContains(response, "Imagem indisponível", status_code=502)
        self.assertContains(response, nasa_images.UNAVAILABLE, status_code=502)
