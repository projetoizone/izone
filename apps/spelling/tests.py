import json
from unittest.mock import Mock, patch

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.core.cache import cache

from . import dicionario_aberto, word_bank
from .models import MasteredWord, SpellingProgress

User = get_user_model()


class GameViewTests(TestCase):
    def test_game_page_renders(self):
        response = self.client.get(reverse("spelling:game"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "spelling/index.html")

    def test_game_page_uses_the_shared_layout(self):
        response = self.client.get(reverse("spelling:game"))

        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, 'data-action="theme"')
        self.assertContains(response, "js/game.js")

    def test_braille_display_label_is_announced(self):
        response = self.client.get(reverse("spelling:game"))

        # aria-label is ignored on a plain div; the group role makes it announced
        self.assertRegex(
            response.content.decode(),
            r'id="braille-display"[^>]*role="group"[^>]*aria-label="[^"]+"',
        )

    def test_game_page_follows_the_site_layout(self):
        html = self.client.get(reverse("spelling:game")).content.decode()

        self.assertIn('<h1 class="page-title">', html)
        self.assertIn('class="lede"', html)
        self.assertIn('<div class="field">', html)
        self.assertRegex(html, r'id="next-round"[^>]*class="btn btn-primary"')
        # the game speaks through the accessibility bar, with the site speed; no voice picker of its own
        self.assertNotIn('id="voice-select"', html)
        self.assertIn('data-challenge-url="/spelling/api/desafio"', html)
        self.assertIn('data-progress-url="/spelling/api/progresso"', html)
        self.assertIn('id="game-mode"', html)
        self.assertIn('id="word-level"', html)
        self.assertIn('id="scoring-mode"', html)

    def test_courses_page_links_to_the_game(self):
        response = self.client.get(reverse("learning:cursos"))

        self.assertContains(response, f'href="{reverse("spelling:game")}"')

    def test_authenticated_user_receives_initial_progress_json(self):
        user = User.objects.create_user(username="bia", password="Password123!")
        progress = SpellingProgress.objects.create(user=user, total_score=35, best_streak=3)
        MasteredWord.objects.create(progress=progress, word="café", level="medio")
        self.client.force_login(user)

        response = self.client.get(reverse("spelling:game"))

        self.assertContains(response, 'id="initial-progress"')
        self.assertContains(response, '"total_score": 35')
        self.assertContains(response, '"caf\\u00e9"')


class WordBankTests(TestCase):
    def test_all_curated_words_are_playable_in_braille(self):
        for level, words in word_bank.CURATED_WORDS.items():
            for word in words:
                with self.subTest(level=level, word=word):
                    self.assertIsNotNone(dicionario_aberto.PLAYABLE.fullmatch(word))

    def test_normalize_level_falls_back_to_default(self):
        self.assertEqual(word_bank.normalize_level("medio"), "medio")
        self.assertEqual(word_bank.normalize_level("inexistente"), word_bank.DEFAULT_LEVEL)
        self.assertEqual(word_bank.normalize_level(None), word_bank.DEFAULT_LEVEL)

    def test_pick_word_avoids_excluded_until_pool_exhausted(self):
        pool = word_bank.CURATED_WORDS["facil"]
        picked = word_bank.pick_word("facil", exclude=pool[:-1])
        self.assertEqual(picked, pool[-1])

        fallback = word_bank.pick_word("facil", exclude=pool)
        self.assertIn(fallback, pool)


ENTRY_XML = (
    '<entry id="casa"><form><orth>Casa</orth></form><sense><def>\n'
    "Edifício para habitação: _uma casa moderna_.\n</def></sense></entry>"
)


def api_response(data, status=200):
    response = Mock(status_code=status)
    response.json.return_value = data
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(str(status))
    return response


def dicionario_aberto_api(*words):
    """Fakes the API: /random gives each word in turn and /word/<w> gives its entry."""
    queue = list(words)

    def get(url, timeout):
        if url.endswith("/random"):
            return api_response({"word": queue.pop(0)})
        return api_response([{"word": "casa", "xml": ENTRY_XML}])

    return get


