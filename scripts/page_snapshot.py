"""Retrato do conteúdo das páginas, para conferir que uma mudança visual não mudou nada.

Renderiza cada página com o cliente de testes do Django e guarda o que o usuário
e o JavaScript usam: o texto, os títulos, as regiões, os nomes dos links, botões e
campos, os ids e os atributos data-*. Classes e estilos ficam de fora, para que o
visual possa mudar.

    uv run python scripts/page_snapshot.py snapshot antes.json --cassette apis.json
    (muda o visual)
    uv run python scripts/page_snapshot.py snapshot depois.json --cassette apis.json
    uv run python scripts/page_snapshot.py compare antes.json depois.json

Na primeira execução, as respostas da Wikipédia e da NASA são gravadas no arquivo do
--cassette. Nas seguintes, elas são lidas dele, e as páginas saem sempre iguais.
"""

import argparse
import base64
import difflib
import io
import json
import os
import sys
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "page-snapshot")
os.environ["DJANGO_ALLOWED_HOSTS"] = "testserver"
os.environ["DATABASE_URL"] = "sqlite://:memory:"
os.environ["DJANGO_SECURE_SSL_REDIRECT"] = "false"

# (rótulo, nome da rota, argumentos, query string, com login)
PAGES = [
    ("início", "learning:home", (), "", False),
    ("início com login", "learning:home", (), "", True),
    ("busca", "learning:busca", (), "", False),
    ("busca: nasa", "learning:busca", (), "q=nasa", False),
    ("busca: sem resultados", "learning:busca", (), "q=qwertyuiop", False),
    ("cursos", "learning:cursos", (), "", False),
    ("tutoriais", "learning:tutoriais", (), "", False),
    ("comunidade", "learning:comunidade", (), "", False),
    ("acessibilidade", "learning:acessibilidade", (), "", False),
    ("sobre", "learning:sobre", (), "", False),
    ("privacidade", "learning:privacidade", (), "", False),
    ("meu perfil", "learning:meuperfil", (), "", True),
    ("dicionário", "learning:dictionary", (), "", False),
    ("astronomia", "learning:astronomia", (), "", False),
    ("astronomia: nebula", "learning:astronomia", (), "q=nebula", False),
    ("astronomia: sem resultados", "learning:astronomia", (), "q=qwertyuiop", False),
    ("wikipédia", "learning:wikipedia", (), "", False),
    ("wikipédia: buraco negro", "learning:wikipedia", (), "q=buraco+negro", False),
    (
        "wikipédia: Buraco negro",
        "learning:wikipedia_artigo",
        ("Buraco_negro",),
        "",
        False,
    ),
    ("wikipédia: Mercúrio", "learning:wikipedia_artigo", ("Mercúrio",), "", False),
    ("soletrando", "spelling:game", (), "", False),
    ("entrar", "accounts:login", (), "", False),
    ("criar conta", "accounts:signup", (), "", False),
]

LANDMARKS = {"header", "nav", "main", "footer", "aside", "form", "section"}
CONTROLS = {
    "a",
    "button",
    "input",
    "select",
    "option",
    "textarea",
    "label",
    "img",
    "audio",
}
KEPT_ATTRIBUTES = {
    "href", "src", "alt", "type", "name", "value", "for", "role", "lang", "title",
    "action", "method", "hidden", "disabled", "required", "autocomplete", "tabindex",
    "min", "max", "step", "placeholder", "scope",
}  # fmt: skip


class Cassette:
    """Grava as respostas das APIs na primeira vez e as repete nas seguintes."""

    def __init__(self, path):
        self.path = Path(path) if path else None
        self.recorded = (
            json.loads(self.path.read_text())
            if self.path and self.path.exists()
            else {}
        )
        self.changed = False

    def urlopen(self, real):
        def fake(request, timeout=None):
            url = request.full_url
            if url not in self.recorded:
                with real(request, timeout=timeout) as response:
                    self.recorded[url] = base64.b64encode(response.read()).decode()
                self.changed = True
            return io.BytesIO(base64.b64decode(self.recorded[url]))

        return fake

    def save(self):
        if self.path and self.changed:
            self.path.write_text(json.dumps(self.recorded, indent=1, sort_keys=True))


