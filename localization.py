"""Display translations. Game identifiers and saved state remain language independent."""
import json
import re
from functools import lru_cache
from pathlib import Path

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "locales" / "en.json"
LANGUAGES = ("zh-TW", "en")
_language = "zh-TW"
_catalog = {}
_fragments = ()
_pattern = None

def set_language(language):
    global _language, _catalog, _fragments, _pattern
    _language = language if language in LANGUAGES else "zh-TW"
    if _language == "en" and not _catalog:
        _catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        _fragments = tuple(sorted(
            ((key, value) for key, value in _catalog.items()
             if len(key) >= 3 and key == key.strip() and value and not any(c in key for c in "/\\\n")),
            key=lambda pair: len(pair[0]), reverse=True,
        ))
        _pattern = re.compile("|".join(re.escape(key) for key, _ in _fragments))
    translate.cache_clear()


def get_language():
    return _language


@lru_cache(maxsize=8192)
def translate(text):
    if _language != "en" or not isinstance(text, str):
        return text
    if text in _catalog:
        return _catalog[text]
    slot = re.fullmatch(r"存檔\s+(\d+)", text)
    if slot:
        return f"{_catalog.get('存檔', 'Save')} {slot.group(1)}"
    if "\n" in text:
        return "\n".join(translate(line) for line in text.split("\n"))
    # Dynamic labels often contain a number or an item name between literals.
    return _pattern.sub(lambda match: _catalog[match.group()], text) if _pattern else text


class LocalizedFont:
    def __init__(self, font):
        self.font = font

    def render(self, text, *args, **kwargs):
        return self.font.render(translate(text), *args, **kwargs)

    def size(self, text):
        return self.font.size(translate(text))

    def __getattr__(self, name):
        return getattr(self.font, name)


def localized_font(*args, **kwargs):
    import pygame
    return LocalizedFont(pygame.font.SysFont(*args, **kwargs))
