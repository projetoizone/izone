from unittest.mock import patch

from curl_cffi import requests
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from apps.learning import dictionary

from .helpers import dictionary_response


class DictionaryPageTests(TestCase):
    url = reverse("learning:dictionary")

    def test_courses_page_links_to_the_dictionary(self):
        response = self.client.get(reverse("learning:cursos"))

        self.assertContains(response, f'href="{self.url}"')

    def test_page_exposes_api_endpoint_and_english_word_container(self):
        response = self.client.get(self.url)

        self.assertContains(
            response, f'data-definition-url="{reverse("learning:get_definition")}"'
        )
        self.assertContains(
            response, 'id="displayWord" class="dictionary-word" lang="en"'
        )


@patch("apps.learning.dictionary.requests.get")
class DictionaryApiTests(TestCase):
    url = reverse("learning:get_definition")

    def setUp(self):
        cache.clear()

    def sample_payload(self):
        return [
            {
                "word": "accessibility",
                "phonetics": [
                    {
                        "text": "/əkˌsɛs.əˈbɪl.ɪ.ti/",
                        "audio": "https://example.com/audio.mp3",
                    },
                    {"text": "", "audio": ""},
                ],
                "meanings": [
                    {
                        "partOfSpeech": "noun",
                        "synonyms": ["availability"],
                        "antonyms": ["inaccessibility"],
                        "definitions": [
                            {
                                "definition": "The quality of being easily reached or used.",
                                "example": "Web accessibility helps everyone.",
                                "synonyms": [],
                                "antonyms": [],
                            }
                        ],
                    }
                ],
                "license": {
                    "name": "CC BY-SA 3.0",
                    "url": "https://creativecommons.org/licenses/by-sa/3.0",
                },
                "sourceUrls": ["https://en.wiktionary.org/wiki/accessibility"],
            }
        ]

    def test_missing_word_returns_400(self, get):
        response = self.client.get(self.url, {"word": "   "})

        get.assert_not_called()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], dictionary.MISSING_WORD)

    def test_returns_formatted_definition(self, get):
        get.return_value = dictionary_response(self.sample_payload())

        response = self.client.get(self.url, {"word": "accessibility"})

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["word"], "accessibility")
        self.assertEqual(len(body["phonetics"]), 1)
        self.assertEqual(body["meanings"][0]["part_of_speech"], "noun")
        self.assertEqual(
            body["meanings"][0]["definitions"][0]["definition"],
            "The quality of being easily reached or used.",
        )

    def test_results_are_cached(self, get):
        get.return_value = dictionary_response(self.sample_payload())

        self.client.get(self.url, {"word": "Accessibility"})
        self.client.get(self.url, {"word": "accessibility"})

        self.assertEqual(get.call_count, 1)

    def test_not_found_returns_404(self, get):
        get.return_value = dictionary_response({}, status=404)

        response = self.client.get(self.url, {"word": "xqzjwv"})

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"], dictionary.NOT_FOUND)

    def test_timeout_returns_504(self, get):
        get.side_effect = requests.exceptions.Timeout("Connection timed out")

        response = self.client.get(self.url, {"word": "accessibility"})

        self.assertEqual(response.status_code, 504)
        self.assertEqual(response.json()["error"], dictionary.TIMEOUT_ERROR)

    def test_request_error_returns_502(self, get):
        get.side_effect = requests.exceptions.RequestException("network error")

        response = self.client.get(self.url, {"word": "accessibility"})

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["error"], dictionary.UNAVAILABLE)

    def test_unexpected_payload_returns_502(self, get):
        get.return_value = dictionary_response({"unexpected": True})

        response = self.client.get(self.url, {"word": "accessibility"})

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["error"], dictionary.UNEXPECTED_RESPONSE)

    def test_only_accepts_get(self, get):
        response = self.client.post(self.url, {"word": "accessibility"})

        self.assertEqual(response.status_code, 405)
