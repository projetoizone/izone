import itertools
import re
from html.parser import HTMLParser
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from apps.accounts.enums import Contrast, Theme

from .helpers import (
    PAGES,
    PASSWORD,
    URLOPEN,
    WIKI_URLOPEN,
    nasa_api,
    nasa_item,
    wiki_api,
    wiki_article,
    wiki_image,
    wiki_result,
)

User = get_user_model()
STYLE_CSS = settings.BASE_DIR / "public" / "css" / "style.css"


class SkipLinkTests(TestCase):
    def test_every_page_can_skip_to_the_main_content(self):
        user = User.objects.create_user(username="ana", password=PASSWORD)
        for name in PAGES:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))

                self.assertContains(response, 'href="#conteudo-principal"')
                self.assertContains(response, '<main id="conteudo-principal"')

        self.client.force_login(user)
        response = self.client.get(reverse("learning:meuperfil"))
        self.assertContains(response, 'href="#conteudo-principal"')
        self.assertContains(response, '<main id="conteudo-principal"')


class AcessibilidadeViewTests(TestCase):
    url = reverse("learning:acessibilidade")

    def test_footer_links_to_the_page(self):
        response = self.client.get(reverse("learning:home"))

        self.assertContains(
            response, f'<a href="{self.url}">Acessibilidade</a>', html=True
        )

    def test_footer_marks_the_current_page(self):
        response = self.client.get(self.url)

        self.assertContains(
            response,
            f'<a href="{self.url}" aria-current="page">Acessibilidade</a>',
            html=True,
        )

    def test_links_inside_the_page_point_to_existing_sections(self):
        html = self.client.get(self.url).content.decode()

        targets = re.findall(r'href="#([^"]+)"', html)
        self.assertGreater(len(targets), 1)
        for target in targets:
            with self.subTest(target=target):
                self.assertIn(f'id="{target}"', html)


class SymbolsReadAloud(HTMLParser):
    """Collects emoji and symbols that a screen reader would read out by name."""

    SYMBOLS = re.compile(
        "[\U0001f300-\U0001faff\u2600-\u27bf\u2b00-\u2bff"
        "\u25a0-\u25ff\u2190-\u21ff\u2300-\u23ff]"
    )
    VOID = frozenset(
        {"area", "br", "col", "embed", "hr", "img", "input", "link", "meta", "wbr"}
    )

    def __init__(self):
        super().__init__()
        self.stack = []
        self.found = []

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        attrs = dict(attrs)
        silenced = (
            attrs.get("aria-hidden") == "true"
            or (tag in ("a", "button") and bool(attrs.get("aria-label")))
            or tag in ("script", "style")
        )
        self.stack.append((tag, silenced))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if self.SYMBOLS.search(data) and not any(s for _, s in self.stack):
            self.found.append(data.strip())


class DecorativeSymbolsTests(TestCase):
    def assertNoSymbolsReadAloud(self, response):
        parser = SymbolsReadAloud()
        parser.feed(response.content.decode())
        self.assertEqual(parser.found, [])

    def test_symbols_are_hidden_from_screen_readers(self):
        for name in PAGES:
            with self.subTest(page=name):
                self.assertNoSymbolsReadAloud(self.client.get(reverse(name)))

        self.client.force_login(User.objects.create_user(username="ana"))
        self.assertNoSymbolsReadAloud(self.client.get(reverse("learning:meuperfil")))

    def test_tutorial_durations_have_a_spoken_label(self):
        response = self.client.get(reverse("learning:tutoriais"))

        self.assertContains(response, '<span class="sr-only">Duração:</span>', count=4)


def strip_tags(html):
    html = re.sub(
        r'<(\w+)[^>]*aria-hidden="true"[^>]*>.*?</\1>', "", html, flags=re.DOTALL
    )
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


