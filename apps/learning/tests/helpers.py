import json
from io import BytesIO
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, quote, urlsplit

import requests
from django.core.cache import cache

PASSWORD = "Senha-forte-123"

# páginas que usam o layout compartilhado e podem ser abertas sem login
PAGES = (
    "learning:home",
    "learning:cursos",
    "learning:tutoriais",
    "learning:comunidade",
    "learning:acessibilidade",
    "learning:sobre",
    "learning:privacidade",
    "learning:busca",
    "learning:astronomia",
    "learning:wikipedia",
    "learning:dictionary",
    "accounts:login",
    "accounts:signup",
    "spelling:game",
)

URLOPEN = "apps.learning.nasa_images.urlopen"
WIKI_URLOPEN = "apps.learning.wikipedia.urlopen"
IBGE_URLOPEN = "apps.learning.paises.urlopen"
WIKI_THUMB = (
    "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/"
    "Aspen_tree_in_sunlight.jpg/250px-Aspen_tree_in_sunlight.jpg"
)
WIKI_IMAGE = (
    "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/"
    "Aspen_tree_in_sunlight.jpg/960px-Aspen_tree_in_sunlight.jpg"
)
COMMONS_FILE = "https://commons.wikimedia.org/wiki/File:Aspen_tree_in_sunlight.jpg"

ARTICLE_TEXT = """\
Fotossíntese é o processo pelo qual plantas, algas e algumas bactérias captam a energia da luz.
Quase todo o oxigênio livre da atmosfera tem essa origem.


== Visão geral ==


=== Etapas ===
A luz é absorvida pela clorofila.


== Fixação do carbono ==
O ciclo de Calvin fixa o carbono do CO2.


==== Fotorrespiração ====
A rubisco também reage com o oxigênio.


== Referências ==


== Ligações externas ==

Os cloroplastos e a fotossíntese, material da USP."""


def nasa_item(nasa_id="PIA14417", title="Weighing in on the Dumbbell Nebula", **data):
    """An item as the NASA Image and Video Library API returns it."""
    base = f"https://images-assets.nasa.gov/image/{nasa_id}/{nasa_id}"
    return {
        "href": f"{base}/collection.json",
        "data": [
            {
                "nasa_id": nasa_id,
                "title": title,
                "media_type": "image",
                "date_created": "2011-08-10T21:00:09Z",
                "center": "JPL",
                "description": "The <b>Dumbbell nebula</b>, also known as &quot;Messier 27&quot;, "
                "pumps out infrared light.",
                "secondary_creator": "NASA/JPL-Caltech",
                "keywords": ["Nebula", "Spitzer Space Telescope", "nebula"],
                **data,
            }
        ],
        "links": [
            {
                "href": f"{base}~large.jpg",
                "rel": "alternate",
                "render": "image",
                "width": 1920,
                "height": 960,
            },
            {
                "href": f"{base}~medium.jpg",
                "rel": "alternate",
                "render": "image",
                "width": 1280,
                "height": 640,
            },
            {
                "href": f"{base}~small.jpg",
                "rel": "alternate",
                "render": "image",
                "width": 640,
                "height": 320,
            },
            {"href": f"{base}~thumb.jpg", "rel": "preview", "render": "image"},
            {"href": f"{base}~orig.jpg", "rel": "canonical", "render": "image"},
        ],
    }


def nasa_api(*items, total=None):
    """A urlopen replacement that answers every request with these items."""
    body = {
        "collection": {
            "items": list(items),
            "metadata": {"total_hits": len(items) if total is None else total},
        }
    }
    return lambda request, timeout: BytesIO(json.dumps(body).encode())


class NasaApiMixin:
    def setUp(self):
        cache.clear()
        patcher = patch(URLOPEN, side_effect=nasa_api(nasa_item()))
        self.urlopen = patcher.start()
        self.addCleanup(patcher.stop)

    def answer(self, *items, total=None):
        self.urlopen.side_effect = nasa_api(*items, total=total)

    def requested(self):
        """The query string of the last request to the NASA API."""
        request = self.urlopen.call_args.args[0]
        self.assertTrue(
            request.full_url.startswith("https://images-api.nasa.gov/search?")
        )
        self.assertIn("timeout", self.urlopen.call_args.kwargs)
        return {k: v[0] for k, v in parse_qs(urlsplit(request.full_url).query).items()}


def wiki_result(title="Fotossíntese", index=1, **data):
    """A page as the Wikipedia search returns it."""
    return {
        "ns": 0,
        "title": title,
        "index": index,
        "description": "processo celular que guarda a energia da luz",
        "thumbnail": {"source": WIKI_THUMB, "width": 160, "height": 213},
        **data,
    }


def wiki_article(title="Fotossíntese", extract=ARTICLE_TEXT, **data):
    """An article as the Wikipedia API returns it, with its plain text."""
    return {
        "pageid": 10962,
        "ns": 0,
        "title": title,
        "extract": extract,
        "pageimage": "Aspen_tree_in_sunlight.jpg",
        "description": "processo celular que guarda a energia da luz",
        "fullurl": "https://pt.wikipedia.org/wiki/" + quote(title.replace(" ", "_")),
        **data,
    }


