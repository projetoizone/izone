from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .helpers import PASSWORD

User = get_user_model()


class PublicPagesTests(TestCase):
    pages = (
        ("learning:home", "learning/home.html"),
        ("learning:cursos", "learning/cursos.html"),
        ("learning:tutoriais", "learning/tutoriais.html"),
        ("learning:comunidade", "learning/comunidade.html"),
        ("learning:acessibilidade", "learning/acessibilidade.html"),
        ("learning:sobre", "learning/sobre.html"),
        ("learning:privacidade", "learning/privacidade.html"),
        ("learning:busca", "learning/busca.html"),
        ("learning:astronomia", "learning/astronomia.html"),
        ("learning:wikipedia", "learning/wikipedia.html"),
        ("learning:dictionary", "learning/dictionary.html"),
    )

    def test_pages_render(self):
        for name, template in self.pages:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))

                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template)


class MeuPerfilViewTests(TestCase):
    url = reverse("learning:meuperfil")

    def test_anonymous_user_is_sent_to_login(self):
        response = self.client.get(self.url)

        self.assertRedirects(response, f"{reverse('accounts:login')}?next={self.url}")

    def test_login_returns_to_the_profile(self):
        User.objects.create_user(username="ana", password=PASSWORD)

        response = self.client.post(
            f"{reverse('accounts:login')}?next={self.url}",
            {"username": "ana", "password": PASSWORD},
        )

        self.assertRedirects(response, self.url)

    def test_logged_in_user_sees_the_profile(self):
        user = User.objects.create_user(username="ana", password=PASSWORD)
        self.client.force_login(user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "learning/meuperfil.html")

    def test_logged_in_user_sees_spelling_progress_in_profile(self):
        from apps.spelling.models import SpellingProgress

        user = User.objects.create_user(username="ana", password=PASSWORD)
        SpellingProgress.objects.create(user=user, total_score=45, best_streak=4)
        self.client.force_login(user)

        response = self.client.get(self.url)

        self.assertContains(response, "45 pontos")
        self.assertContains(response, "Progresso no Soletrando e Braille")

class InstitutionalAndSearchPagesTests(TestCase):
    def test_root_redirects_to_home(self):
        response = self.client.get("/")

        self.assertRedirects(response, reverse("learning:home"))

    def test_footer_links_point_to_real_pages(self):
        response = self.client.get(reverse("learning:home"))

        for name in ("learning:sobre", "learning:acessibilidade", "learning:privacidade"):
            with self.subTest(page=name):
                self.assertContains(response, f'href="{reverse(name)}"')

        self.assertNotContains(response, "Todos os direitos reservados")

    def test_search_filters_available_resources_and_links_to_apis(self):
        response = self.client.get(reverse("learning:busca"), {"q": "nasa"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Astronomia (Acervo NASA)")
        self.assertContains(
            response, f'href="{reverse("learning:wikipedia")}?q=nasa"'
        )
        self.assertContains(
            response, f'href="{reverse("learning:astronomia")}?q=nasa"'
        )


class NavigationAndCatalogTests(TestCase):
    def test_active_pages_do_not_link_to_static_prototype_files(self):
        broken_targets = (
            "curso-detalhe.html",
            "tutorial-detalhe.html",
            "topico.html",
            "busca.html",
            "sobrenos.html",
            "contato.html",
            "termosdeuso.html",
            "politica_privacidade.html",
            ".pdf",
        )
        self.client.force_login(User.objects.create_user(username="ana", password=PASSWORD))
        for name in (
            "learning:home",
            "learning:cursos",
            "learning:tutoriais",
            "learning:comunidade",
            "learning:meuperfil",
        ):
            html = self.client.get(reverse(name)).content.decode()
            for target in broken_targets:
                with self.subTest(page=name, target=target):
                    self.assertNotIn(target, html)

    def test_courses_filter_can_show_only_available_courses(self):
        response = self.client.get(reverse("learning:cursos"), {"disponiveis": "1"})

        self.assertContains(response, "Astronomia")
        self.assertNotContains(response, "Em desenvolvimento")
        self.assertNotContains(response, "Ciência de Dados")

    def test_tutorials_filter_by_topic(self):
        response = self.client.get(reverse("learning:tutoriais"), {"tema": "idiomas"})

        self.assertContains(response, "Leitura em voz alta integrada")
        self.assertNotContains(response, "Teclas de atalho essenciais")


class HomeAccessibilitySymbolTests(TestCase):
    def test_symbol_is_described_and_left_out_of_the_tab_order(self):
        html = self.client.get(reverse("learning:home")).content.decode()

        # the screen reader reads the title as the image's name; the symbol is not a control,
        # so it must not be a Tab stop
        self.assertRegex(
            html,
            r'<svg class="hero-symbol"[^>]*role="img"[^>]*aria-labelledby="hero-symbol-title"',
        )
        self.assertRegex(html, r'<title id="hero-symbol-title">Símbolo de acessibilidade: [^<]+</title>')
        self.assertNotRegex(html, r'<svg class="hero-symbol"[^>]*tabindex')

    def test_symbol_takes_the_theme_text_color(self):
        html = self.client.get(reverse("learning:home")).content.decode()
        symbol = html[html.index('<svg class="hero-symbol"') : html.index("</svg>")]

        # no fixed colors: every shape uses currentColor, so it follows the six themes
        self.assertNotRegex(symbol, r'(fill|stroke)="#')
        self.assertIn('stroke="currentColor"', symbol)

    def test_template_comment_does_not_show_on_the_page(self):
        # {# #} only works on one line; a longer note must use {% comment %}
        response = self.client.get(reverse("learning:home"))

        self.assertNotContains(response, "{#")