class ScreenReaderStructureTests(TestCase):
    def pages(self):
        for name in PAGES:
            yield name, self.client.get(reverse(name)).content.decode()
        cache.clear()
        with patch(
            URLOPEN,
            side_effect=nasa_api(
                nasa_item(), nasa_item("PIA04216", "Ant Nebula"), total=30
            ),
        ):
            url = reverse("learning:astronomia")
            yield (
                "astronomy results",
                self.client.get(url + "?q=nebula&pagina=2").content.decode(),
            )
            url = reverse("learning:astronomia_imagem", args=["PIA14417"])
            yield "astronomy image", self.client.get(url + "?q=nebula").content.decode()
        cache.clear()
        with patch(
            WIKI_URLOPEN,
            side_effect=wiki_api(
                wiki_result(),
                wiki_result("Clorofila", index=2),
                total=30,
                suggestion="fotossíntese",
                article=wiki_article(),
                image=wiki_image(),
            ),
        ):
            url = reverse("learning:wikipedia")
            yield (
                "wikipedia results",
                self.client.get(url + "?q=fotosintese&pagina=2").content.decode(),
            )
            url = reverse("learning:wikipedia_artigo", args=["Fotossíntese"])
            yield "wikipedia article", self.client.get(url + "?q=x").content.decode()
        self.client.force_login(User.objects.create_user(username="ana"))
        yield (
            "learning:meuperfil",
            self.client.get(reverse("learning:meuperfil")).content.decode(),
        )

    def test_every_page_has_one_h1_and_no_skipped_heading_levels(self):
        for name, html in self.pages():
            with self.subTest(page=name):
                levels = [int(level) for level in re.findall(r"<h([1-6])\b", html)]

                self.assertEqual(levels.count(1), 1)
                self.assertEqual(levels[0], 1)
                for previous, level in itertools.pairwise(levels):
                    self.assertLessEqual(level, previous + 1)

    def test_accessible_names_start_with_the_visible_text(self):
        pattern = r'<(a|button)\b([^>]*\baria-label="([^"]+)"[^>]*)>(.*?)</\1>'
        for name, html in self.pages():
            for _, _, label, content in re.findall(pattern, html, flags=re.DOTALL):
                visible = strip_tags(content)
                if re.search(r"\w", visible):
                    with self.subTest(page=name, visible=visible):
                        self.assertTrue(
                            label.lower().startswith(visible.lower()), label
                        )

    def test_links_in_the_main_content_have_distinct_names(self):
        for name, html in self.pages():
            with self.subTest(page=name):
                main = html[html.index("<main") : html.index("</main>")]
                names = [
                    strip_tags(link)
                    for link in re.findall(r"<a\b.*?</a>", main, flags=re.DOTALL)
                ]

                repeated = {n for n in names if names.count(n) > 1}
                self.assertEqual(repeated, set())

    def test_the_community_sidebar_is_named_by_its_heading(self):
        html = self.client.get(reverse("learning:comunidade")).content.decode()

        self.assertRegex(html, r'<aside\b[^>]*aria-labelledby="populares-h"')
        self.assertIn('id="populares-h"', html)


class ReadAloudSpeedTests(TestCase):
    def test_profile_slider_uses_the_same_speeds_as_the_accessibility_bar(self):
        self.client.force_login(User.objects.create_user(username="ana"))

        response = self.client.get(reverse("learning:meuperfil"))

        self.assertContains(
            response,
            'type="range" id="pref-velocidade" name="velocidade" min="0.5" max="2" '
            'step="0.25" value="1" aria-valuetext="1x"',
        )
        self.assertContains(response, 'id="pref-velocidade-valor" aria-hidden="true"')

    def test_accessibility_page_documents_the_speed_control(self):
        response = self.client.get(reverse("learning:acessibilidade"))

        self.assertContains(response, '<th scope="row">Velocidade</th>')