def wiki_image(**metadata):
    """The information about an image, from Wikimedia Commons."""
    metadata = {
        "ImageDescription": {
            "en": "An aspen tree with sunlight shining through the leaves.",
            "pt": "Um <b>álamo</b> com o sol entre as folhas.",
            "_type": "lang",
        },
        "Artist": '<a href="//commons.wikimedia.org/wiki/User:BethGwynne">BethGwynne</a>',
        "LicenseShortName": "CC BY-SA 4.0",
        "LicenseUrl": "https://creativecommons.org/licenses/by-sa/4.0",
        **metadata,
    }
    return {
        "ns": 6,
        "title": "Ficheiro:Aspen tree in sunlight.jpg",
        "missing": True,
        "known": True,
        "imagerepository": "shared",
        "imageinfo": [
            {
                "thumburl": WIKI_IMAGE,
                "thumbwidth": 800,
                "thumbheight": 1067,
                "descriptionurl": COMMONS_FILE,
                "extmetadata": {
                    name: {"value": value, "source": "commons-desc-page"}
                    for name, value in metadata.items()
                    if value is not None
                },
            }
        ],
    }


def wiki_api(
    *results, total=None, suggestion=None, article=None, image=None, redirected=None
):
    """A urlopen replacement that answers like the Wikipedia API."""

    def urlopen(request, timeout):
        params = {
            k: v[0] for k, v in parse_qs(urlsplit(request.full_url).query).items()
        }
        if "gsrsearch" in params:
            searchinfo = {"totalhits": len(results) if total is None else total}
            if suggestion:
                searchinfo["suggestion"] = suggestion
            query = {"searchinfo": searchinfo}
            if results:
                query["pages"] = list(results)
        else:
            title = params["titles"]
            page = image if title.startswith("File:") else article
            query = {"pages": [page or {"ns": 0, "title": title, "missing": True}]}
            if redirected and page:
                query["redirects"] = [{"from": redirected, "to": page["title"]}]
        body = {"batchcomplete": True, "query": query}
        return BytesIO(json.dumps(body).encode())

    return urlopen


class WikipediaApiMixin:
    def setUp(self):
        cache.clear()
        patcher = patch(WIKI_URLOPEN)
        self.urlopen = patcher.start()
        self.addCleanup(patcher.stop)
        self.answer(wiki_result())

    def answer(self, *results, **kwargs):
        kwargs.setdefault("article", wiki_article())
        kwargs.setdefault("image", wiki_image())
        self.urlopen.side_effect = wiki_api(*results, **kwargs)

    def requests(self):
        queries = []
        for call in self.urlopen.call_args_list:
            url = call.args[0].full_url
            self.assertTrue(url.startswith("https://pt.wikipedia.org/w/api.php?"))
            self.assertIn("timeout", call.kwargs)
            queries.append({k: v[0] for k, v in parse_qs(urlsplit(url).query).items()})
        return queries

    def requested(self):
        return self.requests()[-1]


def dictionary_response(data, status=200):
    response = Mock(status_code=status)
    response.json.return_value = data
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(str(status))
    else:
        response.raise_for_status.return_value = None
    return response


def ibge_country(sigla="BR", nome="Brasil", **data):
    """A country as the IBGE Países API returns it."""
    return {
        "id": {
            "M49": 76,
            "ISO-3166-1-ALPHA-2": sigla,
            "ISO-3166-1-ALPHA-3": sigla + "X",
        },
        "nome": {
            "abreviado": nome,
            "abreviado-EN": "Brazil",
            "abreviado-ES": "Brasil",
        },
        "area": {
            "total": "8509360,850",
            "unidade": {
                "nome": "quilômetros quadrados",
                "símbolo": "km2",
                "multiplicador": 1,
            },
        },
        "localizacao": {
            "regiao": {"id": {"M49": 19}, "nome": "América"},
            "sub-regiao": {"id": {"M49": 419}, "nome": "América Latina e Caribe"},
            "regiao-intermediaria": {"id": {"M49": 5}, "nome": "América do sul"},
        },
        "linguas": [{"id": {"ISO-639-1": "pt", "ISO-639-2": "por"}, "nome": "português"}],
        "governo": {"capital": {"nome": "Brasília"}},
        "unidades-monetarias": [
            {
                "id": {"ISO-4217-ALPHA": "BRL", "ISO-4217-NUMERICO": "986"},
                "nome": "Real brasileiro",
            }
        ],
        "historico": "Maior país da América do Sul.\n\nSegue a história do país nesta página do IBGE.",
        **data,
    }


def ibge_api(*countries):
    """A urlopen replacement that answers like the IBGE Países API."""

    def urlopen(request, timeout):
        code = urlsplit(request.full_url).path.rsplit("/", 1)[-1]
        if not code or code == "paises":
            body = list(countries)
        else:
            body = [
                country
                for country in countries
                if country["id"]["ISO-3166-1-ALPHA-2"] == code.upper()
            ]
        return BytesIO(json.dumps(body).encode())

    return urlopen


class PaisesApiMixin:
    def setUp(self):
        cache.clear()
        patcher = patch(IBGE_URLOPEN)
        self.urlopen = patcher.start()
        self.addCleanup(patcher.stop)
        self.answer(ibge_country())

    def answer(self, *countries):
        self.urlopen.side_effect = ibge_api(*countries)

    def requests(self):
        calls = []
        for call in self.urlopen.call_args_list:
            url = call.args[0].full_url
            self.assertTrue(
                url.startswith("https://servicodados.ibge.gov.br/api/v1/paises")
            )
            self.assertIn("timeout", call.kwargs)
            calls.append(url)
        return calls

    def requested(self):
        return self.requests()[-1]
