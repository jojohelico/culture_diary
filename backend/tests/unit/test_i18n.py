"""Guards for the "no hard-coded user-facing string" rule (spec section 9)."""

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from babel.messages.extract import extract_from_dir
from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po

from app import i18n
from app.templating import TEMPLATES_DIR

APP_DIR = Path(i18n.__file__).parent
PO_FILE = i18n.LOCALES_DIR / "fr" / "LC_MESSAGES" / "messages.po"

JINJA_SYNTAX = re.compile(r"{{.*?}}|{%.*?%}|{#.*?#}", re.DOTALL)
HAS_LETTER = re.compile(r"[^\W\d_]")
TRANSLATABLE_ATTRIBUTES = {"title", "alt", "placeholder", "aria-label", "content"}


class VisibleTextCollector(HTMLParser):
    """Collect text a user would see: text nodes and human-readable attributes."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._skip_depth += 1
        for name, value in attrs:
            if name in TRANSLATABLE_ATTRIBUTES and value and HAS_LETTER.search(value):
                if tag == "meta" and name == "content" and dict(attrs).get("name") == "viewport":
                    continue
                self.found.append(f'<{tag} {name}="{value}">')

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip_depth and HAS_LETTER.search(data):
            self.found.append(data.strip())


def hard_coded_text(template_source: str) -> list[str]:
    collector = VisibleTextCollector()
    collector.feed(JINJA_SYNTAX.sub("", template_source))
    return collector.found


@pytest.mark.parametrize(
    "template",
    sorted(TEMPLATES_DIR.rglob("*.html")),
    ids=lambda p: str(p.relative_to(TEMPLATES_DIR)),
)
def test_template_has_no_hard_coded_text(template: Path) -> None:
    found = hard_coded_text(template.read_text(encoding="utf-8"))

    assert not found, f"Wrap these in {{{{ _('...') }}}}: {found}"


def test_lint_rule_catches_hard_coded_text() -> None:
    source = '<p>Hello</p><img alt="A cover"><p>{{ _("Fine") }}</p><script>var x;</script>'

    assert hard_coded_text(source) == ["Hello", '<img alt="A cover">']


def extracted_message_ids() -> set[str]:
    method_map = [("**.py", "python"), ("templates/**.html", "jinja2.ext:babel_extract")]
    options_map = {"templates/**.html": {"extensions": "jinja2.ext.i18n"}}
    ids: set[str] = set()
    for _filename, _lineno, message, _comments, _context in extract_from_dir(
        APP_DIR, method_map=method_map, options_map=options_map
    ):
        ids.add(message[0] if isinstance(message, tuple) else message)
    return ids


def test_every_message_has_a_french_translation() -> None:
    with PO_FILE.open("rb") as f:
        catalog = read_po(f, locale="fr")

    problems = []
    for message_id in sorted(extracted_message_ids()):
        entry = catalog.get(message_id)
        if entry is None:
            problems.append(f"missing from fr catalogue (run make i18n-extract): {message_id!r}")
        elif not entry.string or entry.fuzzy:
            problems.append(f"not translated: {message_id!r}")

    assert not problems, "\n".join(problems)


def test_translations_from_source_and_compiled_match(tmp_path: Path) -> None:
    with PO_FILE.open("rb") as f:
        catalog = read_po(f, locale="fr")
    mo_dir = tmp_path / "fr" / "LC_MESSAGES"
    mo_dir.mkdir(parents=True)
    with (mo_dir / "messages.mo").open("wb") as f:
        write_mo(f, catalog)

    compiled = i18n.load_translations(locales_dir=tmp_path)
    source = i18n.load_translations(from_source=True)

    assert compiled.gettext("Calendar") == source.gettext("Calendar") == "Calendrier"


def test_missing_compiled_catalogue_fails_loudly(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="make i18n-compile"):
        i18n.load_translations(locales_dir=tmp_path)


def test_python_gettext_uses_active_catalogue() -> None:
    i18n.activate(i18n.load_translations(from_source=True))

    assert i18n.gettext("Calendar") == "Calendrier"
    assert i18n.gettext("Unknown %(name)s", name="x") == "Unknown x"