def css_themes():
    """The custom properties of each theme in style.css, with var() resolved."""
    css = STYLE_CSS.read_text()
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    blocks = {
        selector.strip(): dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", body))
        for selector, body in re.findall(
            r"^(:root[^{]*)\{([^}]*)\}", css, flags=re.MULTILINE
        )
    }
    light, high = ':root[data-theme="light"]', ':root[data-contrast="high"]'
    layers = {
        "dark": (":root",),
        "light": (":root", light),
        "high contrast": (":root", high),
        "light high contrast": (":root", light, high, light + '[data-contrast="high"]'),
        "yellow": (":root", ':root[data-theme="yellow"]'),
        "sepia": (":root", ':root[data-theme="sepia"]'),
    }
    themes = {}
    for theme, selectors in layers.items():
        props = {}
        for selector in selectors:
            props.update(blocks[selector])
        for name, value in props.items():
            while value.startswith("var("):
                value = props[value[4:-1]]
            props[name] = value
        themes[theme] = props
    return themes


def contrast(color, other):
    def luminance(hex_color):
        channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = (
            c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
            for c in channels
        )
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    lighter, darker = sorted((luminance(color), luminance(other)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


class ReadAloudHighlightTests(TestCase):
    def test_highlight_is_readable_and_stands_out_in_every_theme(self):
        for theme, props in css_themes().items():
            with self.subTest(theme=theme):
                self.assertGreaterEqual(
                    contrast(props["--reading-text"], props["--reading-bg"]), 4.5
                )
                self.assertGreaterEqual(
                    contrast(props["--reading-bg"], props["--bg"]), 3
                )

    def test_script_and_stylesheet_use_the_same_highlights(self):
        css = STYLE_CSS.read_text()
        js = (settings.BASE_DIR / "public" / "js" / "accessibility.js").read_text()

        self.assertRegex(
            css,
            r"::highlight\(tts-sentence\) \{ background-color: var\(--reading-bg\); "
            r"color: var\(--reading-text\);",
        )
        for name in ("tts-sentence", "tts-word"):
            with self.subTest(highlight=name):
                self.assertIn(f"::highlight({name})", css)
                self.assertIn(f'highlight("{name}"', js)

    def test_accessibility_page_documents_the_highlight(self):
        response = self.client.get(reverse("learning:acessibilidade"))

        self.assertContains(
            response, "A frase que está sendo lida fica destacada na tela"
        )


class MainMenuTests(TestCase):
    def test_every_page_shows_the_main_menu(self):
        for name in PAGES:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))

                self.assertContains(response, '<nav class="main-nav" aria-label="Principal">')


class ThemeSelectorTests(TestCase):
    option = re.compile(
        r'<option value="([^"]+)" data-set-theme="([^"]+)" '
        r'data-set-contrast="([^"]+)">([^<]+)</option>'
    )

    def options(self):
        html = self.client.get(reverse("learning:home")).content.decode()
        return self.option.findall(html)

    def test_every_page_has_a_labelled_theme_list(self):
        for name in PAGES:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))

                self.assertContains(response, '<label class="sr-only" for="a11y-tema">Tema</label>')
                self.assertContains(
                    response, '<select id="a11y-tema" data-action="theme">'
                )
                self.assertNotContains(response, 'data-action="toggle-contrast"')
                self.assertNotContains(response, 'data-action="toggle-theme"')

    def test_offers_six_themes_that_can_be_saved(self):
        options = self.options()

        self.assertEqual(len(options), 6)
        self.assertEqual(
            len({(theme, contrast_val) for _, theme, contrast_val, _ in options}), 6
        )
        for value, theme, contrast_val, label in options:
            with self.subTest(option=label):
                self.assertIn(theme, Theme.values)
                self.assertIn(contrast_val, Contrast.values)

    def test_every_theme_has_colours(self):
        css = STYLE_CSS.read_text()

        for _, theme, contrast_val, label in self.options():
            with self.subTest(option=label):
                selector = ":root"
                if theme != "dark":
                    selector += f'[data-theme="{theme}"]'
                if contrast_val == "high":
                    selector += '[data-contrast="high"]'
                self.assertIn(selector + " {", css)

    def test_colours_meet_wcag_contrast_in_every_theme(self):
        text = [
            ("--text", bg)
            for bg in ("--bg", "--bg-elevated", "--bg-input", "--surface-2")
        ]
        text += [
            (fg, bg)
            for fg in ("--text-muted", "--link", "--danger")
            for bg in ("--bg", "--bg-elevated")
        ]
        text += [("--accent-ink", "--accent")]
        ui = [("--border", bg) for bg in ("--bg", "--bg-elevated", "--bg-input")]
        ui += [("--focus-ring", bg) for bg in ("--bg", "--bg-elevated")]
        # the bar under the current menu item and the progress bars
        ui += [("--indicator", bg) for bg in ("--bg", "--bg-elevated")]

        for theme, props in css_themes().items():
            for pairs, minimum in ((text, 4.5), (ui, 3)):
                for fg, bg in pairs:
                    with self.subTest(theme=theme, colours=f"{fg} on {bg}"):
                        self.assertGreaterEqual(contrast(props[fg], props[bg]), minimum)

    def test_links_in_text_are_underlined(self):
        self.assertRegex(
            STYLE_CSS.read_text(),
            r"main a:not\(\.btn, \.card\), \.site-footer a \{ text-decoration: underline;",
        )

    def test_accessibility_page_describes_every_theme(self):
        response = self.client.get(reverse("learning:acessibilidade"))

        for _, _, _, label in self.options():
            with self.subTest(option=label):
                self.assertContains(response, f"<strong>{label}:</strong>")