@patch("apps.spelling.dicionario_aberto.requests.get")
class ChallengeApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_returns_a_word_with_its_definition(self, get):
        get.side_effect = dicionario_aberto_api("casa")

        response = self.client.get(reverse("spelling:challenge"), {"nivel": "aleatorio"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "word": "casa",
                "definition": "Edifício para habitação: uma casa moderna.",
                "example": "",
                "level": "aleatorio",
            },
        )

    def test_skips_words_the_braille_table_cannot_show(self, get):
        get.side_effect = dicionario_aberto_api("naïve", "pé", "guarda-chuva", "casa")

        response = self.client.get(reverse("spelling:challenge"), {"nivel": "aleatorio"})

        self.assertEqual(response.json()["word"], "casa")

    def test_gives_up_after_a_few_words(self, get):
        get.side_effect = dicionario_aberto_api(*["naïve"] * 8)

        response = self.client.get(reverse("spelling:challenge"), {"nivel": "aleatorio"})

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["error"], dicionario_aberto.NO_WORD)

    def test_reports_when_the_api_is_down(self, get):
        get.side_effect = requests.Timeout()

        response = self.client.get(reverse("spelling:challenge"))

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["error"], dicionario_aberto.UNAVAILABLE)

    def test_reports_an_unexpected_answer(self, get):
        get.return_value = api_response({"wid": 1})

        response = self.client.get(reverse("spelling:challenge"), {"nivel": "aleatorio"})

        self.assertEqual(response.status_code, 502)

    def test_word_without_definition(self, get):
        def api(url, timeout):
            if url.endswith("/random"):
                return api_response({"word": "casa"})
            return api_response([{"xml": "<entry><broken"}])

        get.side_effect = api

        response = self.client.get(reverse("spelling:challenge"), {"nivel": "aleatorio"})

        self.assertEqual(response.json()["definition"], dicionario_aberto.NO_DEFINITION)

    def test_only_answers_get(self, get):
        response = self.client.post(reverse("spelling:challenge"))

        self.assertEqual(response.status_code, 405)

    def test_curated_level_returns_definition_without_calling_random(self, get):
        get.return_value = api_response([{"xml": ENTRY_XML}])

        response = self.client.get(reverse("spelling:challenge"), {"nivel": "facil"})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn(payload["word"], word_bank.CURATED_WORDS["facil"])
        self.assertEqual(payload["level"], "facil")
        self.assertEqual(payload["definition"], "Edifício para habitação: uma casa moderna.")
        self.assertFalse(get.call_args.args[0].endswith("/random"))

    def test_definition_lookup_uses_cache(self, get):
        get.return_value = api_response([{"xml": ENTRY_XML}])

        first = dicionario_aberto.definition("casa")
        second = dicionario_aberto.definition("casa")

        self.assertEqual(first, second)
        self.assertEqual(get.call_count, 1)


class BrailleCellTests(TestCase):
    def test_dots_fill_the_cell_column_by_column(self):
        # game.js adds dots 1 to 6 in order; in Braille 1-2-3 are the left column, 4-5-6 the right
        css = (settings.BASE_DIR / "public" / "css" / "braille.css").read_text()

        self.assertRegex(css, r"\.braille-cell\s*\{[^}]*grid-auto-flow:\s*column")


class ProgressApiTests(TestCase):
    url = reverse("spelling:progress")

    def setUp(self):
        self.user = User.objects.create_user(username="leo", password="Password123!")

    def test_anonymous_requests_return_401(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        response = self.client.post(
            self.url,
            data=json.dumps({"points": 10, "session_score": 10, "streak": 1, "word": "casa"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_get_creates_and_returns_progress(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_score"], 0)
        self.assertTrue(SpellingProgress.objects.filter(user=self.user).exists())

    def test_post_records_solve_and_updates_mastered_words(self):
        self.client.force_login(self.user)

        first = self.client.post(
            self.url,
            data=json.dumps(
                {
                    "points": 15,
                    "session_score": 15,
                    "streak": 1,
                    "mode": "braille-reading",
                    "level": "facil",
                    "word": "Casa",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(first.status_code, 200)
        data = first.json()
        self.assertEqual(data["total_score"], 15)
        self.assertEqual(data["braille_words_solved"], 1)
        self.assertEqual(data["mastered_count"], 1)

        second = self.client.post(
            self.url,
            data=json.dumps(
                {
                    "points": 12,
                    "session_score": 27,
                    "streak": 2,
                    "mode": "spelling",
                    "level": "facil",
                    "word": "casa",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(second.status_code, 200)
        data2 = second.json()
        self.assertEqual(data2["total_score"], 27)
        self.assertEqual(data2["best_session_score"], 27)
        self.assertEqual(data2["best_streak"], 2)
        self.assertEqual(data2["words_solved"], 2)
        self.assertEqual(data2["mastered_count"], 1)
        self.assertEqual(MasteredWord.objects.get(word="casa").times_solved, 2)

    def test_post_rejects_invalid_payloads(self):
        self.client.force_login(self.user)

        invalid_bodies = [
            "{bad json",
            json.dumps(["not-a-dict"]),
            json.dumps({"points": True, "session_score": 10, "streak": 1, "word": "casa"}),
            json.dumps({"points": 999, "session_score": 10, "streak": 1, "word": "casa"}),
            json.dumps({"points": -1, "session_score": 10, "streak": 1, "word": "casa"}),
            json.dumps({"points": 10, "session_score": 10, "streak": 1, "mode": "invalido", "word": "casa"}),
            json.dumps({"points": 10, "session_score": 10, "streak": 1, "mode": "spelling", "word": ""}),
        ]

        for body in invalid_bodies:
            with self.subTest(body=body):
                res = self.client.post(self.url, data=body, content_type="application/json")
                self.assertEqual(res.status_code, 400)
