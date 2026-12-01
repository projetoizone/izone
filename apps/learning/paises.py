"""
Consulta o portal Países do IBGE (https://paises.ibge.gov.br) pela API publica
em https://servicodados.ibge.gov.br/api/v1/paises.

A API e publica, nao precisa de chave e responde em portugues. A lista completa
traz os 193 paises com area, localizacao, linguas, capital, moedas e historico.
A lista e a ficha de cada pais ficam uma hora em cache, para que navegar de pais
em pais nao repita a consulta.
"""

import hashlib
import html
import json
import unicodedata
from dataclasses import dataclass
from difflib import get_close_matches
from http.client import HTTPException
from urllib.request import Request, urlopen

from django.core.cache import cache
from django.utils.html import strip_tags

API_URL = "https://servicodados.ibge.gov.br/api/v1/paises"
PORTAL_URL = "https://paises.ibge.gov.br/"
USER_AGENT = "iZone/0.1 (https://github.com/projetoizone/izone)"
TIMEOUT = 10  # segundos
CACHE_SECONDS = 60 * 60
CUTOFF = 0.6  # a semelhanca minima para sugerir outra grafia
OUTROS = "Outras regiões"  # para o pais que o IBGE nao coloca numa regiao

UNAVAILABLE = (
    "Não foi possível consultar os países do IBGE agora. Tente de novo em alguns minutos."
)


class PaisesError(Exception):
    """A consulta falhou. A mensagem e escrita para ser mostrada na pagina."""


@dataclass(frozen=True)
class PaisResumo:
    sigla: str  # o codigo ISO 3166-1 alfa-2, como "BR"
    nome: str  # o nome abreviado em portugues
    regiao: str
    subregiao: str
    capital: str

    @property
    def slug(self):
        """A sigla como aparece no endereco: minuscula."""
        return self.sigla.casefold()


@dataclass(frozen=True)
class Pais:
    sigla: str
    nome: str
    nome_en: str  # o nome abreviado em ingles
    iso3: str
    m49: int | None  # o codigo numerico da ONU
    regiao: str
    subregiao: str
    regiao_intermediaria: str  # "" quando o IBGE nao divide a subregiao
    capital: str
    linguas: tuple[str, ...]
    moedas: tuple[str, ...]
    area: str  # o numero com o separador decimal do IBGE, como "8509360,850"
    area_unidade: str
    historico: str

    @property
    def slug(self):
        return self.sigla.casefold()

    @property
    def ficha(self):
        """Os dados do pais como pares de rotulo e valor, so com o que existe."""
        rows = (
            ("Capital", self.capital),
            ("Região", self.regiao),
            ("Sub-região", self.subregiao),
            ("Região intermediária", self.regiao_intermediaria),
            ("Área", area_com_unidade(self.area, self.area_unidade)),
            ("Línguas", em_lista(self.linguas)),
            ("Moedas", em_lista(self.moedas)),
            ("Nome em inglês", self.nome_en),
        )
        return tuple((label, value) for label, value in rows if value)


def countries():
    """Todos os paises do portal, em ordem alfabetica pelo nome em portugues."""
    data = _get("")
    if not isinstance(data, list) or not data:
        # a lista vazia significa que a API nao trouxe o acervo
        raise PaisesError(UNAVAILABLE)
    return tuple(sorted(filter(None, map(_resumo, data)), key=lambda p: _key(p.nome)))


def regions(countries):
    """A lista agrupada pela regiao de cada pais, para navegar sem pesquisar."""
    groups = {}
    for country in countries:
        name = country.regiao or OUTROS
        groups.setdefault(name, []).append(country)
    return tuple((name, tuple(groups[name])) for name in sorted(groups, key=_key))


def search(query):
    """Os paises cujo nome combina com a pesquisa, com uma sugestao de grafia."""
    all_countries = countries()
    term = _key(query)
    matches = tuple(p for p in all_countries if term in _key(p.nome))
    suggestion = ""
    if not matches:
        keys = {p.nome: _key(p.nome) for p in all_countries}
        close = get_close_matches(term, list(keys.values()), n=1, cutoff=CUTOFF)
        if close:
            suggestion = next((nome for nome, key in keys.items() if key == close[0]), "")
    return matches, suggestion