class PageReader(HTMLParser):
    """Lê o que importa de uma página, na ordem do documento."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.text, self.outline, self.items = [], [], [], []
        self.skip = 0  # dentro de <script> ou <style>
        self.in_title = False
        self.heading = None
        self.open_controls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style"):
            if tag == "script" and attrs.get("src"):
                self.items.append(f"script src={attrs['src']}")
            self.skip += 1
            return
        if tag == "link" and attrs.get("rel") == "stylesheet":
            self.items.append(f"stylesheet {attrs.get('href')}")
        if tag == "title":
            self.in_title = True
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.heading = [tag, ""]

        kept = {
            k: v
            for k, v in attrs.items()
            if k in KEPT_ATTRIBUTES or k == "id" or k.startswith(("aria-", "data-"))
        }
        if attrs.get("name") == "csrfmiddlewaretoken":
            kept.pop("value", None)  # muda a cada pedido
        if (
            tag in LANDMARKS
            or tag in CONTROLS
            or "id" in kept
            or any(k.startswith(("aria-", "data-", "role")) for k in kept)
        ):
            line = " ".join([tag] + [f"{k}={v!r}" for k, v in sorted(kept.items())])
            self.items.append(line)
            if tag in ("a", "button", "label", "option"):
                self.open_controls.append([tag, len(self.items) - 1, ""])

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        if tag == "title":
            self.in_title = False
        if self.heading and tag == self.heading[0]:
            self.outline.append(f"{tag} {' '.join(self.heading[1].split())}")
            self.heading = None
        if self.open_controls and self.open_controls[-1][0] == tag:
            _, index, text = self.open_controls.pop()
            self.items[index] += f" text={' '.join(text.split())!r}"

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_title:
            self.title.append(data)
        if self.heading:
            self.heading[1] += data
        for control in self.open_controls:
            control[2] += data
        if data.strip():
            self.text.append(" ".join(data.split()))


def read_page(html):
    reader = PageReader()
    reader.feed(html)
    return {
        "título": " ".join("".join(reader.title).split()),
        "títulos": reader.outline,
        "elementos": reader.items,
        "texto": reader.text,
    }


def snapshot(out, cassette_path):
    import django

    django.setup()

    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django.test import Client
    from django.urls import reverse

    from apps.learning import nasa_images, wikipedia

    call_command("migrate", verbosity=0)
    user = get_user_model().objects.create_user("retrato", password=None)
    cassette = Cassette(cassette_path)
    pages = {}
    with (
        patch.object(wikipedia, "urlopen", cassette.urlopen(wikipedia.urlopen)),
        patch.object(nasa_images, "urlopen", cassette.urlopen(nasa_images.urlopen)),
    ):
        for label, name, args, query, logged_in in PAGES:
            client = Client()
            if logged_in:
                client.force_login(user)
            url = reverse(name, args=args) + (f"?{query}" if query else "")
            response = client.get(url, follow=True)
            pages[label] = {
                "url": url,
                "status": response.status_code,
                **read_page(response.content.decode()),
            }
        first_image = next(
            (
                line
                for line in pages["astronomia: nebula"]["elementos"]
                if "/cursos/astronomia/" in line
            ),
            None,
        )
        if first_image:
            href = first_image.split("href=")[1].split("'")[1].split("?")[0]
            response = Client().get(href)
            pages["astronomia: primeira imagem"] = {
                "url": href,
                "status": response.status_code,
                **read_page(response.content.decode()),
            }

    for page in sorted((BASE_DIR / "prototype" / "views").glob("*.html")):
        pages[f"protótipo: {page.name}"] = {
            "url": str(page.relative_to(BASE_DIR)),
            "status": 200,
            **read_page(page.read_text()),
        }

    cassette.save()
    Path(out).write_text(json.dumps(pages, ensure_ascii=False, indent=1))
    print(f"{len(pages)} páginas em {out}")


def compare(before_path, after_path):
    before = json.loads(Path(before_path).read_text())
    after = json.loads(Path(after_path).read_text())
    differences = 0
    for label in sorted(before.keys() | after.keys()):
        if label not in before or label not in after:
            print(f"== {label}: só existe em {'depois' if label in after else 'antes'}")
            differences += 1
            continue
        for field in ("url", "status", "título", "títulos", "elementos", "texto"):
            old, new = before[label][field], after[label][field]
            if field == "elementos":
                # as folhas de estilo podem mudar numa mudança visual; só são informadas
                old_sheets = [x for x in old if x.startswith("stylesheet")]
                new_sheets = [x for x in new if x.startswith("stylesheet")]
                if old_sheets != new_sheets:
                    print(f"-- {label}: folhas de estilo (só informação)")
                    print(f"   antes:  {', '.join(old_sheets)}")
                    print(f"   depois: {', '.join(new_sheets)}")
                old = [x for x in old if not x.startswith("stylesheet")]
                new = [x for x in new if not x.startswith("stylesheet")]
            if old != new:
                differences += 1
                print(f"== {label}: {field} mudou")
                old_lines = old if isinstance(old, list) else [str(old)]
                new_lines = new if isinstance(new, list) else [str(new)]
                for line in difflib.unified_diff(
                    old_lines, new_lines, "antes", "depois", lineterm="", n=1
                ):
                    print(f"   {line}")
    if differences:
        print(f"\n{differences} diferença(s).")
        return 1
    print(f"Nenhuma diferença em {len(before)} páginas.")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    take = commands.add_parser("snapshot", help="tira o retrato das páginas")
    take.add_argument("out")
    take.add_argument(
        "--cassette", help="arquivo com as respostas das APIs, gravado na primeira vez"
    )
    check = commands.add_parser("compare", help="compara dois retratos")
    check.add_argument("before")
    check.add_argument("after")
    args = parser.parse_args()
    if args.command == "snapshot":
        snapshot(args.out, args.cassette)
        return 0
    return compare(args.before, args.after)


if __name__ == "__main__":
    sys.exit(main())