class PrototypePagesTests(TestCase):
    def test_accessibility_script_handles_every_button_of_the_static_pages(self):
        js = (settings.BASE_DIR / "public" / "js" / "accessibility.js").read_text()
        pages = sorted((settings.BASE_DIR / "prototype" / "views").glob("*.html"))

        self.assertTrue(pages)
        for page in pages:
            html = page.read_text()
            self.assertIn("public/js/accessibility.js", html)
            for action in set(re.findall(r'data-action="([^"]+)"', html)):
                with self.subTest(page=page.name, action=action):
                    self.assertIn(f"""'[data-action="{action}"]'""", js)


class ZoomTests(TestCase):
    def test_accessibility_page_explains_browser_zoom(self):
        response = self.client.get(reverse("learning:acessibilidade"))

        self.assertContains(response, "<kbd>Ctrl</kbd> + <kbd>+</kbd> aumenta")

    def test_layouts_with_a_sidebar_can_stack(self):
        for name in ("learning:cursos", "learning:comunidade"):
            with self.subTest(page=name):
                html = self.client.get(reverse(name)).content.decode()

                self.assertIn('class="with-sidebar"', html)
                self.assertNotIn("grid-template-columns", html)


class ReadAloudLanguageTests(TestCase):
    def test_each_passage_is_read_in_its_own_language(self):
        js = (settings.BASE_DIR / "public" / "js" / "accessibility.js").read_text()

        self.assertIn('closest("[lang]")', js)
        self.assertNotIn('current.lang = "pt-BR"', js)

    def test_accessibility_page_documents_it(self):
        response = self.client.get(reverse("learning:acessibilidade"))

        self.assertContains(response, "Trechos em inglês")
        self.assertContains(response, "As imagens têm texto alternativo.")


class SpeedFieldLabelTests(TestCase):
    def test_speed_list_is_labelled_like_the_theme_list(self):
        # G162: the label comes right before the list and points to it with for/id,
        # instead of wrapping it (WCAG 1.3.1 and 3.3.2)
        js = (settings.BASE_DIR / "public" / "js" / "accessibility.js").read_text()

        self.assertIn('speedLabel.htmlFor = "a11y-velocidade";', js)
        self.assertIn('speedSelect.id = "a11y-velocidade";', js)
        self.assertIn("speedField.append(speedLabel, speedSelect);", js)
        self.assertNotIn('document.createElement("label");\n    speedLabel.className = "a11y-field"', js)


class SearchFieldLabelTests(TestCase):
    def test_search_label_comes_right_before_the_field(self):
        # G162 (WCAG 1.3.1 and 3.3.2): nothing between the label and the field it names
        html = self.client.get(reverse("learning:home")).content.decode()

        self.assertRegex(
            html,
            r'<label class="sr-only" for="busca">[^<]*</label>\s*<input\s+type="search"\s+id="busca"',
        )