def get_country(sigla):
    """O pais com essa sigla ISO alfa-2, ou None se o IBGE nao tem esse pais."""
    code = sigla.strip().upper() if isinstance(sigla, str) else ""
    if len(code) != 2 or not code.isascii() or not code.isalpha():
        return None
    data = _get("/" + code)
    if not isinstance(data, list) or not data:
        return None
    return _pais(data[0])


def _resumo(raw):
    if not isinstance(raw, dict):
        return None
    sigla = _text((raw.get("id") or {}).get("ISO-3166-1-ALPHA-2"))
    nome = _text((raw.get("nome") or {}).get("abreviado"))
    if len(sigla) != 2 or not nome:
        return None
    localizacao = raw.get("localizacao") or {}
    return PaisResumo(
        sigla=sigla,
        nome=nome,
        regiao=_text((localizacao.get("regiao") or {}).get("nome")),
        subregiao=_text((localizacao.get("sub-regiao") or {}).get("nome")),
        capital=_text(((raw.get("governo") or {}).get("capital") or {}).get("nome")),
    )


def _pais(raw):
    if not isinstance(raw, dict):
        return None
    sigla = _text((raw.get("id") or {}).get("ISO-3166-1-ALPHA-2"))
    nome = _text((raw.get("nome") or {}).get("abreviado"))
    if len(sigla) != 2 or not nome:
        return None
    ids = raw.get("id") or {}
    localizacao = raw.get("localizacao") or {}
    area = raw.get("area") or {}
    m49 = ids.get("M49")
    return Pais(
        sigla=sigla,
        nome=nome,
        nome_en=_text((raw.get("nome") or {}).get("abreviado-EN")),
        iso3=_text(ids.get("ISO-3166-1-ALPHA-3")),
        m49=m49 if isinstance(m49, int) else None,
        regiao=_text((localizacao.get("regiao") or {}).get("nome")),
        subregiao=_text((localizacao.get("sub-regiao") or {}).get("nome")),
        regiao_intermediaria=_text(
            (localizacao.get("regiao-intermediaria") or {}).get("nome")
        ),
        capital=_text(((raw.get("governo") or {}).get("capital") or {}).get("nome")),
        linguas=tuple(
            filter(None, (_text(l.get("nome")) for l in raw.get("linguas") or [] if isinstance(l, dict)))
        ),
        moedas=tuple(
            filter(
                None,
                (
                    _text(m.get("nome"))
                    for m in raw.get("unidades-monetarias") or []
                    if isinstance(m, dict)
                ),
            )
        ),
        area=_text(area.get("total")),
        area_unidade=_text((area.get("unidade") or {}).get("símbolo")),
        # o historico nao pode passar pelo strip_tags: as tags seriam apagadas, e
        # o template escapa o texto, o que basta para mostrar < > com seguranca
        historico=historico(raw.get("historico")),
    )


def historico(value):
    """O historico como um paragrafo corrido, sem mudar o que a API traz."""
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())


def area_com_unidade(area, unidade):
    """O numero do IBGE com separador de milhar, seguido da unidade."""
    if not area:
        return ""
    number, separator, decimals = area.partition(",")
    if number.isdigit() and (not separator or decimals.isdigit()):
        grouped = "".join(
            digit + ("." if position % 3 == 2 else "")
            for position, digit in enumerate(reversed(number))
        ).rstrip(".")
        area = grouped[::-1] + (separator + decimals if separator else "")
    return f"{area} {unidade}".strip()


def em_lista(items):
    """Os nomes de uma lista separados por virgula, para a ficha."""
    return ", ".join(items)


def _key(text):
    """O texto sem acentos e em minusculas, para pesquisar e ordenar."""
    normalized = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).casefold()


def _get(path):
    url = API_URL + path
    key = "paises:" + hashlib.sha256(url.encode()).hexdigest()
    data = cache.get(key)
    if data is None:
        data = _fetch(url)
        cache.set(key, data, CACHE_SECONDS)
    return data


def _fetch(url):
    request = Request(
        url, headers={"Accept": "application/json", "User-Agent": USER_AGENT}
    )
    try:
        with urlopen(request, timeout=TIMEOUT) as response:
            data = json.load(response)
    except (OSError, HTTPException, ValueError) as error:
        # rede, tempo esgotado, erro HTTP (HTTPError e um OSError) ou JSON invalido
        raise PaisesError(UNAVAILABLE) from error
    if not isinstance(data, list):
        raise PaisesError(UNAVAILABLE)
    return data


def _text(value):
    if not isinstance(value, str):
        return ""
    return " ".join(html.unescape(strip_tags(value)).split())
