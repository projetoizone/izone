"""
Consulta o Dicionário Aberto (https://api.dicionario-aberto.net), de onde vêm as palavras do jogo.

A API é pública e não precisa de chave. O jogo pede uma palavra ao servidor, e o servidor
consulta a API, como o dicionário de inglês faz, em vez de o navegador chamar a API direto.
"""

import hashlib
import re
import xml.etree.ElementTree as ET
from urllib.parse import quote

import requests
from django.core.cache import cache

from . import word_bank

API_URL = "https://api.dicionario-aberto.net"
TIMEOUT = 10  # segundos
ATTEMPTS = 8
CACHE_SECONDS = 60 * 60

# Letras suportadas pela Grafia Braille para a Língua Portuguesa no jogo
SUPPORTED_CHARS = "abcdefghijklmnopqrstuvwxyzáàâãéêíóôõúç"
PLAYABLE = re.compile(rf"[{SUPPORTED_CHARS}]{{3,16}}", re.IGNORECASE)

# a tabela Braille do jogo ainda só tem as letras sem acento
PLAYABLE = re.compile(r"[a-z]{3,12}", re.IGNORECASE)

UNAVAILABLE = "Não foi possível carregar uma palavra. Tente novamente."
NO_WORD = "Não foi encontrada uma palavra compatível. Tente novamente."
NO_DEFINITION = "Definição indisponível."


class DicionarioError(Exception):
    """A consulta falhou. A mensagem é escrita para ser mostrada na página."""


def _get(path):
    try:
        response = requests.get(f"{API_URL}/{path}", timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as error:
        raise DicionarioError(UNAVAILABLE) from error


def random_word():
    data = _get("random")
    word = data.get("word") if isinstance(data, dict) else None
    if not isinstance(word, str):
        raise DicionarioError(UNAVAILABLE)
    return word.strip()


def definition(word):
    """As definições da palavra num só texto, em cache por 1 hora."""
    key = "dicionario_aberto:def:" + hashlib.sha256(word.casefold().encode()).hexdigest()
    cached = cache.get(key)
    if cached is not None:
        return cached

    entries = _get(f"word/{quote(word, safe='')}")
    if not isinstance(entries, list):
        raise DicionarioError(UNAVAILABLE)

    senses = []
    for entry in entries:
        try:
            root = ET.fromstring(entry.get("xml", ""))
        except (ET.ParseError, AttributeError, TypeError):
            continue
        for node in root.iter("def"):
            # o dicionário marca os exemplos em itálico com _sublinhados_
            text = " ".join("".join(node.itertext()).replace("_", "").split())
            if text and text not in senses:
                senses.append(text)

    result = " ".join(senses) or NO_DEFINITION
    cache.set(key, result, CACHE_SECONDS)
    return result


def challenge(level=word_bank.DEFAULT_LEVEL, exclude=()):
    """Retorna uma palavra compatível com o Braille e sua definição no Dicionário Aberto."""
    chosen_level = word_bank.normalize_level(level)

    if chosen_level == "aleatorio":
        excluded = {item.casefold() for item in exclude}
        for _ in range(ATTEMPTS):
            word = random_word()
            if PLAYABLE.fullmatch(word) and word.casefold() not in excluded:
                return {
                    "word": word,
                    "definition": definition(word),
                    "example": "",
                    "level": chosen_level,
                }
        raise DicionarioError(NO_WORD)

    word = word_bank.pick_word(chosen_level, exclude=exclude)
    return {
        "word": word,
        "definition": definition(word),
        "example": "",
        "level": chosen_level,
    }
