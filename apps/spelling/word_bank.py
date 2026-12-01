"""Banco curado de palavras em português organizado por nível pedagógico."""

import random

DEFAULT_LEVEL = "facil"

LEVEL_CHOICES = (
    ("facil", "Fácil (palavras comuns)"),
    ("medio", "Médio (com acentos e ç)"),
    ("dificil", "Difícil (vocabulário avançado)"),
    ("aleatorio", "Aleatório (Dicionário Aberto)"),
)

CURATED_WORDS = {
    "facil": (
        "casa", "livro", "amigo", "terra", "vento", "tempo", "nuvem", "fruta",
        "porta", "janela", "campo", "verde", "sonho", "papel", "chuva", "piano",
        "pedra", "noite", "festa", "carta", "ponte", "barco", "navio", "flor",
        "fogo", "bola", "mesa", "cadeira", "escola", "cidade", "animal",
        "planeta", "floresta", "sorriso", "caminho", "estrela", "jardim",
        "povo", "mundo", "rio",
    ),
    "medio": (
        "ação", "coração", "educação", "café", "água", "música", "árvore",
        "pássaro", "fácil", "história", "memória", "próximo", "língua",
        "ciência", "silêncio", "abraço", "esperança", "leão", "maçã",
        "relógio", "ônibus", "saúde", "país", "amanhã", "também",
        "português", "início", "dúvida", "número", "estação", "atenção",
        "canção",
    ),
    "dificil": (
        "acessibilidade", "biblioteca", "conhecimento", "alfabetização",
        "comunicação", "experiência", "responsabilidade", "extraordinário",
        "inteligência", "criatividade", "universidade", "aprendizagem",
        "independência", "tecnologia", "solidariedade", "democracia",
        "sustentabilidade", "curiosidade", "imaginação", "perseverança",
        "astronomia", "observatório", "dicionário", "vocabulário",
    ),
}

VALID_LEVELS = {value for value, _ in LEVEL_CHOICES}


def normalize_level(level):
    if isinstance(level, str) and level in VALID_LEVELS:
        return level
    return DEFAULT_LEVEL


def pick_word(level, exclude=()):
    """Sorteia uma palavra do nível escolhido evitando repetições recentes."""
    pool = CURATED_WORDS[normalize_level(level)]
    excluded = {word.casefold() for word in exclude}
    candidates = [word for word in pool if word.casefold() not in excluded]
    return random.choice(candidates or pool)
