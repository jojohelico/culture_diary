"""Translations (Babel + gettext). Source strings are English; the UI ships in French.

Locally the .po catalogue is compiled in memory at startup, so edits show up on reload
without a compile step. Deployed images load the .mo files compiled at build time.
"""

from io import BytesIO
from pathlib import Path

from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po
from babel.support import NullTranslations, Translations

LOCALES_DIR = Path(__file__).resolve().parent / "locales"
DEFAULT_LOCALE = "fr"
DOMAIN = "messages"

_active: NullTranslations = NullTranslations()


def load_translations(
    locale: str = DEFAULT_LOCALE,
    *,
    from_source: bool = False,
    locales_dir: Path = LOCALES_DIR,
) -> Translations:
    if from_source:
        po_path = locales_dir / locale / "LC_MESSAGES" / f"{DOMAIN}.po"
        with po_path.open("rb") as po_file:
            catalog = read_po(po_file, locale=locale, domain=DOMAIN)
        buffer = BytesIO()
        write_mo(buffer, catalog, use_fuzzy=False)
        buffer.seek(0)
        return Translations(fp=buffer, domain=DOMAIN)

    translations = Translations.load(str(locales_dir), [locale], DOMAIN)
    if not isinstance(translations, Translations):
        raise RuntimeError(
            f"No compiled catalogue for '{locale}' in {locales_dir}: run `make i18n-compile`"
        )
    return translations


def activate(translations: NullTranslations) -> None:
    """Set the catalogue used by gettext() in Python code (single locale for now)."""
    global _active
    _active = translations


def gettext(message: str, **variables: object) -> str:
    """Translate a message from Python code. Mark strings with `_` so Babel extracts them."""
    translated = _active.gettext(message)
    return translated % variables if variables else translated


_ = gettext
