"""
Consulta a Free Dictionary API (https://api.dictionaryapi.dev) para definições em inglês.

Cada resposta válida fica em cache por uma hora para evitar chamadas repetidas
para a mesma palavra.
"""

import hashlib
from urllib.parse import quote

from curl_cffi import requests
from django.core.cache import cache

API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
TIMEOUT = 10  # segundos
CACHE_SECONDS = 60 * 60

MISSING_WORD = "Digite uma palavra para pesquisar."
NOT_FOUND = "Palavra não encontrada."
TIMEOUT_ERROR = "A consulta ao dicionário demorou demais. Tente novamente."
UNAVAILABLE = "Não foi possível acessar o serviço de dicionário."
UNEXPECTED_RESPONSE = "O serviço retornou uma resposta em formato inesperado."


class DictionaryError(Exception):
    """Falha na consulta ao dicionário, com status HTTP adequado para a resposta."""

    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def lookup(word):
    """Consulta a definição de uma palavra em inglês e retorna um dicionário serializável."""
    cleaned = word.strip() if isinstance(word, str) else ""
    if not cleaned:
        raise DictionaryError(MISSING_WORD, status=400)

    key = "dictionary:" + hashlib.sha256(cleaned.casefold().encode()).hexdigest()
    cached = cache.get(key)
    if cached is not None:
        return cached

    result = _fetch(cleaned)
    cache.set(key, result, CACHE_SECONDS)
    return result


def _fetch(word):
    encoded_word = quote(word, safe="")
    url = API_URL.format(word=encoded_word)

    try:
        response = requests.get(url, impersonate="chrome", timeout=TIMEOUT)
        if response.status_code == 404:
            raise DictionaryError(NOT_FOUND, status=404)
        response.raise_for_status()
        data = response.json()
    except DictionaryError:
        raise
    except requests.exceptions.Timeout as error:
        raise DictionaryError(TIMEOUT_ERROR, status=504) from error
    except requests.exceptions.RequestException as error:
        raise DictionaryError(UNAVAILABLE, status=502) from error
    except ValueError as error:
        raise DictionaryError(UNEXPECTED_RESPONSE, status=502) from error

    return _parse_entry(data, word)


def _parse_entry(data, fallback_word):
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        raise DictionaryError(UNEXPECTED_RESPONSE, status=502)

    entry = data[0]
    raw_phonetics = entry.get("phonetics", [])
    raw_meanings = entry.get("meanings", [])
    if not isinstance(raw_phonetics, list) or not isinstance(raw_meanings, list):
        raise DictionaryError(UNEXPECTED_RESPONSE, status=502)

    phonetics = [
        {
            "text": item.get("text"),
            "audio": item.get("audio"),
        }
        for item in raw_phonetics
        if isinstance(item, dict) and (item.get("text") or item.get("audio"))
    ]

    meanings = []
    for meaning in raw_meanings:
        if not isinstance(meaning, dict):
            continue
        raw_defs = meaning.get("definitions", [])
        definitions = [
            {
                "definition": item.get("definition"),
                "example": item.get("example"),
                "synonyms": item.get("synonyms", []),
                "antonyms": item.get("antonyms", []),
            }
            for item in (raw_defs if isinstance(raw_defs, list) else [])
            if isinstance(item, dict)
        ]

        meanings.append(
            {
                "part_of_speech": meaning.get("partOfSpeech"),
                "definitions": definitions,
                "synonyms": meaning.get("synonyms", []),
                "antonyms": meaning.get("antonyms", []),
            }
        )

    return {
        "word": entry.get("word", fallback_word),
        "phonetics": phonetics,
        "meanings": meanings,
        "license": entry.get("license"),
        "source_urls": entry.get("sourceUrls", []),
    }